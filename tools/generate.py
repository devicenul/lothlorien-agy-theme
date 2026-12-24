#!/usr/bin/env python3
"""
Deterministic stdlib-only generator for the Lothlorien (lothlorien-agy-theme) Antigravity theme plugin.

Outputs:
  - themes/lothlorien-light.json
  - themes/lothlorien-dark.json
  - assets/lothlorien-light-home.svg
  - assets/lothlorien-light-chat.svg
  - assets/lothlorien-dark-home.svg
  - assets/lothlorien-dark-chat.svg

Also validates WCAG 2.1 contrast ratios, XML well-formedness, forbidden tokens,
and the <= 400 KiB SVG byte budget.
"""
import base64
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DAY = ROOT / "tools" / "source" / "lothlorien-day-base.jpg"
THEMES_DIR = ROOT / "themes"
ASSETS_DIR = ROOT / "assets"
SVG_BUDGET_BYTES = 400 * 1024  # 400 KiB soft budget (512 KiB hard cap)

THEME_LIGHT = {
    "id": "lothlorien-light",
    "label": "Lothlórien",
    "mode": "light",
    "seeds": {
        "background": "#f8f5ec",
        "foreground": "#21241c",
        "primary": "#8a6312",
        "primaryForeground": "#fdfbf5",
        "codeForeground": "#734e0c",
        "sidebar": "#f0ece0",
        "card": "#f3efe4",
        "homeGlow": "#d9b44a26",
        "border": "#3f42321f",
        "cardBorder": "#3f423229",
        "link": "#1b5e85",
        "success": "#2f6b47",
        "warning": "#915b08",
        "error": "#b0352c",
        "sidebarStrong": "#e6e0d0",
        "cardStrong": "#ebe5d6",
        "borderStrong": "#31362645",
        "cardBorderStrong": "#31362654",
    },
    "syntax": {
        "comment": "#666b5b",
        "punctuation": "#5c6152",
        "property": "#1b5e85",
        "deleted": "#b0352c",
        "inserted": "#2f6b47",
        "tag": "#8a6312",
        "constant": "#8c540a",
        "number": "#915b08",
        "string": "#2d6b45",
        "attrName": "#734e0c",
        "builtin": "#1a6673",
        "operator": "#755228",
        "variable": "#21241c",
        "attrValue": "#2d6b45",
        "keyword": "#6e4085",
        "function": "#1b5e85",
        "className": "#734e0c",
        "regex": "#9e3658",
    },
    "wallpapers": {
        "home": {
            "src": "assets/lothlorien-light-home.svg",
            "rendering": "auto",
            "opacity": 1,
        },
        "chat": {
            "src": "assets/lothlorien-light-chat.svg",
            "rendering": "auto",
            "opacity": 0.42,
        },
    },
}

THEME_DARK = {
    "id": "lothlorien-dark",
    "label": "Lothlórien",
    "mode": "dark",
    "seeds": {
        "background": "#0b111c",
        "foreground": "#e5ebf5",
        "primary": "#ebd07a",
        "primaryForeground": "#141106",
        "codeForeground": "#f2da8d",
        "sidebar": "#0f1726",
        "card": "#141e30",
        "homeGlow": "#8ec5f028",
        "border": "#a4bce01f",
        "cardBorder": "#a4bce029",
        "link": "#84c8eb",
        "success": "#78d1a0",
        "warning": "#f2c65e",
        "error": "#f07875",
        "sidebarStrong": "#080d16",
        "cardStrong": "#1a263d",
        "borderStrong": "#b4ccf045",
        "cardBorderStrong": "#c2d8fa54",
    },
    "syntax": {
        "comment": "#7e90ad",
        "punctuation": "#99aac4",
        "property": "#84c8eb",
        "deleted": "#f07875",
        "inserted": "#78d1a0",
        "tag": "#ebd07a",
        "constant": "#f2c65e",
        "number": "#f2b26b",
        "string": "#8fd6ad",
        "attrName": "#f0d88b",
        "builtin": "#78d1de",
        "operator": "#d6b078",
        "variable": "#e5ebf5",
        "attrValue": "#8fd6ad",
        "keyword": "#c7a8f2",
        "function": "#f0be6e",
        "className": "#f2da8d",
        "regex": "#e691ad",
    },
    "wallpapers": {
        "home": {
            "src": "assets/lothlorien-dark-home.svg",
            "rendering": "auto",
            "opacity": 1,
        },
        "chat": {
            "src": "assets/lothlorien-dark-chat.svg",
            "rendering": "auto",
            "opacity": 0.74,
        },
    },
}


def rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = rel_luminance(fg), rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def check_wcag(theme: dict) -> bool:
    seeds = theme["seeds"]
    syntax = theme["syntax"]
    checks = [
        ("foreground / background", seeds["foreground"], seeds["background"], 4.5),
        ("foreground / card", seeds["foreground"], seeds["card"], 4.5),
        ("primaryForeground / primary", seeds["primaryForeground"], seeds["primary"], 4.5),
        ("codeForeground / background", seeds["codeForeground"], seeds["background"], 3.0),
        ("codeForeground / card", seeds["codeForeground"], seeds["card"], 3.0),
        ("link / background", seeds["link"], seeds["background"], 3.0),
        ("link / card", seeds["link"], seeds["card"], 3.0),
        ("success / background", seeds["success"], seeds["background"], 3.0),
        ("success / card", seeds["success"], seeds["card"], 3.0),
        ("warning / background", seeds["warning"], seeds["background"], 3.0),
        ("warning / card", seeds["warning"], seeds["card"], 3.0),
        ("error / background", seeds["error"], seeds["background"], 3.0),
        ("error / card", seeds["error"], seeds["card"], 3.0),
        ("syntax.comment / background", syntax["comment"], seeds["background"], 3.0),
        ("syntax.comment / card", syntax["comment"], seeds["card"], 3.0),
    ]
    print(f"WCAG 2.1 Contrast Check ({theme['id']}):")
    ok = True
    for name, fg, bg, req in checks:
        ratio = contrast_ratio(fg, bg)
        status = "PASS" if ratio >= req else "LOW"
        if status == "LOW":
            ok = False
        print(f"  {status:4s}  {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
    return ok


def build_mallorn_leaves(is_dark: bool) -> str:
    """Slow-falling golden mallorn leaves drifting lazily through the forest."""
    colors = ["#b8d4f0", "#d9c88c", "#a4c4e8"] if is_dark else ["#f0c44d", "#e3a634", "#f5d76e"]
    op = "0.52" if is_dark else "0.88"
    leaves = [
        (180, 75, 19.5, -2.2, "leaf-a"),
        (365, 110, 24.0, -11.4, "leaf-b"),
        (540, 80, 21.3, -15.8, "leaf-a"),
        (725, 125, 25.7, -6.2, "leaf-b"),
        (915, 90, 20.1, -13.1, "leaf-a"),
        (1095, 115, 23.4, -4.5, "leaf-b"),
        (290, 280, 22.0, -17.3, "leaf-b"),
        (660, 250, 18.8, -8.7, "leaf-a"),
        (980, 290, 24.6, -1.9, "leaf-b"),
    ]
    out = []
    for idx, (x, y, dur, delay, cls) in enumerate(leaves):
        c = colors[idx % len(colors)]
        out.append(
            f'<g transform="translate({x},{y})" opacity="{op}">'
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<ellipse cx="0" cy="0" rx="3.4" ry="1.5" fill="{c}" transform="rotate(-22)"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


def build_star_lanterns() -> str:
    """Ethereal silver-white and pale-gold elven star-lanterns twinkling asynchronously in Caras Galadhon."""
    # (cx, cy, r_core, r_halo, dur, delay, cls, halo_id)
    lanterns = [
        # Left flet arches
        (158, 162, 3.6, 19, 4.7, -0.5, "star-a", "lanternSilver"),
        (204, 152, 4.2, 22, 6.1, -3.4, "star-b", "lanternGold"),
        (254, 154, 4.0, 21, 5.3, -1.8, "star-c", "lanternSilver"),
        (304, 166, 3.6, 18, 7.3, -5.1, "star-a", "lanternGold"),
        # Left-to-center bridge
        (368, 186, 3.0, 15, 5.9, -2.6, "star-b", "lanternSilver"),
        (418, 186, 3.0, 15, 6.7, -4.2, "star-c", "lanternGold"),
        (562, 198, 3.0, 15, 4.3, -1.1, "star-a", "lanternSilver"),
        (612, 206, 3.2, 16, 7.9, -6.0, "star-b", "lanternGold"),
        (662, 214, 3.0, 15, 5.1, -0.9, "star-c", "lanternSilver"),
        # Center flet
        (714, 218, 3.8, 20, 6.3, -3.7, "star-a", "lanternGold"),
        (756, 214, 4.4, 24, 4.9, -2.1, "star-b", "lanternSilver"),
        (798, 218, 3.8, 20, 7.1, -4.8, "star-c", "lanternGold"),
        # Center-to-right bridge
        (856, 206, 3.0, 15, 5.5, -1.4, "star-a", "lanternSilver"),
        (904, 192, 3.2, 16, 6.9, -5.3, "star-b", "lanternGold"),
        (946, 178, 3.0, 15, 4.5, -2.8, "star-c", "lanternSilver"),
        # Right grand flet
        (990, 146, 4.0, 21, 7.7, -0.6, "star-a", "lanternGold"),
        (1044, 134, 4.8, 26, 5.7, -3.2, "star-b", "lanternSilver"),
        (1102, 134, 4.6, 25, 6.5, -1.9, "star-c", "lanternGold"),
        (1148, 144, 4.0, 21, 4.1, -3.9, "star-a", "lanternSilver"),
        # Spiral stairs
        (286, 370, 2.8, 14, 5.3, -2.4, "star-b", "lanternGold"),
        (222, 418, 2.8, 14, 6.7, -4.6, "star-c", "lanternSilver"),
        (1088, 256, 3.0, 15, 4.7, -1.2, "star-a", "lanternSilver"),
        (1018, 326, 3.2, 16, 7.3, -5.7, "star-b", "lanternGold"),
        (1132, 442, 3.0, 15, 5.9, -0.8, "star-c", "lanternSilver"),
        (1084, 488, 2.8, 14, 6.1, -3.5, "star-a", "lanternGold"),
        # High canopy star-lights
        (362, 74, 2.4, 13, 5.1, -2.0, "star-b", "lanternSilver"),
        (638, 92, 2.6, 14, 6.9, -4.1, "star-c", "lanternSilver"),
        (874, 78, 2.4, 13, 4.5, -1.6, "star-a", "lanternGold"),
        (1178, 86, 2.6, 14, 7.5, -5.2, "star-b", "lanternSilver"),
    ]
    out = []
    for cx, cy, rc, rh, dur, delay, cls, hid in lanterns:
        core = "#f0f7ff" if hid == "lanternSilver" else "#fff5cc"
        out.append(
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#{hid})" filter="url(#blurGlow)"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{rc:.1f}" fill="{core}" filter="url(#blurTight)"/>'
            f"</g>"
        )
    return "\n      ".join(out)


def build_light_motes(is_dark: bool) -> str:
    """Gentle drifting elven forest light motes hovering in the glade."""
    col = "#c8e6ff" if is_dark else "#fff2b8"
    motes = [
        (460, 480, 1.5, 14.0, -2.0), (540, 520, 1.2, 17.5, -6.4),
        (690, 460, 1.4, 15.8, -10.2), (820, 510, 1.6, 13.2, -4.1),
        (875, 540, 1.3, 16.4, -8.8), (960, 475, 1.4, 18.2, -12.5),
        (620, 585, 1.2, 15.0, -3.3), (785, 430, 1.3, 19.0, -7.6),
    ]
    return "\n      ".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" class="mote-float" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for x, y, r, dur, delay in motes
    )


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    y_shift = -46 if surface == "home" else 0

    leaves_xml = build_mallorn_leaves(is_dark)
    lanterns_xml = build_star_lanterns() if is_dark else ""
    motes_xml = build_light_motes(is_dark)

    base_bg = "#0b111c" if is_dark else "#f8f5ec"
    img_filter = ' filter="url(#nightGrade)"' if is_dark else ' filter="url(#dayRichness)"'

    if surface == "home":
        extra_fade = '<rect x="0" y="545" width="1344" height="211" fill="url(#homeBottomFade)"/>'
    else:
        extra_fade = '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'

    if is_dark:
        mode_fx = f"""
    <!-- 2. Ethereal Silver-Blue Moonbeams through the Mallorn Canopy -->
    <g id="night-beams" style="mix-blend-mode:screen" filter="url(#blurSoft)">
      <polygon points="820,0 1040,0 740,560 540,560" fill="url(#moonBeamGrad)" class="beam-sway"/>
      <polygon points="560,0 740,0 480,540 320,540" fill="url(#moonBeamGrad)" class="beam-sway" style="animation-delay:-10s" opacity="0.7"/>
    </g>

    <!-- 3. The Mirror of Galadriel (ethereal shimmering water surface at 842, 580) -->
    <g id="galadriel-mirror" style="mix-blend-mode:screen">
      <ellipse cx="842" cy="580" rx="92" ry="12" fill="url(#mirrorGlow)" class="mirror-pulse" filter="url(#blurGlow)"/>
      <ellipse cx="842" cy="580" rx="58" ry="6" fill="#d8f0ff" opacity="0.62" class="mirror-pulse" filter="url(#blurTight)"/>
      <ellipse cx="842" cy="566" rx="76" ry="28" fill="url(#mirrorMist)" class="mirror-pulse" style="animation-delay:-3.5s" filter="url(#blurSoft)"/>
    </g>

    <!-- 4. Asynchronously Twinkling Elven Star-Lanterns in the Boughs & Flets -->
    <g id="star-lanterns" style="mix-blend-mode:screen">
      {lanterns_xml}
    </g>"""
    else:
        mode_fx = """
    <!-- 2. Dappled Golden Morning Sunbeams slanting through the Mallorn Canopy -->
    <g id="day-beams" style="mix-blend-mode:screen" filter="url(#blurSoft)">
      <polygon points="940,0 1160,0 820,560 620,560" fill="url(#sunBeamGrad)" class="beam-sway"/>
      <polygon points="620,0 820,0 540,540 360,540" fill="url(#sunBeamGrad)" class="beam-sway" style="animation-delay:-11s" opacity="0.72"/>
    </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
    <filter id="blurSoft" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="16"/>
    </filter>
    <filter id="blurGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="5.5"/>
    </filter>
    <filter id="blurTight" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.4"/>
    </filter>
    <filter id="dayRichness" color-interpolation-filters="sRGB">
      <feColorMatrix type="saturate" values="1.12" result="sat"/>
      <feComponentTransfer in="sat">
        <feFuncR type="linear" slope="1.04" intercept="-0.02"/>
        <feFuncG type="linear" slope="1.04" intercept="-0.02"/>
        <feFuncB type="linear" slope="1.03" intercept="-0.01"/>
      </feComponentTransfer>
    </filter>
    <!-- Cinematic Fellowship nocturnal Caras Galadhon color grade (midnight blue-indigo & silver moonlight) -->
    <filter id="nightGrade" color-interpolation-filters="sRGB">
      <feColorMatrix type="matrix"
        values="0.24 0.16 0.08 0 -0.02
                0.14 0.30 0.18 0 -0.01
                0.16 0.34 0.56 0  0.03
                0    0    0    1  0"/>
    </filter>

    <!-- Light Beams -->
    <linearGradient id="sunBeamGrad" x1="50%" y1="0%" x2="25%" y2="100%">
      <stop offset="0%" stop-color="#fff2c2" stop-opacity="0.28"/>
      <stop offset="55%" stop-color="#ffd97d" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#ffd97d" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="moonBeamGrad" x1="50%" y1="0%" x2="25%" y2="100%">
      <stop offset="0%" stop-color="#c8e4ff" stop-opacity="0.22"/>
      <stop offset="55%" stop-color="#84b4e8" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#5882b8" stop-opacity="0"/>
    </linearGradient>

    <!-- Elven Star-Lanterns & Galadriel's Mirror -->
    <radialGradient id="lanternSilver" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#eef7ff" stop-opacity="0.92"/>
      <stop offset="42%" stop-color="#9ad0ff" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#4e88cc" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lanternGold" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4c4" stop-opacity="0.90"/>
      <stop offset="42%" stop-color="#f0c464" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#b87e1c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mirrorGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#e0f4ff" stop-opacity="0.88"/>
      <stop offset="48%" stop-color="#7ec4f2" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#3c78b8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mirrorMist" cx="50%" cy="60%" r="50%">
      <stop offset="0%" stop-color="#b8e2ff" stop-opacity="0.32"/>
      <stop offset="65%" stop-color="#6ca8de" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#386498" stop-opacity="0"/>
    </radialGradient>

    <!-- Surface Fades -->
    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="48%" stop-color="{base_bg}" stop-opacity="0.72"/>
      <stop offset="84%" stop-color="{base_bg}" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>
    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.14 if is_dark else 0.04}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.26 if is_dark else 0.10}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.56 if is_dark else 0.22}"/>
    </radialGradient>
  </defs>

  <style>
    @keyframes beamSway {{
      0%, 100% {{ opacity: 0.52; transform: translateX(0px); }}
      50% {{ opacity: 0.92; transform: translateX(14px); }}
    }}
    @keyframes leafDriftA {{
      0% {{ transform: translate(0px, 0px) rotate(0deg); opacity: 0; }}
      12% {{ opacity: 0.92; }}
      50% {{ transform: translate(52px, 165px) rotate(140deg); opacity: 0.84; }}
      88% {{ opacity: 0.60; }}
      100% {{ transform: translate(16px, 320px) rotate(270deg); opacity: 0; }}
    }}
    @keyframes leafDriftB {{
      0% {{ transform: translate(0px, 0px) rotate(0deg); opacity: 0; }}
      14% {{ opacity: 0.88; }}
      48% {{ transform: translate(-42px, 150px) rotate(-120deg); opacity: 0.78; }}
      86% {{ opacity: 0.55; }}
      100% {{ transform: translate(22px, 300px) rotate(-250deg); opacity: 0; }}
    }}
    @keyframes moteFloat {{
      0%, 100% {{ transform: translate(0px, 0px) scale(0.7); opacity: 0.18; }}
      35% {{ transform: translate(14px, -22px) scale(1.15); opacity: 0.85; }}
      70% {{ transform: translate(-10px, -36px) scale(0.95); opacity: 0.55; }}
    }}
    @keyframes mirrorPulse {{
      0%, 100% {{ opacity: 0.55; transform: scale(0.96); }}
      50% {{ opacity: 0.96; transform: scale(1.04); }}
    }}
    @keyframes starA {{
      0%, 100% {{ opacity: 0.62; }}
      26% {{ opacity: 0.98; }}
      54% {{ opacity: 0.68; }}
      80% {{ opacity: 0.94; }}
    }}
    @keyframes starB {{
      0%, 100% {{ opacity: 0.88; }}
      20% {{ opacity: 0.58; }}
      48% {{ opacity: 1.00; }}
      74% {{ opacity: 0.72; }}
    }}
    @keyframes starC {{
      0%, 100% {{ opacity: 0.74; }}
      32% {{ opacity: 0.56; }}
      62% {{ opacity: 0.96; }}
      86% {{ opacity: 0.66; }}
    }}
    .beam-sway {{ animation: beamSway 22s ease-in-out infinite; }}
    .leaf-a {{ animation: leafDriftA 21s ease-in-out infinite; }}
    .leaf-b {{ animation: leafDriftB 24s ease-in-out infinite; }}
    .mote-float {{ transform-box: fill-box; transform-origin: center; animation: moteFloat 16s ease-in-out infinite; }}
    .mirror-pulse {{ transform-box: fill-box; transform-origin: center; animation: mirrorPulse 9s ease-in-out infinite; }}
    .star-a {{ animation: starA 5.1s ease-in-out infinite; }}
    .star-b {{ animation: starB 6.3s ease-in-out infinite; }}
    .star-c {{ animation: starC 5.7s ease-in-out infinite; }}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .star-a, .star-b, .star-c {{ opacity: 0.88; }}
      .mirror-pulse {{ opacity: 0.78; }}
      .mote-float {{ opacity: 0.55; }}
    }}
  </style>

  <!-- Base theme fill -->
  <rect width="1344" height="756" fill="{base_bg}"/>

  <g transform="translate(0, {y_shift})">
    <!-- 1. Photorealistic Caras Galadhon Matte Painting Base -->
    <image href="data:image/jpeg;base64,{b64_img}" x="0" y="0" width="1344" height="756" preserveAspectRatio="none"{img_filter}/>
    {mode_fx}

    <!-- 5. Drifting Elven Light Motes -->
    <g id="light-motes" style="mix-blend-mode:screen" filter="url(#blurTight)">
      {motes_xml}
    </g>

    <!-- 6. Falling Golden Mallorn Leaves -->
    <g id="mallorn-leaves">
      {leaves_xml}
    </g>
  </g>

  <!-- 7. Surface-specific edge glaze / Home bottom fade -->
  {extra_fade}
</svg>
"""


def main() -> int:
    if not SRC_DAY.is_file():
        print(f"ERROR: Missing source matte painting: {SRC_DAY}", file=sys.stderr)
        return 1

    for theme in (THEME_LIGHT, THEME_DARK):
        if not check_wcag(theme):
            print(f"ERROR: WCAG contrast check failed for {theme['id']}!", file=sys.stderr)
            return 1

    THEMES_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for theme in (THEME_LIGHT, THEME_DARK):
        theme_path = THEMES_DIR / f"{theme['id']}.json"
        theme_json = json.dumps(theme, indent=2) + "\n"
        theme_path.write_text(theme_json, encoding="utf-8")
        assert len(theme_json.encode("utf-8")) <= 64 * 1024
        print(f"Wrote {theme_path.relative_to(ROOT)} ({len(theme_json.encode('utf-8')):,} bytes)")

    b64_img = base64.b64encode(SRC_DAY.read_bytes()).decode("ascii")

    jobs = [
        ("light", "home", "lothlorien-light-home.svg"),
        ("light", "chat", "lothlorien-light-chat.svg"),
        ("dark", "home", "lothlorien-dark-home.svg"),
        ("dark", "chat", "lothlorien-dark-chat.svg"),
    ]
    for variant, surface, fname in jobs:
        svg = render_svg(b64_img, variant, surface)
        out_path = ASSETS_DIR / fname
        out_path.write_text(svg, encoding="utf-8")
        sz = out_path.stat().st_size
        assert sz <= SVG_BUDGET_BYTES, f"{fname} exceeds {SVG_BUDGET_BYTES} bytes: {sz}"
        assert "<!DOCTYPE" not in svg and "<script" not in svg.lower()
        assert "prefers-reduced-motion" in svg
        root = ET.fromstring(svg)
        assert root.tag == "{http://www.w3.org/2000/svg}svg"
        print(f"Wrote {out_path.relative_to(ROOT)} ({sz:,} bytes / {sz / 1024:.1f} KiB) - XML OK")

    print("All checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
