# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Draw the pictures used in the documents (docs/img/*.png). Style follows the author's EARLY-ACT KP26 tools.

    python tools/make_visuals.py

Every number in a picture is read from the package's own files (targets/specs, config/models.yaml,
config/study.yaml, docs/power_by_target_count_*.csv, docs/pilot/*.json, the latest plan lock), so the pictures
can be regenerated and checked. Explainer pictures contain no results. No replication outcome is shown anywhere:
none has been entered. Colours: live targets violet, post-cutoff targets blue; primary models blue, robustness
models orange. Green and red mean only "may / may not forecast" and always come with words or symbols.
"""
import csv
import json
import sys
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from oracle.config import load_config  # noqa: E402
from oracle.targets import load_targets, model_may_forecast  # noqa: E402

IMG = ROOT / "docs" / "img"
SURF, INK, INK2, MUTE, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#8a8983", "#e6e4de"
BLUE, ORANGE, VIOLET = "#2a78d6", "#eb6834", "#6250d6"
GOOD, BAD, WARNC = "#0ca30c", "#d03b3b", "#c98500"
TINT = {"blue": "#e8f1fc", "orange": "#fdeee7", "green": "#e7f6e7", "red": "#fbeaea", "yellow": "#fff5db",
        "grey": "#f0efec", "violet": "#eeebfb"}
NICE = {"llama31_8b_local": "Llama 3.1 8B", "llama33_70b": "Llama 3.3 70B", "olmo2_13b_local": "OLMo 2 13B",
        "phi3_medium_local": "Phi-3 medium 14B", "qwen_open": "Qwen 2.5 72B", "mistral_open": "Mistral Nemo 12B",
        "gemma_open": "Gemma 4 31B", "qwen38_27b": "Qwen 3.8 27B", "gpt_oss_120b": "gpt-oss-120b"}

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "figure.facecolor": SURF,
                     "axes.facecolor": SURF, "savefig.facecolor": SURF, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": False, "legend.frameon": False})


def save(fig, name):
    IMG.mkdir(parents=True, exist_ok=True)
    fig.savefig(IMG / name, dpi=200, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print("drawn", name)


def box(ax, x, y, w, h, title, lines, fill, edge, title_size=9, size=7.6):
    fh = ax.figure.get_figheight()
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=0.018", fc=fill, ec=edge, lw=1.2,
                                clip_on=False))
    ax.text(x + w / 2, y + h - 0.11 / fh, title, ha="center", va="top", fontsize=title_size, fontweight="bold", color=INK)
    ax.text(x + w / 2, y + h - 0.36 / fh, "\n".join(lines), ha="center", va="top", fontsize=size, color=INK2,
            linespacing=1.4)


def arrow(ax, x0, y0, x1, y1):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=13, lw=1.4, color=INK2))


def blank(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    fig.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.02)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    return fig, ax


def d(s):
    return date.fromisoformat(str(s)[:10])


def short(tid):
    p = tid.split("_")
    import re as _re
    name = _re.sub(r"(\D)(\d{4})$", r"\1 \2", p[2])
    return f"{name} {p[3]} {' '.join(p[4:])}".replace("FoxRottenstreich", "Fox & Rottenstreich").replace(
        "GrayWegner", "Gray & Wegner").replace("OlivolaShafir", "Olivola & Shafir")


# ------------------------------------------------------------------------------------------- data
CFG = load_config(model_set="all")
MODELS = [m for m in CFG.models if m.enabled and not m.is_mock]
PRIMARY = [m for m in MODELS if m.model_set == "primary"]
ROBUST = [m for m in MODELS if m.model_set == "robustness"]
TARGETS = load_targets(include_controls=False)
CONTROLS = [t for t in load_targets() if t.role != "target"]
LIVE = [t for t in TARGETS if t.arm == "live"]
POST = [t for t in TARGETS if t.arm == "post_cutoff"]
STUDY = __import__("yaml").safe_load((ROOT / "config" / "study.yaml").read_text(encoding="utf-8"))
WAVES = STUDY["waves"]
PLANS = sorted((ROOT / "registry").glob("PLAN-*/plan.json"))
PLAN = json.loads(PLANS[-1].read_text(encoding="utf-8")) if PLANS else None


# ------------------------------------------------------------------------------------------- explainers
def fig_how_it_works():
    fig, ax = blank(7.6, 3.8)
    ax.text(0, 0.99, "How the Replication Oracle works, from a published study to a public score", fontsize=11,
            fontweight="bold", va="top")
    w, h, y1, y2 = 0.222, 0.36, 0.50, 0.03
    xs = [0.0, 0.259, 0.518, 0.778]
    S = 7.1
    box(ax, xs[0], y1, w, h, "1. Pick a study", ["A psychology finding that a", "team is re-testing now,", "or re-tested after the",
                                                 "models were trained"], TINT["blue"], BLUE, size=S)
    box(ax, xs[1], y1, w, h, "2. Screen and disguise", ["Two screeners check every", "fact against its source.",
                                                        "New names and wording", "so models cannot recall it"],
        TINT["yellow"], WARNC, title_size=8.4, size=S)
    box(ax, xs[2], y1, w, h, "3. Silicon participants", ["Open-weight AI models play", "many different people who",
                                                         "answer the study's real", "questions"], TINT["violet"], VIOLET, title_size=8.4, size=S)
    box(ax, xs[3], y1, w, h, "4. Forecast", ["The simulated effect", "becomes a chance that", "the human replication", "will succeed"],
        TINT["orange"], ORANGE, size=S)
    box(ax, xs[3], y2, w, h, "5. Sealed", ["Plan and forecasts are", "fingerprinted (SHA-256) and", "registered on OSF BEFORE",
                                           "the human results are out"], TINT["grey"], "#595855")
    box(ax, xs[2], y2, w, h, "6. Real result arrives", ["The human replication", "reports. Only then is its", "outcome entered"],
        TINT["green"], GOOD)
    box(ax, xs[1], y2, w, h, "7. Scored in public", ["Hits and misses are all", "counted, against a simple", "baseline that uses only",
                                                     "the original p-value and N"], TINT["blue"], BLUE)
    box(ax, xs[0], y2, w, h, "8. People decide", ["A forecast helps choose", "which studies to re-test", "first. It never replaces",
                                                  "a real replication"], TINT["red"], BAD)
    for i in range(3):
        arrow(ax, xs[i] + w + 0.008, y1 + h / 2, xs[i + 1] - 0.008, y1 + h / 2)
    arrow(ax, xs[3] + w / 2, y1 - 0.02, xs[3] + w / 2, y2 + h + 0.02)
    for i in (3, 2, 1):
        arrow(ax, xs[i] - 0.008, y2 + h / 2, xs[i - 1] + w + 0.008, y2 + h / 2)
    save(fig, "how_it_works.png")


def fig_two_locks():
    fig, ax = blank(7.6, 2.2)
    ax.text(0, 0.99, "Two locks: the plan is sealed first, the forecasts second, both before any outcome", fontsize=11,
            fontweight="bold", va="top")
    w, h, y = 0.17, 0.72, 0.02
    xs = [0.0, 0.207, 0.414, 0.621, 0.828]
    T = 7.8
    box(ax, xs[0], y, w, h, "Step 1: lock plan", ["Code, settings, targets,", "disguises and documents", "fingerprinted (SHA-256)", "into one root hash"], TINT["violet"], VIOLET, title_size=T, size=6.8)
    box(ax, xs[1], y, w, h, "Register on OSF", ["Public, time-stamped", "with every file and", "PDF, checked by", "SHA-256"],
        TINT["grey"], "#595855", title_size=T, size=6.8)
    box(ax, xs[2], y, w, h, "Step 2: run models", ["Free GPU notebooks", "and low-cost APIs.", "Code must still match", "the plan lock or the", "run refuses"],
        TINT["yellow"], WARNC, title_size=T, size=6.8)
    box(ax, xs[3], y, w, h, "Lock forecasts", ["Every raw reply and", "forecast fingerprinted", "and registered on OSF", "as a linked record"],
        TINT["orange"], ORANGE, title_size=T, size=6.8)
    box(ax, xs[4], y, w, h, "Outcome, then score", ["Human results are", "entered only after", "the forecast lock;", "then scored in public"],
        TINT["green"], GOOD, title_size=T, size=6.8)
    for i in range(4):
        arrow(ax, xs[i] + w + 0.006, y + h / 2, xs[i + 1] - 0.006, y + h / 2)
    save(fig, "two_locks.png")


def fig_silicon_sample():
    fig, ax = blank(7.6, 2.0)
    ax.text(0, 0.99, "What a 'silicon sample' is (explainer, no results)", fontsize=11, fontweight="bold", va="top")
    box(ax, 0.0, 0.02, 0.27, 0.80, "The study's question", ["Two versions of one story,", "e.g. money won vs money", "earned, then: 'How likely",
                                                           "are you to buy the phone?'", "(1 to 7)"], TINT["blue"], BLUE, size=7)
    box(ax, 0.365, 0.02, 0.27, 0.80, "Many simulated people", ["Each model answers as", "many different people", "(age, gender, country),",
                                                              "each shown one version", "at random"], TINT["violet"], VIOLET, size=7)
    box(ax, 0.73, 0.02, 0.27, 0.80, "Forecast", ["Compare the two groups:", "how big and how sure is", "the difference? That", "becomes the chance the",
                                                "human study replicates"], TINT["orange"], ORANGE, size=7)
    arrow(ax, 0.277, 0.43, 0.358, 0.43)
    arrow(ax, 0.642, 0.43, 0.723, 0.43)
    save(fig, "silicon_sample.png")


# ------------------------------------------------------------------------------------------- study facts
def fig_key_numbers():
    import subprocess
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"], cwd=ROOT,
                         capture_output=True, text=True).stdout
    n_tests = sum(1 for line in out.splitlines() if "::" in line)
    tiles = [(str(len(TARGETS)), "approved targets\nin Wave 0", BLUE), (f"{len(LIVE)} + {len(POST)}", "live + post-cutoff\ntargets", VIOLET),
             (str(len(PRIMARY)), "primary models\n(main test)", BLUE), (str(len(ROBUST)), "robustness models\n(newer)", ORANGE),
             (str(len(CONTROLS)), "active known-answer\ncontrols", WARNC), (str(WAVES["main_test_targets"]), "targets that start\nthe main test", GOOD),
             (f"{sum(1 for m in MODELS if m.is_pinned)} of {len(MODELS)}", "models pinned to\nexact weights", "#595855"),
             (str(n_tests), "automatic tests\nin the package", INK2)]
    fig, ax = blank(7.6, 2.3)
    ax.text(0, 0.99, "Key numbers (read from the package files)", fontsize=11, fontweight="bold", va="top")
    for i, (num, lab, col) in enumerate(tiles):
        x, y = (i % 4) * 0.25, 0.47 if i < 4 else 0.02
        ax.add_patch(FancyBboxPatch((x + 0.005, y), 0.235, 0.38, boxstyle="round,pad=0,rounding_size=0.02", fc=SURF, ec=GRID, lw=1))
        ax.add_patch(plt.Rectangle((x + 0.005, y + 0.06), 0.008, 0.26, color=col))
        ax.text(x + 0.03, y + 0.27, num, fontsize=15, fontweight="bold", va="center")
        ax.text(x + 0.03, y + 0.11, lab, fontsize=7.2, color=INK2, va="center", linespacing=1.2)
    save(fig, "key_numbers.png")


def fig_targets():
    rows = sorted(TARGETS, key=lambda t: (t.arm != "live", t.id))
    fig, ax = plt.subplots(figsize=(7.6, 0.27 * len(rows) + 1.0))
    ys = list(range(len(rows)))[::-1]
    for y, t in zip(ys, rows):
        col = VIOLET if t.arm == "live" else BLUE
        dv = abs(float(t.raw["original"]["effect_d"]))
        ax.barh(y, dv, height=0.62, color=col)
        ax.text(dv + 0.04, y, f"{dv:.2f}", va="center", fontsize=7, color=INK2)
    ax.set_yticks(ys); ax.set_yticklabels([short(t.id) for t in rows], fontsize=7)
    ax.set_xlabel("Size of the ORIGINAL study's effect (Cohen's d, absolute). Replication outcomes are not shown: none is entered.",
                  fontsize=7.5)
    ax.tick_params(axis="y", length=0)
    ax.set_title(f"The {len(rows)} Wave 0 targets: {len(LIVE)} live (violet) and {len(POST)} post-cutoff (blue)", loc="left",
                 fontsize=10.5, fontweight="bold")
    ax.xaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
    save(fig, "targets_original_effects.png")


def fig_model_timeline():
    fig, ax = plt.subplots(figsize=(7.6, 3.9))
    ms = sorted(PRIMARY, key=lambda m: m.training_cutoff) + sorted(ROBUST, key=lambda m: m.training_cutoff)
    ys = list(range(len(ms)))[::-1]
    for y, m in zip(ys, ms):
        col = BLUE if m.model_set == "primary" else ORANGE
        ax.plot([d(m.training_cutoff)], [y], "o", ms=8, color=col, mec=SURF, mew=1.5, zorder=3)
        ax.text(d(m.training_cutoff), y + 0.38, m.training_cutoff, fontsize=6.5, color=INK2, ha="center")
    for t in POST:
        ax.axvline(d(t.replication["first_public_date"]), color=GRID, lw=1, zorder=0)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{NICE.get(m.id, m.id)} ({'primary' if m.model_set == 'primary' else 'robustness'})" for m in ms], fontsize=7.5)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    lo, hi = d("2023-06-01"), d("2026-10-01")
    ax.set_xlim(lo, hi)
    ax.set_title("Training cutoff of each model (dot) and the dates post-cutoff results first went public (grey lines)",
                 loc="left", fontsize=9.5, fontweight="bold")
    ax.set_xlabel("A model may forecast a post-cutoff target only if the result went public AFTER its own cutoff (rule D27)",
                  fontsize=7.5)
    save(fig, "models_and_cutoffs.png")


def fig_date_rule():
    ms = PRIMARY + ROBUST
    rows = sorted(TARGETS, key=lambda t: (t.arm != "live", t.id))
    fig, ax = plt.subplots(figsize=(7.6, 0.25 * len(rows) + 1.9))
    for j, m in enumerate(ms):
        for i, t in enumerate(rows):
            ok = model_may_forecast(t, m.training_cutoff)
            ax.add_patch(plt.Rectangle((j + 0.04, len(rows) - 1 - i + 0.06), 0.92, 0.88,
                                       color=TINT["green"] if ok else TINT["red"], ec=SURF))
            ax.text(j + 0.5, len(rows) - 1 - i + 0.5, "✓" if ok else "✗", ha="center", va="center", fontsize=7,
                    color=GOOD if ok else BAD)
    ax.set_xlim(0, len(ms)); ax.set_ylim(0, len(rows))
    ax.set_xticks([j + 0.5 for j in range(len(ms))])
    ax.set_xticklabels([NICE.get(m.id, m.id) for m in ms], rotation=40, ha="right", fontsize=7)
    for lab, m in zip(ax.get_xticklabels(), ms):
        lab.set_color(BLUE if m.model_set == "primary" else ORANGE)
    ax.set_yticks([len(rows) - 1 - i + 0.5 for i in range(len(rows))])
    ax.set_yticklabels([short(t.id) for t in rows], fontsize=6.8)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.axvline(len(PRIMARY), color=INK2, lw=1)
    n_rob = sum(1 for t in rows if any(model_may_forecast(t, m.training_cutoff) for m in ROBUST))
    ax.set_title(f"Who may forecast what. ✓ = may forecast, ✗ = result public before the model's cutoff.\n"
                 f"Primary models (blue) may forecast all {len(rows)}; the robustness set (orange) can use {n_rob}.",
                 loc="left", fontsize=9, fontweight="bold")
    save(fig, "date_rule_matrix.png")


def fig_timeline():
    ev = [("2023-10-31", "Phi-3 cutoff", BLUE), ("2023-12-31", "Llama and OLMo cutoffs\n(latest primary)", BLUE)]
    pub = sorted(d(t.replication["first_public_date"]) for t in POST)
    ev += [(str(pub[0]), f"first of {len(POST)} post-cutoff\nresults public", VIOLET), (str(pub[-1]), "last one public", VIOLET),
           ("2026-12-18", "plan locked\n(step 1)", "#595855"), (WAVES["main_test_end_date"], "main test at the latest\n"
                                                                  f"(or at {WAVES['main_test_targets']} targets)", GOOD)]
    fig, ax = plt.subplots(figsize=(7.6, 2.4))
    ax.axhline(0, color=INK2, lw=1.4)
    heights = [0.45, -0.55, 0.85, -0.55, 0.55, -0.6]
    for k, (dt, lab, col) in enumerate(ev):
        y = heights[k]
        ax.plot([d(dt)], [0], "o", ms=8, color=col, mec=SURF, mew=1.5, zorder=3)
        ax.plot([d(dt), d(dt)], [0, y * 0.8], color=col, lw=1)
        ax.text(d(dt), y, f"{dt}\n{lab}", ha="center", va="center", fontsize=6.8, color=INK, linespacing=1.25)
    ax.axvspan(d("2026-12-18"), d(WAVES["main_test_end_date"]), color=TINT["green"], zorder=0)
    ax.text(d("2027-12-01"), -0.2, "rolling locked waves: new targets join, each locked before its outcome",
            fontsize=6, color=INK2, ha="center")
    ax.set_ylim(-1.0, 1.15); ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.xaxis.set_major_locator(mdates.YearLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_xlim(d("2023-04-01"), d("2029-06-01"))
    ax.set_title("Timeline: why the models cannot have seen the answers", loc="left", fontsize=10.5, fontweight="bold")
    save(fig, "timeline.png")


def fig_power():
    src = sorted((ROOT / "docs").glob("power_by_target_count_*.csv"))[-1]
    rows = list(csv.DictReader(src.open(encoding="utf-8")))
    fig, ax = plt.subplots(figsize=(7.6, 3.2))
    cols = {"0.55": "#9fc0ea", "0.65": "#5b96de", "0.75": BLUE}
    for r_s in sorted({r["silicon_signal_r"] for r in rows}):
        pts = [(int(r["n_targets"]), float(r["power_adds_info_beyond_pN"])) for r in rows if r["silicon_signal_r"] == r_s]
        auc = float(next(r["approx_auc_silicon"] for r in rows if r["silicon_signal_r"] == r_s))
        ax.plot(*zip(*pts), "-o", lw=2, ms=5, color=cols.get(r_s, BLUE))
        ax.text(pts[-1][0] + 1.5, pts[-1][1], f"signal r {r_s} (AUC about {auc:.2f})", va="center", fontsize=7, color=INK2)
    ax.axhline(0.8, color=MUTE, lw=1, ls="--"); ax.text(17, 0.815, "80% power", fontsize=7, color=MUTE)
    ax.axvline(len(TARGETS), color=VIOLET, lw=1); ax.text(len(TARGETS) + 0.8, 0.06, f"Wave 0 ({len(TARGETS)})", fontsize=7, color=VIOLET)
    ax.axvline(WAVES["main_test_targets"], color=GOOD, lw=1)
    ax.text(WAVES["main_test_targets"] + 0.8, 0.06, f"main test ({WAVES['main_test_targets']})", fontsize=7, color=GOOD)
    ax.set_xlim(15, 118); ax.set_ylim(0, 1)
    ax.set_xlabel("Number of scored targets"); ax.set_ylabel("Chance to detect the effect (power)")
    ax.yaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.set_title("Planned power of the main test (H1), by simulation before any data (" + src.name + ")", loc="left",
                 fontsize=9.5, fontweight="bold")
    save(fig, "power_by_targets.png")


CONTROL_NAMES = {
    "CTRL_NEG_placebo": "Placebo: cup colour", "CTRL_POS_allowed_forbidden": "Allowed or forbidden wording",
    "CTRL_POS_anchor_babies": "Anchoring: babies born", "CTRL_POS_asian_disease": "Gain or loss framing",
    "CTRL_POS_category_scales": "Low or high answer scales", "CTRL_POS_gamblers_fallacy": "Gambler's fallacy",
    "CTRL_POS_imagined_contact": "Imagined contact", "CTRL_POS_quote_attribution": "Who said the quote",
    "CTRL_POS_reciprocity": "Reciprocity question order", "CTRL_POS_sunk_cost": "Sunk cost",
    "CTRL_POS_ml2_side_effect": "Harmful side effects", "CTRL_POS_ml2_trolley_switch_push": "Trolley: switch or push",
    "CTRL_POS_ml2_less_is_better": "Less is better", "CTRL_POS_ml2_price_framing": "Saving on a cheap item",
    "CTRL_POS_ml2_trolley_side_means": "Trolley: side effect or means", "CTRL_POS_ml2_tempting_fate": "Tempting fate",
    "CTRL_POS_ml2_consumer_label": "Called a consumer", "CTRL_NEG_ml2_incidental_anchor": "Number in a product name",
    "CTRL_NEG_ml2_affect_risk": "Kiss or cash at 1%", "CTRL_NEG_ml2_choose_reject": "Choose or reject"}


def fig_controls():
    """The known human effect of every control: registered ten and the ten of Amendment 1."""
    rows = sorted(CONTROLS, key=lambda t: float(t.raw["known_human_effect_d"]))
    fig, ax = plt.subplots(figsize=(7.6, 0.25 * len(rows) + 1.2))
    for y, t in enumerate(rows):
        v, new = float(t.raw["known_human_effect_d"]), "_ml2_" in t.id
        ax.plot([0, v], [y, y], color=ORANGE if new else BLUE, lw=2, solid_capstyle="round")
        ax.plot(v, y, "o", ms=8, color=ORANGE if new else BLUE, mec=SURF, mew=1.5)
        ax.text(max(v, 0) + 0.07, y, f"{v:.2f}".replace("-", "\u2212"), va="center", fontsize=7, color=INK2)
    ax.axvline(0, color=MUTE, lw=1)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([CONTROL_NAMES.get(t.id, t.id) for t in rows], fontsize=7)
    ax.set_xlim(-0.35, 2.75); ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Known effect in people (Cohen's d), from Many Labs 1 and Many Labs 2", fontsize=7.5)
    n_new = sum("_ml2_" in t.id for t in rows)
    ax.plot([], [], "o-", color=BLUE, lw=2, ms=7, label=f"registered on 18 December ({len(rows) - n_new})")
    ax.plot([], [], "o-", color=ORANGE, lw=2, ms=7, label=f"added by Amendment 1 ({n_new})")
    ax.legend(loc="lower right", fontsize=7.5)
    ax.set_title(f"The {len(rows)} control studies, whose true answers are already known", loc="left", fontsize=10.5, fontweight="bold")
    ax.xaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
    save(fig, "controls_known_effects.png")


def fig_pilot():
    p = sorted((ROOT / "docs" / "pilot").glob("exploratory_controls_*.json"))[-1]
    j = json.loads(p.read_text(encoding="utf-8"))
    pts = [r for r in j["per_control"] if r.get("silicon_d") is not None]
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    lim = max(max(abs(r["human_d"]), abs(r["silicon_d"])) for r in pts) + 0.3
    ax.plot([-lim, lim], [-lim, lim], ls="--", color=MUTE, lw=1)
    pts = sorted(pts, key=lambda r: r["control_id"])
    key = []
    for k, r in enumerate(pts, 1):
        fin = r.get("materials") == "final"
        ax.plot(r["human_d"], r["silicon_d"], "o" if fin else "s", ms=11, color=ORANGE, mfc=ORANGE if fin else SURF, mec=ORANGE, mew=1.4)
        ax.text(r["human_d"], r["silicon_d"], str(k), fontsize=5.6, ha="center", va="center", color=SURF if fin else INK, fontweight="bold")
        nm = r["control_id"].replace("CTRL_POS_", "").replace("CTRL_NEG_", "").replace("_", " ")
        key.append(f"{k:>2}  {nm} ({'expected null' if 'NEG' in r['control_id'] else 'expected effect'})")
    ax.text(1.02, 1.0, "\n".join(key), transform=ax.transAxes, fontsize=6.6, va="top", color=INK2, family="DejaVu Sans Mono")
    ax.axhline(0, color=GRID, lw=1); ax.axvline(0, color=GRID, lw=1)
    ax.set_xlabel("Known human effect (Cohen's d)"); ax.set_ylabel("Silicon effect (Cohen's d)")
    n_missing = len(j["per_control"]) - len(pts)
    ax.set_title(f"EXPLORATORY pilot, {p.stem[-10:]}: one model ({', '.join(j['models'])}), {j['n_per_cell']} per cell, "
                 f"{len(j['per_control'])} controls\nFilled dots: final wording; open squares: draft wording."
                 + (f" {n_missing} control(s) gave no usable estimate." if n_missing else "") + " Not a registered result.",
                 loc="left", fontsize=7.6, fontweight="bold")
    save(fig, "pilot_controls_exploratory.png")


def fig_pilot_usable():
    """Usable controls of Llama 3.3 70B in the pilot of 2026-12-21, on three hosts, against the ten the check needs."""
    j = json.loads((ROOT / "docs" / "pilot" / "pilot_hosts_2026-12-21.json").read_text(encoding="utf-8"))
    nice = {"akashml": "AkashML", "coreweave": "CoreWeave", "parasail": "Parasail"}
    rows = sorted(j["hosts"].items(), key=lambda kv: nice[kv[0]], reverse=True)
    need, n = int(load_config().quality["known_answer_gate"]["min_controls"]), len(j["controls"])
    fig, ax = plt.subplots(figsize=(7.6, 0.46 * len(rows) + 1.15))
    for y, (_, r) in enumerate(rows):
        k = r["usable_controls"]
        ax.barh(y, k, height=0.5, color=BLUE)
        ax.text(k - 0.15, y, str(k), va="center", ha="right", fontsize=10, fontweight="bold", color=SURF)
    ax.axvline(need, color=INK2, lw=1.2, ls=(0, (4, 3)))
    ax.text(need + 0.12, (len(rows) - 1) / 2, f"the check\nneeds {need}", fontsize=8.5, color=INK2, va="center")
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([nice[h] for h, _ in rows], fontsize=8.5)
    ax.set_xlim(0, n + 2.0); ax.set_ylim(-0.6, len(rows) - 0.4); ax.tick_params(axis="y", length=0)
    ax.set_xticks(range(0, n + 1, 2)); ax.set_xlabel(f"Usable control studies, out of the {n} registered", fontsize=8)
    ax.set_title("Pilot of Llama 3.3 70B on three hosting companies: too few usable controls on each", loc="left",
                 fontsize=10, fontweight="bold")
    save(fig, "pilot_usable_controls.png")


if __name__ == "__main__":
    for f in (fig_how_it_works, fig_two_locks, fig_silicon_sample, fig_key_numbers, fig_targets, fig_model_timeline,
              fig_date_rule, fig_timeline, fig_power, fig_controls, fig_pilot, fig_pilot_usable):
        f()
    (IMG / "SOURCES.txt").write_text(
        "Every picture here is drawn by tools/make_visuals.py from the package's own files:\n"
        "targets/specs (original effects, first-public dates), config/models.yaml (models, cutoffs, sets),\n"
        "config/study.yaml (waves), docs/power_by_target_count_*.csv (power), docs/pilot/*.json (exploratory pilot),\n"
        "Explainer pictures (how it works, two locks, silicon sample) hold no results.\n"
        "No replication outcome appears in any picture: none has been entered.\n", encoding="utf-8")
