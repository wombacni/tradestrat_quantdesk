import importlib.util
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("stamp_assets", ROOT / "scripts" / "stamp_assets.py")
stamp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stamp)


def test_html_and_imports_are_stamped_once():
    html = ('<link rel="stylesheet" href="assets/style.css">'
            '<script type="module" src="assets/app.js"></script>')
    out = stamp.stamp_html(html, "abc123")
    assert 'href="assets/style.css?v=abc123"' in out and 'src="assets/app.js?v=abc123"' in out
    assert stamp.stamp_html(out, "def456").count("?v=") == 2          # re-stamping replaces
    js = ('import { a } from "./util.js";\nconst m = await import("./charts.js");\n'
          'import "./x.js";\nfetch("data/a.json");')
    out = stamp.stamp_js(js, "abc123")
    assert out.count("?v=abc123") == 3 and '"data/a.json"' in out


def test_every_module_reference_in_the_real_site_gets_a_version(tmp_path):
    site = tmp_path / "site"
    shutil.copytree(ROOT / "site", site, ignore=shutil.ignore_patterns("data", "fonts"))
    assert stamp.stamp_site(site, "abc123") >= 2
    assert "style.css?v=abc123" in (site / "index.html").read_text()
    for p in (site / "assets").glob("*.js"):
        for ref in re.findall(r'(?:from|import)\s*\(?\s*"(\./[^"]+)"', p.read_text()):
            assert ref.endswith("?v=abc123"), (p.name, ref)
