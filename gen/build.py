"""Publishes the static draft preview: copies static/ to dist/ unchanged.

The earlier CMS demo (generator, content/, Sveltia /admin) lives in git
history at commit 3ace0da.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC, DIST = ROOT / "static", ROOT / "dist"
if DIST.exists():
    shutil.rmtree(DIST)
shutil.copytree(STATIC, DIST)
(DIST / ".nojekyll").write_text("")
(DIST / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
print("Published", sorted(p.name for p in DIST.iterdir()))
