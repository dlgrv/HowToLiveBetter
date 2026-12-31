"""Keep the React UI reusable and the graphics engine out of page code."""

import hashlib
import json
import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "glass/src"
VENDOR = SRC / "vendor/liquid-glass"


def test_liquid_glass_matches_pinned_snapshot():
    lock = json.loads(VENDOR.with_suffix(".lock.json").read_text(encoding="utf-8"))
    assert re.fullmatch(r"[a-f0-9]{40}", lock["revision"])
    assert {"LICENSE", "index.ts", "glass-layer.tsx", "controls/Switch.tsx"} <= lock["files"].keys()
    actual = {
        path.relative_to(VENDOR).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in VENDOR.rglob("*")
        if path.is_file() and not path.name.startswith(".")
    }
    assert actual == lock["files"]


def test_features_use_public_ui_controls():
    entry = SRC / "ui/index.js"
    assert entry.is_file()
    assert (SRC / "app.jsx").is_file()
    for path in SRC.glob("*.js*"):
        source = path.read_text(encoding="utf-8")
        assert not re.search(r"<(button|svg)\b|\bdata-glass-", source), path.name
        assert "vendor/" not in source, path.name
        assert "@ui-sdk/" not in source, path.name
        imports = re.findall(r"from ['\"](\./ui/[^'\"]+)['\"]", source)
        assert all(SRC / name == entry for name in imports), path.name


def test_kit_keeps_features_and_optional_webgl_separate():
    for path in (SRC / "ui").glob("*.js*"):
        source = path.read_text(encoding="utf-8")
        imports = re.findall(r"(?:from\s+|import\s*\(?\s*)['\"]([^'\"]+)['\"]", source)
        for name in imports:
            if name.startswith("../vendor/liquid-glass/"):
                module = name.removeprefix("../vendor/liquid-glass/")
                assert module in {
                    "controls/Checkbox",
                    "glass-button",
                    "glass-button-group",
                    "glass-card",
                    "glass-dropdown-menu",
                    "glass-input",
                    "glass-popover",
                    "glass-select",
                    "glass-toast",
                    "glass-layer",
                    "glass-popup",
                    "glass-gather",
                    "engine",
                    "controls/glass/runtime",
                }, (path.name, name)
                if module in {"engine", "controls/glass/runtime", "glass-gather"}:
                    assert path.name in {"glass-layer.jsx", "engine.js"}
                continue
            if path.name == "preferences.js" and name in {
                "@ui-sdk/core",
                "@ui-sdk/react/preferences",
            }:
                continue
            assert not name.startswith(("../", "@ui-sdk/")), (path.name, name)
            if name == "./glass-layer.jsx":
                assert path.name == "Glass.jsx"
                assert "import('./glass-layer.jsx')" in source


def test_shipped_renderer_is_optional_and_licenses_are_present():
    assets = SRC.parents[3] / "site/assets"
    app = (assets / "app.min.js").read_text(encoding="utf-8")
    gpu = (assets / "ui-v8/glass-layer.js").read_text(encoding="utf-8")
    css = (assets / "ui-v8/controls.css").read_text(encoding="utf-8")
    assert "#version 300 es" not in app
    assert "#version 300 es" in gpu
    assert re.findall(r'import\("([^"]+)"\)', app) == ["./ui-v8/glass-layer.js"]
    assert "@ui-sdk/core" in app
    assert "@ui-sdk/react" in app
    assert "Apache License" in app
    assert "Tailwind Labs" in css
    assert ".toolbar-popup" in css
