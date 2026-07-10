"""
Assemble the self-contained interactive dashboard.

Reads the processed payload (data/processed/dashboard_data.json) and injects it
into dashboard/template.html, producing dashboard/index.html — a single file that
runs from a double-click (no server, no CDN, works offline and on GitHub Pages).

Run after src/build_dataset.py:  python dashboard/build_dashboard.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data" / "processed" / "dashboard_data.json"
TEMPLATE = HERE / "template.html"
OUT = HERE / "index.html"


def main() -> None:
    payload = DATA.read_text(encoding="utf-8")
    # Guard against the closing-script-tag edge case inside embedded JSON.
    payload = payload.replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", payload)
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT.relative_to(ROOT)}  ({OUT.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()
