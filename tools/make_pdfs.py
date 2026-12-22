# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Make readable, colourful PDFs of the main documents: Markdown -> HTML (pandoc) -> PDF (headless Chrome).

    python tools/make_pdfs.py <out-folder> [extra.md ...]
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = [("docs/INTRODUCTION.md", "Introduction"), ("docs/PROJECT_BRIEF.md", "Project_Brief"),
        ("docs/IMPACT.md", "Impact"), ("docs/MODEL_CARD.md", "Model_Card"), ("docs/DATA_CARD.md", "Data_Card"),
        ("docs/PROTOCOL.md", "Protocol"), ("docs/DECISIONS.md", "Decisions"), ("REPRODUCE.md", "Reproduce"),
        ("README.md", "Read_Me_First"), ("docs/EXPLORATORY_VALIDATION.md", "Exploratory_Validation"),
        ("docs/AMENDMENT_1.md", "Amendment_1"), ("docs/DEVIATIONS.md", "Deviations"), ("ISSUES.md", "Issues")]
CSS = """body{font-family:'DejaVu Sans',Arial,sans-serif;font-size:10.5pt;line-height:1.5;color:#1d1d1f;max-width:none;margin:0}
h1{color:#fff;background:linear-gradient(90deg,#2a78d6,#7b3fbf 60%,#d55e00);padding:14px 18px;border-radius:8px;font-size:20pt}
h2{color:#2a78d6;border-bottom:2px solid #e3ecf8;padding-bottom:3px;margin-top:22px}
h3{color:#7b3fbf}
table{border-collapse:collapse;width:100%;font-size:8.5pt;margin:8px 0}
th{background:#eef4fc;color:#123}td,th{border:1px solid #d6dbe3;padding:4px 6px;vertical-align:top}
tr:nth-child(even) td{background:#fafbfd}
code{background:#f3f4f7;padding:1px 4px;border-radius:3px;font-size:9pt;word-break:break-all}
pre{background:#f3f4f7;padding:8px;border-radius:6px;white-space:pre-wrap;font-size:8.5pt}
blockquote{border-left:4px solid #d55e00;margin:8px 0;padding:4px 12px;background:#fff7f0}
a{color:#2a78d6}img{max-width:100%}
.byline{color:#555;font-size:9pt;margin:0 0 14px}
@page{size:A4;margin:16mm 14mm}"""
BY = ("KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID 0009-0008-5261-043X · "
      "Conducted independently; not an official Brunel University London project.")


def _offline(text: str) -> str:
    """Drop remote banner/badge images and mermaid blocks (they need the network or a browser renderer)."""
    import re
    text = re.sub(r'<p align="center">.*?</p>', "", text, flags=re.S)
    text = re.sub(r"```mermaid.*?```", "", text, flags=re.S)
    return "\n".join(ln for ln in text.splitlines() if "img.shields.io" not in ln and "badge.svg" not in ln)


def pdf(md: Path, out: Path, title: str) -> None:
    with tempfile.TemporaryDirectory() as td:
        res = f"{md.resolve().parent}:{ROOT}"
        src = Path(td) / "src.md"
        src.write_text(_offline(md.read_text(encoding="utf-8")), encoding="utf-8")
        md = src
        css = Path(td) / "s.css"
        css.write_text(CSS, encoding="utf-8")
        html = Path(td) / "d.html"
        subprocess.run(["pandoc", str(md), "-f", "gfm", "-t", "html5", "-s", "--metadata", f"pagetitle={title}",
                        "-c", str(css), "--resource-path", res, "--embed-resources", "-o", str(html)], check=True)
        h = html.read_text(encoding="utf-8").replace("<body>", f'<body><p class="byline">{BY}</p>', 1)
        html.write_text(h, encoding="utf-8")
        subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={out}", html.as_uri()], check=True, capture_output=True)
    print(f"{out.name}: {out.stat().st_size:,} bytes")


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for rel, name in DOCS:
        pdf(ROOT / rel, out / f"{name}.pdf", name.replace("_", " "))
    for extra in sys.argv[2:]:
        p = Path(extra)
        pdf(p, out / f"{p.stem.title().replace('_', '_')}.pdf", p.stem)


if __name__ == "__main__":
    main()
