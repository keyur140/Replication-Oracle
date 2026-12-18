# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
# Adapted from the author's EARLY-ACT KP26 tools/osf_upload.py.
"""Upload files or a whole folder to an OSF project or draft registration, then check every upload by SHA-256.

usage: python tools/osf_upload.py <osf-node-id or draft:<draft-node-id>> <file-or-folder> [<osf-folder-name>]

For a registration draft made without a project, use the id of its draft node (the "branched_from" of the draft
registration), written as draft:<id>.

The token is read from the OSF_TOKEN environment variable and is never printed or written anywhere.
A folder is uploaded with its sub-folders. Existing files with the same name are replaced (a new OSF version).
After uploading, the SHA-256 that OSF reports for each file is compared with the local file; any mismatch is an error.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.osf.io/v2"
FILES = "https://files.osf.io/v1/resources"


def _req(method: str, url: str, data: bytes | None = None, ctype: str | None = None) -> dict:
    token = os.environ.get("OSF_TOKEN", "")
    if not token:
        raise SystemExit("OSF_TOKEN is not set.")
    for attempt in range(4):
        rq = urllib.request.Request(url, data=data, method=method)
        rq.add_header("Authorization", f"Bearer {token}")
        if ctype:
            rq.add_header("Content-Type", ctype)
        try:
            with urllib.request.urlopen(rq, timeout=600) as r:
                body = r.read()
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as e:
            if e.code in (409,):
                return {"_conflict": True, "_body": e.read().decode("utf-8", "ignore")[:400]}
            if (e.code >= 500 or (e.code == 404 and method == "GET")) and attempt < 3:  # a just-made folder can briefly answer 404
                time.sleep(2 ** (attempt + 1))
                continue
            raise SystemExit(f"OSF {method} failed ({e.code}): {e.read().decode('utf-8', 'ignore')[:400]}")
        except urllib.error.URLError:
            if attempt < 3:
                time.sleep(2 ** (attempt + 1))
                continue
            raise
    return {}


SKIPPED_EMPTY: list[str] = []


def sha256(p: Path) -> str:
    d = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            d.update(chunk)
    return d.hexdigest()


def list_folder(node: str, path: str = "/") -> dict:
    """name -> item for one osfstorage folder (path '/' or a folder id path like '/abc123/')."""
    out, url = {}, f"{API}/nodes/{node}/files/osfstorage{path}?page[size]=100"
    if node.startswith("draft:"):
        url = f"{API}/draft_nodes/{node[6:]}/files/osfstorage{path}?page[size]=100"
    while url:
        j = _req("GET", url)
        for it in j.get("data", []):
            out[it["attributes"]["name"]] = it
        url = (j.get("links") or {}).get("next")
    return out


def ensure_folder(node: str, parent_path: str, name: str) -> str:
    items = list_folder(node, parent_path)
    if name in items and items[name]["attributes"]["kind"] == "folder":
        return items[name]["attributes"]["path"]
    res = node[6:] if node.startswith("draft:") else node
    j = _req("PUT", f"{FILES}/{res}/providers/osfstorage{parent_path}?kind=folder&name={urllib.parse.quote(name)}")
    if j.get("_conflict"):
        return list_folder(node, parent_path)[name]["attributes"]["path"]
    return j["data"]["attributes"]["path"]


def upload_file(node: str, folder_path: str, f: Path) -> dict:
    res = node[6:] if node.startswith("draft:") else node
    existing = list_folder(node, folder_path).get(f.name)
    data = f.read_bytes()
    local = sha256(f)
    if existing and ((existing["attributes"].get("extra") or {}).get("hashes") or {}).get("sha256") == local:
        print(f"same {f.name} ({len(data):,} bytes) sha256 {local[:16]}... already on OSF")
        return {"name": f.name, "osf_path": existing["attributes"].get("path"), "sha256": local, "bytes": len(data)}
    if existing:
        url = f"{FILES}/{res}/providers/osfstorage{existing['attributes']['path']}?kind=file"
    else:
        url = f"{FILES}/{res}/providers/osfstorage{folder_path}?kind=file&name={urllib.parse.quote(f.name)}"
    j = _req("PUT", url, data=data, ctype="application/octet-stream")
    attrs = j.get("data", {}).get("attributes", {})
    remote = (attrs.get("extra") or {}).get("hashes", {}).get("sha256")
    ok = remote == local
    print(f"{'ok  ' if ok else 'MISMATCH'} {f.name} ({len(data):,} bytes) sha256 {local[:16]}...")
    if not ok:
        raise SystemExit(f"SHA-256 mismatch for {f}: OSF {remote}, local {local}")
    return {"name": f.name, "osf_path": attrs.get("path"), "sha256": local, "bytes": len(data)}


def upload(node: str, src: Path, folder_name: str | None = None) -> list[dict]:
    done = []
    base = ensure_folder(node, "/", folder_name) if folder_name else "/"
    if src.is_file():
        return [upload_file(node, base, src)]
    for d, _, files in sorted(os.walk(src)):
        rel = Path(d).relative_to(src)
        path = base
        for part in rel.parts:
            path = ensure_folder(node, path, part)
        for name in sorted(files):
            p = Path(d) / name
            if p.stat().st_size == 0:
                # OSF storage cannot hold a zero-byte file; empty placeholders (.keep) are listed, not uploaded.
                print(f"skip {p.relative_to(src)} (empty placeholder; OSF cannot store zero-byte files)")
                SKIPPED_EMPTY.append(str(p.relative_to(src)))
                continue
            done.append(upload_file(node, path, p))
    return done


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    out = upload(sys.argv[1], Path(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else None)
    print(f"{len(out)} file(s) uploaded and checked.")
