"""Take still pictures of an animated diagram at chosen moments -- to check it LOOKS right.

An SVG animation is just time; this freezes it at the seconds you ask for and screenshots it with
a headless Chrome (a throwaway profile, so it never touches your own browser).

    uv run python scripts/preview_diagram.py agent-loop-preview            # 4 evenly spaced frames
    uv run python scripts/preview_diagram.py agent-loop-preview --at 0 6.5 12
    uv run python scripts/preview_diagram.py agent-loop-preview --out /tmp/shots

Prints the PNG paths. Needs Chrome/Chromium (set CHROME_BIN if it is somewhere unusual).
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome",
    "chromium",
    "chromium-browser",
]


def find_chrome() -> str:
    env = os.environ.get("CHROME_BIN")
    for cand in ([env] if env else []) + CANDIDATES:
        path = cand if Path(cand).exists() else shutil.which(cand)
        if path:
            return path
    raise SystemExit("No Chrome/Chromium found. Install one or set CHROME_BIN=/path/to/chrome.")


def find_svg(name: str) -> Path:
    hits = [
        p
        for base in ("modules", "engagements", "fde", "docs")
        for p in (ROOT / base).rglob(f"assets/{name}.svg")
    ]
    if not hits:
        raise SystemExit(f"No assets/{name}.svg found. Run scripts/build_diagrams.py first.")
    return hits[0]


def loop_seconds(svg: str) -> float:
    durs = [float(m) for m in re.findall(r'dur="([\d.]+)s"', svg)]
    return max(durs) if durs else 10.0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("name", help="diagram name (the file name without .svg)")
    ap.add_argument(
        "--at", type=float, nargs="*", help="seconds into the loop (default: 4 spread frames)"
    )
    ap.add_argument("--out", default=str(Path(tempfile.gettempdir()) / "academy-diagram-previews"))
    args = ap.parse_args()

    svg_path = find_svg(args.name)
    svg = svg_path.read_text()
    m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg)
    assert m, "diagram has no viewBox"
    w, h = int(float(m.group(1))), int(float(m.group(2)))
    total = loop_seconds(svg)
    times = args.at if args.at else [round(total * f, 1) for f in (0.02, 0.3, 0.6, 0.9)]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    chrome = find_chrome()
    profile = tempfile.mkdtemp(prefix="academy-chrome-")
    try:
        for t in times:
            html = (
                "<!doctype html><meta charset=utf-8><style>html,body{margin:0;background:#fff}</style>"
                f"{svg}<script>const s=document.querySelector('svg');s.pauseAnimations();s.setCurrentTime({t});</script>"
            )
            page = Path(profile) / f"frame_{t}.html"
            page.write_text(html)
            png = out / f"{args.name}_t{t:g}.png"
            subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-first-run",
                    f"--user-data-dir={profile}/data",
                    "--hide-scrollbars",
                    f"--window-size={w},{h}",
                    f"--screenshot={png}",
                    page.as_uri(),
                ],
                check=True,
                capture_output=True,
                timeout=90,
            )
            print(png)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    print(f"(loop is {total:g}s long)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
