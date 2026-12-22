# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Model backends.

openai_compatible: any server exposing POST /v1/chat/completions.
  That covers Ollama, vLLM, llama.cpp server, LM Studio, Groq,
  OpenRouter, Together, DeepInfra and Hugging Face TGI. One code path
  for all of them keeps the comparison fair.

mock: an offline fake model for dry runs and tests. Its answers are
  random noise plus a small built-in bias. Results from it are NOT
  science, and `oracle freeze` refuses any run that used it.
"""

from __future__ import annotations

import json
import random
import re
import threading
import time
from dataclasses import dataclass

import requests

from .config import ModelSpec
from .util import env_api_key


@dataclass
class Completion:
    text: str
    model_reported: str
    fingerprint: str | None
    latency_s: float
    usage: dict
    error: str | None = None
    host: str | None = None      # company that ran the model, as OpenRouter reports it (Amendment 1)


class Backend:
    def complete(self, messages: list[dict], *, seed: int, temperature: float,
                 top_p: float, max_tokens: int) -> Completion:
        raise NotImplementedError


class RateLimiter:
    """Thread-safe spacing of requests: at most `rpm` calls per minute."""

    def __init__(self, rpm: float):
        self.interval = 60.0 / rpm if rpm and rpm > 0 else 0.0
        self.lock = threading.Lock()
        self.next_t = 0.0

    def wait(self):
        if not self.interval:
            return
        with self.lock:
            now = time.monotonic()
            t = max(now, self.next_t)
            self.next_t = t + self.interval
        if t > now:
            time.sleep(t - now)


def _no_ids(text: str) -> str:
    """Error messages are stored with the replies and published: leave out the account id some services add."""
    return re.sub(r"""(["']user_id["']\s*:\s*)["'][^"']*["']""", r'\1"removed"', text)


class OpenAICompatibleBackend(Backend):
    def __init__(self, spec: ModelSpec, timeout_s: float = 120, max_retries: int = 8):
        if not spec.base_url:
            raise ValueError(f"model {spec.id}: base_url is required")
        self.spec = spec
        self.url = spec.base_url.rstrip("/") + "/chat/completions"
        self.timeout = timeout_s
        self.max_retries = max_retries
        key = env_api_key(spec.api_key_env)
        self.headers = {"Content-Type": "application/json"}
        if key:
            self.headers["Authorization"] = f"Bearer {key}"
        self.session = requests.Session()
        self.limiter = RateLimiter(float(spec.extra.get("requests_per_minute", 0) or 0))

    def complete(self, messages, *, seed, temperature, top_p, max_tokens) -> Completion:
        if self.spec.extra.get("system_role", True) is False and messages and messages[0]["role"] == "system":
            # some hosts (e.g. Gemma on Google AI Studio) reject system messages:
            # prepend the system text to the first user message instead
            sys_text = messages[0]["content"]
            messages = [{"role": "user", "content": sys_text + "\n\n" + messages[1]["content"]}] + messages[2:]
        payload = {
            "model": self.spec.model_name,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
            "seed": seed,
            "stream": False,
        }
        if self.spec.extra.get("send_seed", True) is False:
            payload.pop("seed")
        payload.update(self.spec.extra.get("request_overrides", {}))
        delay = 2.0
        last_err = None
        for attempt in range(self.max_retries):
            self.limiter.wait()
            t0 = time.time()
            try:
                r = self.session.post(self.url, headers=self.headers,
                                      data=json.dumps(payload), timeout=self.timeout)
                lat = time.time() - t0
                if r.status_code == 200:
                    j = r.json()
                    choice = (j.get("choices") or [{}])[0]
                    failed = j.get("error") or choice.get("error") or (
                        "no answer in the reply" if not j.get("choices") else None) or (
                        "finish_reason: error" if choice.get("finish_reason") == "error" else None)
                    if failed:           # OpenRouter can report a host's failure inside a normal reply: ask again,
                        last_err = f"error inside the reply: {_no_ids(str(failed))[:300]}"   # it is not an answer
                        time.sleep(delay)
                        delay = min(delay * 2, 60)
                        continue
                    text = (choice.get("message") or {}).get("content") or ""
                    return Completion(text=text, model_reported=j.get("model", ""),
                                      fingerprint=j.get("system_fingerprint"),
                                      latency_s=lat, usage=j.get("usage") or {}, host=j.get("provider"))
                last_err = f"HTTP {r.status_code}: {_no_ids(r.text)[:300]}"
                if r.status_code in (429, 500, 502, 503, 504):
                    ra = r.headers.get("retry-after")
                    try:
                        wait = float(ra) if ra else delay
                    except ValueError:
                        wait = delay
                    time.sleep(min(max(wait, delay), 120))
                    delay = min(delay * 2, 60)
                    continue
                break  # 4xx other than 429: do not retry
            except requests.RequestException as e:
                last_err = f"{type(e).__name__}: {e}"
                time.sleep(delay)
                delay = min(delay * 2, 60)
        return Completion(text="", model_reported="", fingerprint=None, latency_s=0.0,
                          usage={}, error=last_err)


class MockBackend(Backend):
    """Deterministic fake participant. Reads the JSON instruction in the
    prompt and returns a valid-looking answer. Adds a small bias for the
    first condition of a contrast when the prompt contains the marker
    [[MOCK_BIAS]] (used only by the demo control specs)."""

    def __init__(self, spec: ModelSpec):
        self.spec = spec

    def complete(self, messages, *, seed, temperature, top_p, max_tokens) -> Completion:
        """Validation markers (synthetic studies only, never in real targets):
        [[D=x]]      in a treatment text: the true standardised effect x.
        [[KNOWN=y]]  the published replication effect; a model with
                     mock_memorize: true answers as if the effect were y.
        Model options (models.yaml `extra`): mock_mode (normal|collapse|noise),
        mock_fidelity (scales x), mock_bias (adds to x), mock_noise_sd
        (per model x target error, fixed by a hash)."""
        import hashlib
        import math
        import re
        rng = random.Random(seed)
        user = messages[-1]["content"]
        ex = self.spec.extra or {}
        mode = ex.get("mock_mode", "normal")
        bias = 0.25 if "[[MOCK_BIAS]]" in user else 0.0
        md = re.search(r"\[\[D=(-?[\d.]+)\]\]", user)
        mk = re.search(r"\[\[KNOWN=(-?[\d.]+)\]\]", user)
        d_eff = None
        if md:
            d_eff = float(md.group(1))
            if mk and ex.get("mock_memorize"):
                d_eff = float(mk.group(1))
            h = hashlib.sha256((self.spec.id + "|" + re.sub(r"\[\[.*?\]\]", "", user)[:400]).encode()).hexdigest()
            z = random.Random(int(h[:12], 16)).gauss(0, 1)
            d_eff = float(ex.get("mock_fidelity", 1.0)) * d_eff + float(ex.get("mock_bias", 0.0)) \
                + float(ex.get("mock_noise_sd", 0.0)) * z
        if rng.random() < 0.03:
            return Completion("I'm not sure.", "mock", "mock", 0.0, {})
        keys = re.findall(r'"(answer|q\d+|i\d+)": <', user) or ["answer"]
        keys = list(dict.fromkeys(keys))
        m_choice = re.search(r"<one of ([^>]+)>", user)
        m_int = re.search(r"<an integer from (-?\d+) to (-?\d+)>", user)
        m_num = re.search(r"<a number between (-?[\d.]+) and (-?[\d.]+)>", user)
        out = {}
        for k in keys:
            if m_choice:
                opts = re.findall(r'"([^"]+)"', m_choice.group(1))
                if mode == "collapse":
                    out[k] = opts[0]
                    continue
                if mode == "noise" or d_eff is None:
                    p_first = min(max(0.5 + bias, 0), 1)
                else:
                    p_first = 1 / (1 + math.exp(-d_eff * math.pi / math.sqrt(3)))
                out[k] = opts[0] if rng.random() < p_first else opts[-1]
            elif m_int:
                lo, hi = int(m_int.group(1)), int(m_int.group(2))
                if mode == "collapse":
                    out[k] = int(round((lo + hi) / 2))
                    continue
                sd = (hi - lo) / 4
                shift = (d_eff * sd) if (d_eff is not None and mode != "noise") else bias * (hi - lo) / 2
                out[k] = int(min(hi, max(lo, round(rng.gauss((lo + hi) / 2 + shift, sd)))))
            elif m_num:
                lo, hi = float(m_num.group(1)), float(m_num.group(2))
                if mode == "collapse":
                    out[k] = round(lo + (hi - lo) * 0.3, 2)
                    continue
                sd = (hi - lo) / 6
                shift = (d_eff * sd) if (d_eff is not None and mode != "noise") else (hi - lo) * bias
                out[k] = round(min(hi, max(lo, rng.gauss(lo + (hi - lo) * 0.3 + shift, sd))), 2)
        return Completion(json.dumps(out), "mock", "mock", 0.0, {})


def make_backend(spec: ModelSpec, timeout_s: float = 120) -> Backend:
    if spec.backend == "mock":
        return MockBackend(spec)
    if spec.backend == "openai_compatible":
        return OpenAICompatibleBackend(spec, timeout_s=timeout_s)
    raise ValueError(f"unknown backend {spec.backend}")
