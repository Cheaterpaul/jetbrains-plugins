#!/usr/bin/env python3
"""Generate the Pink Islands Light/Dark themes from JetBrains' bundled Islands themes.

Upstream sources (extracted from IntelliJ's lib/intellij.platform.resources.jar)
live in ./upstream. Tweak the PINK palette below and re-run ./build.sh.
"""
import colorsys
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "src/main/resources/themes"

# --- The pink palette -------------------------------------------------------
# Replaces "white" as a *background* and the light neutral grays that Islands
# Light uses for its window / panel / border layers.
PINK = {
    "pink-white": "#FFF4F7",  # editor, tool windows, popups (was #FFFFFF)
    "gray-160":   "#FCEAF0",  # dialogs, inline backgrounds   (was #F7F8F9)
    "gray-150":   "#F6DDE7",  # main window frame behind islands (was #E9EAEE)
    "gray-140":   "#EFD0DC",  # borders                       (was #DDDFE4)
    "gray-130":   "#E6C3D0",  # stronger borders               (was #D1D3D9)
}
EDITOR_BORDER_ALT = "#EED3DE"  # was #E8E9ED

# Editor color scheme backgrounds (hex without '#')
SCHEME = {
    "ffffff": PINK["pink-white"][1:].lower(),  # TEXT bg, gutter, lookup, docs
    "f5f8fe": "fde8ef",                        # caret row
    "f7f8fa": PINK["gray-160"][1:].lower(),
    "ebecf0": "f6dde7",
    "e4e6eb": "efd0dc",                        # diff separators
}

# ----------------------------------------------------------------------------
# Keys whose value "white" is a background and should become pink.
# (Foreground uses such as text-over-accent, toggle notch stay white.)
WHITE_BG_KEYS = {"layer-1-bg-inline", "layer-2-bg", "Plugins.background",
                 "Checkbox.Background.Default"}


def theme():
    data = json.loads((ROOT / "upstream/ManyIslandsLight.theme.json").read_text())
    data["name"] = "Pink Islands Light"
    data["author"] = "paube"
    data["editorScheme"] = "/themes/PinkIslandsLight.xml"

    colors = data["colors"]
    new_colors = {}
    for k, v in colors.items():
        new_colors[k] = v
        if k == "white":
            new_colors["pink-white"] = PINK["pink-white"]
    for k, v in PINK.items():
        new_colors[k] = v
    new_colors["editor-border-alt"] = EDITOR_BORDER_ALT
    data["colors"] = new_colors

    def walk(node, path):
        for k, v in node.items():
            full = f"{path}.{k}" if path else k
            if isinstance(v, dict):
                walk(v, full)
            elif isinstance(v, str):
                if (k in WHITE_BG_KEYS or full in WHITE_BG_KEYS) and v.upper() in ("WHITE", "#FFFFFF"):
                    node[k] = "pink-white"

    walk(data["colors"], "")
    walk(data["ui"], "")
    (OUT / "PinkIslandsLight.theme.json").write_text(json.dumps(data, indent=2) + "\n")


def scheme():
    xml = (ROOT / "upstream/expUI_lightScheme.xml").read_text()
    xml = xml.replace('<scheme name="Light"', '<scheme name="Pink Islands Light"', 1)
    xml = re.sub(r'\s*<property name="(lcNameBundle|lcNameKey)">[^<]*</property>', "", xml)

    def sub(m):
        name, val = m.group(1), m.group(2).lower()
        return m.group(0).replace(m.group(2), SCHEME.get(val, m.group(2)))

    # Only recolor background-ish options, never foregrounds.
    xml = re.sub(r'<option name="(BACKGROUND|[A-Z_]*(?:BACKGROUND|COLOR|HINT))" value="([0-9a-fA-F]{6})"',
                 sub, xml)
    (OUT / "PinkIslandsLight.xml").write_text(xml)


# --- Dark pink ---------------------------------------------------------------
# Islands Dark builds every background/border layer from the dark neutral grays
# (gray-10 .. gray-60, plus a few raw hexes). Each such neutral is re-hued to
# pink, keeping its lightness, so contrast and layering stay exactly as upstream.
DARK_HUE = 330 / 360       # pink
DARK_SAT = 0.32            # how pink the darks get (0 = upstream gray)
DARK_MAX_LIGHTNESS = 0.36  # only tint colors at most this light (backgrounds)
DARK_MAX_SOURCE_SAT = 0.15 # leave already-colored values (diff green etc.) alone


def tint_dark(hexstr):
    """Re-hue a dark neutral '#RRGGBB[AA]' / 'RRGGBB' to pink; else return unchanged."""
    h = hexstr.lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}([0-9a-fA-F]{2})?", h):
        return hexstr
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    _, l, s = colorsys.rgb_to_hls(r, g, b)
    if l > DARK_MAX_LIGHTNESS or s > DARK_MAX_SOURCE_SAT or l == 0:
        return hexstr
    r, g, b = colorsys.hls_to_rgb(DARK_HUE, l, DARK_SAT)
    out = "".join(f"{round(c * 255):02X}" for c in (r, g, b)) + h[6:].upper()
    if not hexstr.startswith("#"):
        out = out.lower() if hexstr == hexstr.lower() else out
    return ("#" if hexstr.startswith("#") else "") + out


def theme_dark():
    data = json.loads((ROOT / "upstream/ManyIslandsDark.theme.json").read_text())
    data["name"] = "Pink Islands Dark"
    data["author"] = "paube"
    data["editorScheme"] = "/themes/PinkIslandsDark.xml"

    def walk(node):
        for k, v in node.items():
            if isinstance(v, dict):
                walk(v)
            elif isinstance(v, str) and v.startswith("#"):
                node[k] = tint_dark(v)

    walk(data["colors"])
    walk(data["ui"])
    (OUT / "PinkIslandsDark.theme.json").write_text(json.dumps(data, indent=2) + "\n")


def scheme_dark():
    xml = (ROOT / "upstream/IslandSchemeDark.xml").read_text()
    xml = xml.replace('<scheme name="Islands Dark"', '<scheme name="Pink Islands Dark"', 1)
    xml = re.sub(r'\s*<property name="(lcNameBundle|lcNameKey)">[^<]*</property>', "", xml)
    # Only background-ish options; foregrounds are light so tint_dark skips them anyway.
    xml = re.sub(r'(<option name="(?:BACKGROUND|[A-Z_]*(?:BACKGROUND|COLOR|HINT|KEY))" value=")([0-9a-fA-F]{6})"',
                 lambda m: f'{m.group(1)}{tint_dark(m.group(2))}"', xml)
    (OUT / "PinkIslandsDark.xml").write_text(xml)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    theme()
    scheme()
    theme_dark()
    scheme_dark()
    print("generated", *sorted(p.name for p in OUT.iterdir()))
