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
        "background": "#efeae0",
        "foreground": "#1e2119",
        "primary": "#7c580e",
        "primaryForeground": "#faf7f0",
        "codeForeground": "#664508",
        "sidebar": "#e6e0d3",
        "card": "#eae4d8",
        "homeGlow": "#c7a23c26",
        "border": "#383b2c24",
        "cardBorder": "#383b2c2e",
        "link": "#175478",
        "success": "#28603f",
        "warning": "#825105",
        "error": "#a12f27",
        "sidebarStrong": "#dcd5c5",
        "cardStrong": "#e1dacb",
        "borderStrong": "#2b2f214a",
        "cardBorderStrong": "#2b2f2159",
    },
    "syntax": {
        "comment": "#5a5f50",
        "punctuation": "#5c6152",
        "property": "#1b5e85",
        "deleted": "#a12f27",
        "inserted": "#2f6b47",
        "tag": "#7c580e",
        "constant": "#7d4a08",
        "number": "#7e4e06",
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
            "opacity": 0.34,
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
            "opacity": 0.58,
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
        ("foreground / cardStrong", seeds["foreground"], seeds["cardStrong"], 4.5),
        ("primaryForeground / primary", seeds["primaryForeground"], seeds["primary"], 4.5),
        ("codeForeground / background", seeds["codeForeground"], seeds["background"], 4.5),
        ("codeForeground / card", seeds["codeForeground"], seeds["card"], 4.5),
        ("codeForeground / cardStrong", seeds["codeForeground"], seeds["cardStrong"], 4.5),
        ("link / background", seeds["link"], seeds["background"], 4.5),
        ("link / card", seeds["link"], seeds["card"], 4.5),
        ("link / cardStrong", seeds["link"], seeds["cardStrong"], 4.5),
        ("success / background", seeds["success"], seeds["background"], 4.5),
        ("success / card", seeds["success"], seeds["card"], 4.5),
        ("success / cardStrong", seeds["success"], seeds["cardStrong"], 4.5),
        ("warning / background", seeds["warning"], seeds["background"], 4.5),
        ("warning / card", seeds["warning"], seeds["card"], 4.5),
        ("warning / cardStrong", seeds["warning"], seeds["cardStrong"], 4.5),
        ("error / background", seeds["error"], seeds["background"], 4.5),
        ("error / card", seeds["error"], seeds["card"], 4.5),
        ("error / cardStrong", seeds["error"], seeds["cardStrong"], 4.5),
    ]
    for tok, color in syntax.items():
        for surface_key in ("background", "card", "cardStrong"):
            checks.append((f"syntax.{tok} / {surface_key}", color, seeds[surface_key], 4.5))

    print(f"WCAG 2.1 Contrast Check ({theme['id']}):")
    ok = True
    min_ratio = 99.0
    min_pair = ""
    for name, fg, bg, req in checks:
        ratio = contrast_ratio(fg, bg)
        if ratio < min_ratio:
            min_ratio = ratio
            min_pair = f"{name} ({fg} on {bg})"
        if ratio < req:
            ok = False
            print(f"  LOW   {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
    if ok:
        print(f"  PASS  All {len(checks)} pairs >= 4.5:1 (min {min_ratio:.2f}:1 on {min_pair})")
    return ok


def build_mallorn_leaves(is_dark: bool, is_home: bool) -> str:
    """Slow-falling golden mallorn leaves with varied sizes, 3 drift curves, and 3D scaleY tumble."""
    colors = ["#b8d4f0", "#d9c88c", "#a4c4e8"] if is_dark else ["#f0c44d", "#e3a634", "#f5d76e"]
    op = ("0.52" if is_dark else "0.88") if is_home else ("0.58" if is_dark else "0.86")
    # (x, y, rx, dur, delay, cls)
    if is_home:
        leaves = [
            (180, 75, 3.8, 19.3, -2.7, "leaf-a"),
            (365, 110, 2.7, 23.9, -11.4, "leaf-b"),
            (540, 80, 4.1, 21.1, -15.8, "leaf-c"),
            (725, 125, 2.5, 26.3, -6.2, "leaf-b"),
            (915, 90, 3.4, 20.7, -13.1, "leaf-a"),
            (1095, 115, 4.2, 24.7, -4.5, "leaf-c"),
            (290, 280, 2.9, 22.9, -17.3, "leaf-c"),
            (660, 250, 3.6, 18.7, -8.7, "leaf-a"),
            (980, 290, 2.4, 25.1, -1.9, "leaf-b"),
        ]
    else:
        # Calm chat profile: 4 outer-edge leaves framing the conversation
        leaves = [
            (145, 85, 3.4, 21.1, -4.3, "leaf-a"),
            (230, 240, 2.6, 25.7, -14.8, "leaf-c"),
            (1105, 95, 3.8, 23.3, -9.1, "leaf-b"),
            (1185, 230, 2.8, 27.1, -18.4, "leaf-c"),
        ]
    out = []
    for idx, (x, y, rx, dur, delay, cls) in enumerate(leaves):
        c = colors[idx % len(colors)]
        ry = round(rx * 0.44, 2)
        out.append(
            f'<g transform="translate({x},{y})" opacity="{op}">'
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<ellipse cx="0" cy="0" rx="{rx:.1f}" ry="{ry:.2f}" fill="{c}" transform="rotate(-22)"/>'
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
    halos = []
    cores = []
    for cx, cy, rc, rh, dur, delay, cls, hid in lanterns:
        core = "#f0f7ff" if hid == "lanternSilver" else "#fff5cc"
        halos.append(
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#{hid})" class="{cls}" '
            f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        )
        cores.append(
            f'<circle cx="{cx}" cy="{cy}" r="{rc:.1f}" fill="{core}" class="{cls}" '
            f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        )
    halos_xml = "\n        ".join(halos)
    cores_xml = "\n        ".join(cores)
    return (
        f'<g id="lantern-halos">\n        {halos_xml}\n      </g>\n'
        f'      <g id="lantern-cores" filter="url(#blurTight)">\n        {cores_xml}\n      </g>'
    )


def build_light_motes(is_dark: bool, is_home: bool) -> str:
    """Gentle drifting elven forest light motes fading cleanly to 0 at 0%/100% across 3 upward drift curves."""
    col = "#c8e6ff" if is_dark else "#fff2b8"
    if is_home:
        motes = [
            (460, 480, 1.5, 13.7, -2.3, "mote-a"),
            (540, 520, 1.2, 17.9, -6.4, "mote-b"),
            (690, 460, 1.4, 15.1, -10.2, "mote-c"),
            (820, 510, 1.6, 14.9, -4.1, "mote-a"),
            (875, 540, 1.3, 16.3, -8.8, "mote-b"),
            (960, 475, 1.4, 18.7, -12.5, "mote-c"),
            (620, 585, 1.2, 19.3, -3.3, "mote-a"),
            (785, 430, 1.3, 21.1, -7.6, "mote-b"),
        ]
    else:
        motes = [
            (260, 490, 1.3, 16.3, -3.7, "mote-a"),
            (420, 560, 1.2, 19.7, -11.2, "mote-b"),
            (945, 535, 1.3, 17.9, -6.8, "mote-c"),
            (1080, 470, 1.2, 21.1, -14.1, "mote-a"),
        ]
    return "\n      ".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" class="{cls}" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for x, y, r, dur, delay, cls in motes
    )


def build_elven_fireflies(is_dark: bool, is_home: bool) -> str:
    """Glowing elven fireflies dancing through the Mallorn grove with meandering drift and async blink pulses."""
    # (x, y, r_core, r_halo, drift_cls, drift_dur, drift_delay, blink_cls, blink_dur, blink_delay, is_gold)
    fireflies = [
        (165, 365, 1.8, 12, "ff-drift-a", 17.3, -2.1, "ff-blink-a", 4.3, -0.7, True),
        (248, 468, 2.0, 14, "ff-drift-b", 21.7, -8.4, "ff-blink-b", 5.9, -2.9, False),
        (338, 322, 1.7, 11, "ff-drift-c", 25.1, -14.2, "ff-blink-c", 7.1, -4.5, True),
        (424, 492, 2.1, 15, "ff-drift-a", 19.1, -5.6, "ff-blink-b", 5.3, -1.4, False),
        (512, 396, 1.9, 13, "ff-drift-b", 23.3, -11.8, "ff-blink-a", 4.7, -3.2, True),
        (606, 518, 2.0, 14, "ff-drift-c", 18.7, -3.9, "ff-blink-c", 6.7, -0.5, False),
        (694, 442, 1.8, 12, "ff-drift-a", 22.9, -15.4, "ff-blink-b", 5.1, -2.3, True),
        (768, 536, 2.2, 16, "ff-drift-b", 16.9, -7.2, "ff-blink-a", 4.1, -1.9, False),
        (888, 502, 2.1, 15, "ff-drift-c", 20.3, -12.6, "ff-blink-c", 6.1, -4.1, True),
        (952, 418, 1.9, 13, "ff-drift-a", 24.1, -4.8, "ff-blink-b", 5.7, -0.9, False),
        (1038, 488, 2.0, 14, "ff-drift-b", 19.7, -9.5, "ff-blink-a", 4.9, -3.6, True),
        (1118, 372, 1.8, 12, "ff-drift-c", 22.1, -16.1, "ff-blink-c", 6.3, -2.1, False),
        (1188, 456, 2.0, 14, "ff-drift-a", 18.1, -6.3, "ff-blink-b", 5.5, -1.2, True),
        (292, 548, 1.9, 13, "ff-drift-b", 23.9, -13.7, "ff-blink-a", 4.5, -2.8, True),
    ]
    out = []
    for x, y, rc, rh, d_cls, d_dur, d_del, b_cls, b_dur, b_del, is_gold in fireflies:
        use_gold = True if not is_dark else is_gold
        halo_id = "fireflyGold" if use_gold else "fireflySilver"
        core_col = "#fffbe0" if use_gold else "#eefaff"
        out.append(
            f'<g transform="translate({x},{y})">'
            f'<g class="{d_cls}" style="animation-duration:{d_dur:.1f}s;animation-delay:{d_del:.1f}s">'
            f'<circle cx="0" cy="0" r="{rh}" fill="url(#{halo_id})" class="{b_cls}" '
            f'style="animation-duration:{b_dur:.1f}s;animation-delay:{b_del:.1f}s"/>'
            f'<circle cx="0" cy="0" r="{rc:.1f}" fill="{core_col}" class="{b_cls}" '
            f'style="animation-duration:{b_dur:.1f}s;animation-delay:{b_del:.1f}s"/>'
            f'</g></g>'
        )
    ff_op = ("0.95" if is_home else "0.86") if is_dark else ("0.68" if is_home else "0.62")
    calm_attr = "" if is_home else ' class="calm-hide"'
    inner = "\n      ".join(out)
    return (
        f'<g id="elven-fireflies"{calm_attr} opacity="{ff_op}" style="mix-blend-mode:screen">\n'
        f'      {inner}\n'
        f'    </g>'
    )


def build_mirror_forest_glow(is_dark: bool, is_home: bool) -> str:
    """Luminous upward silver-blue / starlight illumination from the Mirror of Galadriel into the surrounding mallorn forest."""
    glow_op = ("0.85" if is_home else "0.62") if is_dark else ("0.42" if is_home else "0.52")
    return (
        f'<g id="mirror-forest-glow" opacity="{glow_op}" style="mix-blend-mode:screen">\n'
        f'      <!-- Soft upward radial wash illuminating overhanging mallorn boughs & clearing air -->\n'
        f'      <ellipse cx="842" cy="434" rx="285" ry="215" fill="url(#mirrorUpwardWash)" class="mirror-forest-pulse" '
        f'style="animation-duration:13.7s;animation-delay:-8.3s"/>\n'
        f'      <!-- Reflected silver-blue bounce onto nearby mallorn trunks, roots & stone pedestal -->\n'
        f'      <ellipse cx="722" cy="524" rx="148" ry="116" fill="url(#mirrorTrunkWash)" class="mirror-forest-pulse" '
        f'style="animation-duration:11.1s;animation-delay:-4.7s"/>\n'
        f'      <ellipse cx="994" cy="516" rx="156" ry="124" fill="url(#mirrorTrunkWash)" class="mirror-forest-pulse" '
        f'style="animation-duration:11.1s;animation-delay:-6.1s"/>\n'
        f'      <ellipse cx="842" cy="604" rx="126" ry="52" fill="url(#mirrorTrunkWash)" class="mirror-forest-pulse" '
        f'style="animation-duration:7.3s;animation-delay:-1.9s"/>\n'
        f'      <!-- Soft low basin mist halo hugging the pedestal rim -->\n'
        f'      <ellipse cx="842" cy="584" rx="138" ry="24" fill="url(#mirrorRimMist)" class="mirror-forest-pulse" '
        f'style="animation-duration:7.3s;animation-delay:-1.9s"/>\n'
        f'      <g opacity="0.72">\n'
        f'        <ellipse cx="842" cy="572" rx="182" ry="38" fill="url(#mirrorRimMist)" class="mirror-forest-pulse" '
        f'style="animation-duration:13.7s;animation-delay:-8.3s"/>\n'
        f'      </g>\n'
        f'    </g>'
    )


def build_canopy_shimmer(is_home: bool) -> str:
    """Subtle feather-soft starlight/sunlight shimmer pulses along the upper mallorn canopy edge."""
    calm_cls = "" if is_home else ' class="calm-hide"'
    op = "0.82" if is_home else "0.68"
    return (
        f'<g id="canopy-starlight-shimmer"{calm_cls} opacity="{op}" style="mix-blend-mode:screen">\n'
        '      <ellipse cx="410" cy="68" rx="135" ry="46" fill="url(#canopyShimmerGrad)" class="canopy-shimmer-a" '
        'style="animation-duration:29.3s;animation-delay:-7.4s"/>\n'
        '      <ellipse cx="765" cy="58" rx="155" ry="48" fill="url(#canopyShimmerGrad)" class="canopy-shimmer-b" '
        'style="animation-duration:41.7s;animation-delay:-19.8s"/>\n'
        '      <ellipse cx="1095" cy="62" rx="140" ry="44" fill="url(#canopyShimmerGrad)" class="canopy-shimmer-a" '
        'style="animation-duration:29.3s;animation-delay:-21.1s"/>\n'
        '    </g>'
    )


def build_mirror_wisps(is_dark: bool, is_home: bool) -> str:
    """Occasional solitary pale-silver/gold starlight wisps rising gently out of the Mirror of Galadriel."""
    wisp_op = ("0.86" if is_dark else "0.62") if is_home else ("0.72" if is_dark else "0.58")
    calm_cls = "" if is_home else ' class="calm-hide"'
    c_silver = "#e6f5ff" if is_dark else "#f2f8ff"
    c_gold = "#fff2c2" if is_dark else "#fff6d4"
    return (
        f'<g id="mirror-starlight-wisps"{calm_cls} opacity="{wisp_op}" style="mix-blend-mode:screen">\n'
        f'      <g class="mirror-wisp-a">\n'
        f'        <circle cx="834" cy="576" r="7.5" fill="url(#mirrorWispSilver)"/>\n'
        f'        <circle cx="834" cy="576" r="1.7" fill="{c_silver}" filter="url(#blurTight)"/>\n'
        f"      </g>\n"
        f'      <g class="mirror-wisp-b">\n'
        f'        <circle cx="852" cy="578" r="6.8" fill="url(#mirrorWispGold)"/>\n'
        f'        <circle cx="852" cy="578" r="1.5" fill="{c_gold}" filter="url(#blurTight)"/>\n'
        f"      </g>\n"
        f"    </g>"
    )


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    is_home = surface == "home"
    y_shift = -46 if is_home else 0

    leaves_xml = build_mallorn_leaves(is_dark, is_home)
    motes_xml = build_light_motes(is_dark, is_home)
    motes_op = "1" if is_home else "0.88"
    beam_op = "1" if is_home else "0.62"

    base_bg = "#0b111c" if is_dark else "#efeae0"
    img_filter = ' filter="url(#nightGrade)"' if is_dark else ' filter="url(#dayRichness)"'

    if is_home:
        extra_fade = '<rect x="0" y="545" width="1344" height="211" fill="url(#homeBottomFade)"/>'
        surface_grad = f"""    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="48%" stop-color="{base_bg}" stop-opacity="0.72"/>
      <stop offset="84%" stop-color="{base_bg}" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>"""
    else:
        extra_fade = '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'
        surface_grad = f"""    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.22 if is_dark else 0.05}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.34 if is_dark else 0.12}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.60 if is_dark else 0.24}"/>
    </radialGradient>"""

    if is_dark:
        lanterns_xml = build_star_lanterns()
        lantern_op = "1" if is_home else "0.62"
        mirror_op = "1" if is_home else "0.64"
        ripple_cls = "mirror-ripple" if is_home else "mirror-ripple calm-hide"
        ripple_xml = (
            f'      <ellipse cx="842" cy="580" rx="52" ry="7.2" fill="none" stroke="#d8f2ff" stroke-width="0.95" class="{ripple_cls}" style="animation-duration:8.9s;animation-delay:-2.1s"/>\n'
            f'      <ellipse cx="842" cy="580" rx="52" ry="7.2" fill="none" stroke="#b0dcfa" stroke-width="0.8" class="{ripple_cls}" style="animation-duration:11.3s;animation-delay:-6.7s"/>'
        )
        ripple_css = ""
        ripple_reduced = ""

        defs_mode = """    <filter id="blurBeam" x="-15%" y="-10%" width="130%" height="120%">
      <feGaussianBlur stdDeviation="6"/>
    </filter>
    <filter id="blurTight" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.4"/>
    </filter>
    <!-- Cinematic Fellowship nocturnal Caras Galadhon color grade (midnight blue-indigo & silver moonlight) -->
    <filter id="nightGrade" color-interpolation-filters="sRGB">
      <feColorMatrix type="matrix"
        values="0.24 0.16 0.08 0 -0.02
                0.14 0.30 0.18 0 -0.01
                0.16 0.34 0.56 0  0.03
                0    0    0    1  0"/>
    </filter>

    <!-- Moonbeams, Elven Star-Lanterns & Galadriel's Mirror -->
    <linearGradient id="moonBeamGrad" x1="50%" y1="0%" x2="25%" y2="100%">
      <stop offset="0%" stop-color="#c8e4ff" stop-opacity="0.20"/>
      <stop offset="52%" stop-color="#84b4e8" stop-opacity="0.07"/>
      <stop offset="100%" stop-color="#5882b8" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="lanternSilver" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#eef7ff" stop-opacity="0.88"/>
      <stop offset="40%" stop-color="#9ad0ff" stop-opacity="0.40"/>
      <stop offset="100%" stop-color="#4e88cc" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lanternGold" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4c4" stop-opacity="0.86"/>
      <stop offset="40%" stop-color="#f0c464" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#b87e1c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mirrorGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#e0f4ff" stop-opacity="0.86"/>
      <stop offset="46%" stop-color="#7ec4f2" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#3c78b8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mirrorMist" cx="50%" cy="60%" r="50%">
      <stop offset="0%" stop-color="#b8e2ff" stop-opacity="0.30"/>
      <stop offset="62%" stop-color="#6ca8de" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#386498" stop-opacity="0"/>
    </radialGradient>"""

        dark_css = f"""    @keyframes mirrorPulse {{
      0%, 100% {{ opacity: 0.54; transform: scale(0.96); }}
      50% {{ opacity: 0.94; transform: scale(1.04); }}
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
{ripple_css}
    .mirror-pulse {{ transform-box: fill-box; transform-origin: center; animation: mirrorPulse 11.1s ease-in-out infinite; }}
    .star-a {{ animation: starA 5.1s ease-in-out infinite; }}
    .star-b {{ animation: starB 6.3s ease-in-out infinite; }}
    .star-c {{ animation: starC 5.7s ease-in-out infinite; }}"""

        dark_reduced = f""".star-a, .star-b, .star-c {{ opacity: 0.88; }}
      .mirror-pulse {{ opacity: 0.76; }}
      {ripple_reduced}"""

        mode_fx = f"""
    <!-- 2. Ethereal Silver-Blue Moonbeams through the Mallorn Canopy -->
    <g id="night-beams" opacity="{beam_op}" style="mix-blend-mode:screen" filter="url(#blurBeam)">
      <polygon points="820,0 1040,0 740,560 540,560" fill="url(#moonBeamGrad)" class="beam-a"/>
      <g opacity="0.72">
        <polygon points="560,0 740,0 480,540 320,540" fill="url(#moonBeamGrad)" class="beam-b"/>
      </g>
    </g>

    <!-- 3. The Mirror of Galadriel (ethereal shimmering water surface at 842, 580) -->
    <g id="galadriel-mirror" opacity="{mirror_op}" style="mix-blend-mode:screen">
      <ellipse cx="842" cy="580" rx="92" ry="12" fill="url(#mirrorGlow)" class="mirror-pulse" style="animation-duration:7.3s;animation-delay:-1.9s"/>
      <g opacity="0.62">
        <ellipse cx="842" cy="580" rx="58" ry="6" fill="#d8f0ff" class="mirror-pulse" style="animation-duration:11.1s;animation-delay:-4.7s" filter="url(#blurTight)"/>
      </g>
      <ellipse cx="842" cy="566" rx="76" ry="28" fill="url(#mirrorMist)" class="mirror-pulse" style="animation-duration:13.7s;animation-delay:-8.3s"/>
{ripple_xml}
    </g>

    <!-- 4. Asynchronously Twinkling Elven Star-Lanterns in the Boughs & Flets -->
    <g id="star-lanterns" opacity="{lantern_op}" style="mix-blend-mode:screen">
      {lanterns_xml}
    </g>"""
    else:
        defs_mode = """    <filter id="blurBeam" x="-15%" y="-10%" width="130%" height="120%">
      <feGaussianBlur stdDeviation="6"/>
    </filter>
    <filter id="blurTight" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.4"/>
    </filter>
    <filter id="dayRichness" color-interpolation-filters="sRGB">
      <feColorMatrix type="saturate" values="1.12" result="sat"/>
      <feComponentTransfer in="sat">
        <feFuncR type="linear" slope="0.92" intercept="-0.01"/>
        <feFuncG type="linear" slope="0.92" intercept="-0.01"/>
        <feFuncB type="linear" slope="0.91" intercept="-0.01"/>
      </feComponentTransfer>
    </filter>

    <!-- Golden Morning Sunbeam Gradient -->
    <linearGradient id="sunBeamGrad" x1="50%" y1="0%" x2="25%" y2="100%">
      <stop offset="0%" stop-color="#fff2c2" stop-opacity="0.26"/>
      <stop offset="52%" stop-color="#ffd97d" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#ffd97d" stop-opacity="0"/>
    </linearGradient>"""

        dark_css = ""
        dark_reduced = ""

        light_ripple_cls = "mirror-ripple" if is_home else "mirror-ripple calm-hide"
        light_ripple_op = "0.68" if is_home else "0.62"
        mode_fx = f"""
    <!-- 2. Dappled Golden Morning Sunbeams slanting through the Mallorn Canopy -->
    <g id="day-beams" opacity="{beam_op}" style="mix-blend-mode:screen" filter="url(#blurBeam)">
      <polygon points="940,0 1160,0 820,560 620,560" fill="url(#sunBeamGrad)" class="beam-a"/>
      <g opacity="0.72">
        <polygon points="620,0 820,0 540,540 360,540" fill="url(#sunBeamGrad)" class="beam-b"/>
      </g>
    </g>

    <!-- 3. Subtle Sunlit Ripples on the Mirror of Galadriel (842, 580) -->
    <g id="galadriel-mirror-ripples" opacity="{light_ripple_op}" style="mix-blend-mode:screen">
      <ellipse cx="842" cy="580" rx="52" ry="7.2" fill="none" stroke="#fff7d6" stroke-width="0.95" class="{light_ripple_cls}" style="animation-duration:8.9s;animation-delay:-2.1s"/>
      <ellipse cx="842" cy="580" rx="52" ry="7.2" fill="none" stroke="#d8f0ff" stroke-width="0.8" class="{light_ripple_cls}" style="animation-duration:11.3s;animation-delay:-6.7s"/>
    </g>"""

    mirror_forest_xml = build_mirror_forest_glow(is_dark, is_home)
    mirror_forest_defs = f"""    <!-- Mirror of Galadriel Upward Forest Illumination & Low Basin Mist Halo -->
    <radialGradient id="mirrorUpwardWash" cx="50%" cy="78%" r="60%">
      <stop offset="0%" stop-color="#e0f4ff" stop-opacity="{"0.46" if is_dark else "0.38"}"/>
      <stop offset="36%" stop-color="#86c6f5" stop-opacity="{"0.24" if is_dark else "0.18"}"/>
      <stop offset="70%" stop-color="#4d8fd1" stop-opacity="{"0.09" if is_dark else "0.06"}"/>
      <stop offset="100%" stop-color="#2a5894" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mirrorTrunkWash" cx="50%" cy="56%" r="50%">
      <stop offset="0%" stop-color="#c4e8ff" stop-opacity="{"0.36" if is_dark else "0.28"}"/>
      <stop offset="48%" stop-color="#6cb2e8" stop-opacity="{"0.15" if is_dark else "0.11"}"/>
      <stop offset="100%" stop-color="#3268a8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mirrorRimMist" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#e8f7ff" stop-opacity="{"0.54" if is_dark else "0.42"}"/>
      <stop offset="44%" stop-color="#9ed4fa" stop-opacity="{"0.26" if is_dark else "0.18"}"/>
      <stop offset="78%" stop-color="#5292cf" stop-opacity="{"0.09" if is_dark else "0.05"}"/>
      <stop offset="100%" stop-color="#2b5c96" stop-opacity="0"/>
    </radialGradient>"""

    wisp_defs = f"""    <radialGradient id="mirrorWispSilver" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f0f8ff" stop-opacity="0.88"/>
      <stop offset="45%" stop-color="#a8d8ff" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#5c98d8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mirrorWispGold" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff6d4" stop-opacity="0.86"/>
      <stop offset="45%" stop-color="#f2cf78" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#b88828" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="canopyShimmerGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{"#dceeff" if is_dark else "#fff6cc"}" stop-opacity="{"0.26" if is_dark else "0.28"}"/>
      <stop offset="48%" stop-color="{"#9ec8f2" if is_dark else "#f5d67a"}" stop-opacity="{"0.10" if is_dark else "0.11"}"/>
      <stop offset="100%" stop-color="{"#4d7eb8" if is_dark else "#d9a93b"}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="fireflyGold" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff8d6" stop-opacity="0.96"/>
      <stop offset="32%" stop-color="#f7d66d" stop-opacity="0.54"/>
      <stop offset="68%" stop-color="#d49b2a" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#a86d10" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="fireflySilver" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f2fbff" stop-opacity="0.96"/>
      <stop offset="32%" stop-color="#9ad8ff" stop-opacity="0.54"/>
      <stop offset="68%" stop-color="#4e94d4" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#285c94" stop-opacity="0"/>
    </radialGradient>"""
    wisp_css = """    @keyframes mirrorRipple {
      0% { transform: scale(0.45); opacity: 0; }
      22% { opacity: 0.42; }
      78% { opacity: 0.14; }
      100% { transform: scale(1.18); opacity: 0; }
    }
    @keyframes mirrorWispA {
      0%, 28% { transform: translate(0px, 4px) scale(0.55); opacity: 0; }
      40% { opacity: 0.78; }
      62% { transform: translate(-12px, -28px) scale(1.08); opacity: 0.72; }
      82% { transform: translate(8px, -50px) scale(0.86); opacity: 0.28; }
      94%, 100% { transform: translate(2px, -64px) scale(0.5); opacity: 0; }
    }
    @keyframes mirrorWispB {
      0%, 34% { transform: translate(0px, 4px) scale(0.55); opacity: 0; }
      46% { opacity: 0.72; }
      68% { transform: translate(14px, -26px) scale(1.04); opacity: 0.66; }
      86% { transform: translate(-8px, -48px) scale(0.82); opacity: 0.24; }
      96%, 100% { transform: translate(-2px, -62px) scale(0.48); opacity: 0; }
    }
    @keyframes canopyShimmerA {
      0%, 100% { opacity: 0.16; transform: scale(0.95); }
      46% { opacity: 0.84; transform: scale(1.05); }
      78% { opacity: 0.28; transform: scale(0.98); }
    }
    @keyframes canopyShimmerB {
      0%, 100% { opacity: 0.22; transform: scale(0.96); }
      38% { opacity: 0.78; transform: scale(1.04); }
      72% { opacity: 0.14; transform: scale(0.95); }
    }
    @keyframes ffDriftA {
      0%, 100% { transform: translate(0px, 0px); }
      25% { transform: translate(22px, -16px); }
      52% { transform: translate(8px, -30px); }
      78% { transform: translate(-18px, -12px); }
    }
    @keyframes ffDriftB {
      0%, 100% { transform: translate(0px, 0px); }
      28% { transform: translate(-24px, -14px); }
      56% { transform: translate(-6px, -28px); }
      82% { transform: translate(20px, -10px); }
    }
    @keyframes ffDriftC {
      0%, 100% { transform: translate(0px, 0px); }
      24% { transform: translate(16px, 12px); }
      50% { transform: translate(28px, -14px); }
      76% { transform: translate(-12px, -22px); }
    }
    @keyframes ffBlinkA {
      0%, 100% { opacity: 0.12; transform: scale(0.68); }
      28% { opacity: 0.98; transform: scale(1.16); }
      52% { opacity: 0.22; transform: scale(0.76); }
      76% { opacity: 0.86; transform: scale(1.06); }
    }
    @keyframes ffBlinkB {
      0%, 100% { opacity: 0.16; transform: scale(0.72); }
      36% { opacity: 0.96; transform: scale(1.14); }
      68% { opacity: 0.10; transform: scale(0.65); }
    }
    @keyframes ffBlinkC {
      0%, 100% { opacity: 0.10; transform: scale(0.66); }
      22% { opacity: 0.88; transform: scale(1.08); }
      44% { opacity: 0.14; transform: scale(0.70); }
      72% { opacity: 1.00; transform: scale(1.18); }
    }
    .mirror-ripple { transform-box: fill-box; transform-origin: center; animation: mirrorRipple 8.9s ease-out infinite; }
    .mirror-wisp-a { transform-box: fill-box; transform-origin: center; animation: mirrorWispA 19.7s ease-in-out infinite -5.1s; }
    .mirror-wisp-b { transform-box: fill-box; transform-origin: center; animation: mirrorWispB 29.3s ease-in-out infinite -16.7s; }
    .canopy-shimmer-a { transform-box: fill-box; transform-origin: center; animation: canopyShimmerA 29.3s ease-in-out infinite; }
    .canopy-shimmer-b { transform-box: fill-box; transform-origin: center; animation: canopyShimmerB 41.7s ease-in-out infinite; }
    .ff-drift-a { animation: ffDriftA 17.3s ease-in-out infinite; }
    .ff-drift-b { animation: ffDriftB 21.7s ease-in-out infinite; }
    .ff-drift-c { animation: ffDriftC 25.1s ease-in-out infinite; }
    .ff-blink-a { transform-box: fill-box; transform-origin: center; animation: ffBlinkA 4.3s ease-in-out infinite; }
    .ff-blink-b { transform-box: fill-box; transform-origin: center; animation: ffBlinkB 5.9s ease-in-out infinite; }
    .ff-blink-c { transform-box: fill-box; transform-origin: center; animation: ffBlinkC 7.1s ease-in-out infinite; }"""
    wisp_reduced = (
        ".mirror-ripple { opacity: 0.22; transform: scale(0.85); }\n"
        "      .mirror-wisp-a, .mirror-wisp-b { opacity: 0; display: none; }\n"
        "      .canopy-shimmer-a, .canopy-shimmer-b { opacity: 0.30; transform: none; }\n"
        "      .ff-drift-a, .ff-drift-b, .ff-drift-c { transform: none; }\n"
        "      .ff-blink-a, .ff-blink-b, .ff-blink-c { opacity: 0.58; transform: none; }"
    )
    fireflies_xml = build_elven_fireflies(is_dark, is_home)
    wisp_fx = (
        f"\n    <!-- 4b. Occasional Solitary Mirror Starlight Wisps & Upper Canopy Shimmer -->\n"
        f"    {build_mirror_wisps(is_dark, is_home)}\n"
        f"    {build_canopy_shimmer(is_home)}"
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
{defs_mode}
{mirror_forest_defs}
{wisp_defs}

    <!-- Surface Fade -->
{surface_grad}
  </defs>

  <style>
    @keyframes beamSwayA {{
      0%, 100% {{ opacity: 0.50; transform: translateX(0px) scaleX(0.97) skewX(0deg); }}
      50% {{ opacity: 0.90; transform: translateX(13px) scaleX(1.04) skewX(1.2deg); }}
    }}
    @keyframes beamSwayB {{
      0%, 100% {{ opacity: 0.46; transform: translateX(8px) scaleX(1.02) skewX(-0.8deg); }}
      50% {{ opacity: 0.84; transform: translateX(-10px) scaleX(0.96) skewX(1.0deg); }}
    }}
    @keyframes leafDriftA {{
      0% {{ transform: translate(0px, 0px) rotate(0deg) scaleY(1); opacity: 0; }}
      12% {{ opacity: 0.92; }}
      34% {{ transform: translate(34px, 108px) rotate(95deg) scaleY(0.28); opacity: 0.86; }}
      64% {{ transform: translate(54px, 212px) rotate(195deg) scaleY(-0.85); opacity: 0.74; }}
      88% {{ opacity: 0.56; }}
      100% {{ transform: translate(18px, 320px) rotate(285deg) scaleY(0.45); opacity: 0; }}
    }}
    @keyframes leafDriftB {{
      0% {{ transform: translate(0px, 0px) rotate(0deg) scaleY(1); opacity: 0; }}
      14% {{ opacity: 0.88; }}
      38% {{ transform: translate(-38px, 114px) rotate(-105deg) scaleY(0.24); opacity: 0.80; }}
      68% {{ transform: translate(-18px, 210px) rotate(-190deg) scaleY(-0.80); opacity: 0.68; }}
      86% {{ opacity: 0.52; }}
      100% {{ transform: translate(24px, 305px) rotate(-265deg) scaleY(0.5); opacity: 0; }}
    }}
    @keyframes leafDriftC {{
      0% {{ transform: translate(0px, 0px) rotate(12deg) scaleY(0.9); opacity: 0; }}
      13% {{ opacity: 0.86; }}
      40% {{ transform: translate(24px, 122px) rotate(-72deg) scaleY(-0.72); opacity: 0.80; }}
      72% {{ transform: translate(-26px, 232px) rotate(48deg) scaleY(0.30); opacity: 0.64; }}
      88% {{ opacity: 0.48; }}
      100% {{ transform: translate(-8px, 315px) rotate(145deg) scaleY(0.85); opacity: 0; }}
    }}
    @keyframes moteFloatA {{
      0% {{ transform: translate(0px, 8px) scale(0.65); opacity: 0; }}
      18% {{ opacity: 0.78; }}
      52% {{ transform: translate(14px, -22px) scale(1.12); opacity: 0.82; }}
      84% {{ opacity: 0.46; }}
      100% {{ transform: translate(-6px, -44px) scale(0.75); opacity: 0; }}
    }}
    @keyframes moteFloatB {{
      0% {{ transform: translate(0px, 10px) scale(0.68); opacity: 0; }}
      20% {{ opacity: 0.74; }}
      55% {{ transform: translate(-16px, -18px) scale(1.08); opacity: 0.80; }}
      85% {{ opacity: 0.42; }}
      100% {{ transform: translate(8px, -40px) scale(0.72); opacity: 0; }}
    }}
    @keyframes moteFloatC {{
      0% {{ transform: translate(0px, 6px) scale(0.70); opacity: 0; }}
      16% {{ opacity: 0.76; }}
      48% {{ transform: translate(10px, -26px) scale(1.14); opacity: 0.78; }}
      82% {{ opacity: 0.44; }}
      100% {{ transform: translate(-12px, -48px) scale(0.70); opacity: 0; }}
    }}
    @keyframes mirrorForestPulse {{
      0%, 100% {{ opacity: 0.56; transform: scale(0.96); }}
      50% {{ opacity: 0.96; transform: scale(1.04); }}
    }}
{dark_css}
{wisp_css}
    .mirror-forest-pulse {{ transform-box: fill-box; transform-origin: center; animation: mirrorForestPulse 11.1s ease-in-out infinite; }}
    .beam-a {{ transform-box: fill-box; transform-origin: top center; animation: beamSwayA 23.7s ease-in-out infinite -6.4s; }}
    .beam-b {{ transform-box: fill-box; transform-origin: top center; animation: beamSwayB 31.3s ease-in-out infinite -17.9s; }}
    .leaf-a {{ transform-box: fill-box; transform-origin: center; animation: leafDriftA 21.1s ease-in-out infinite; }}
    .leaf-b {{ transform-box: fill-box; transform-origin: center; animation: leafDriftB 24.7s ease-in-out infinite; }}
    .leaf-c {{ transform-box: fill-box; transform-origin: center; animation: leafDriftC 22.9s ease-in-out infinite; }}
    .mote-a {{ transform-box: fill-box; transform-origin: center; animation: moteFloatA 15.1s ease-in-out infinite; }}
    .mote-b {{ transform-box: fill-box; transform-origin: center; animation: moteFloatB 17.9s ease-in-out infinite; }}
    .mote-c {{ transform-box: fill-box; transform-origin: center; animation: moteFloatC 19.3s ease-in-out infinite; }}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .beam-a {{ opacity: 0.68; transform: none; }}
      .beam-b {{ opacity: 0.54; transform: none; }}
      .leaf-a {{ opacity: 0.72; transform: translate(22px, 118px) rotate(42deg); }}
      .leaf-b {{ opacity: 0.68; transform: translate(-18px, 146px) rotate(-54deg); }}
      .leaf-c {{ opacity: 0.66; transform: translate(10px, 174px) rotate(24deg); }}
      .mote-a, .mote-b, .mote-c {{ opacity: 0.48; }}
      .mirror-forest-pulse {{ opacity: 0.72; transform: none; }}
      {dark_reduced}
      {wisp_reduced}
    }}
  </style>

  <!-- Base theme fill -->
  <rect width="1344" height="756" fill="{base_bg}"/>

  <g transform="translate(0, {y_shift})">
    <!-- 1. Photorealistic Caras Galadhon Matte Painting Base -->
    <image href="data:image/jpeg;base64,{b64_img}" x="0" y="0" width="1344" height="756" preserveAspectRatio="none"{img_filter}/>
    <!-- 1b. Mirror of Galadriel Upward Silver-Blue Forest Illumination & Low Basin Mist Halo -->
    {mirror_forest_xml}
    {mode_fx}{wisp_fx}

    <!-- 5. Drifting Elven Light Motes -->
    <g id="light-motes" opacity="{motes_op}" style="mix-blend-mode:screen" filter="url(#blurTight)">
      {motes_xml}
    </g>

    <!-- 5b. Glowing Elven Fireflies Dancing Through the Mallorn Grove -->
    {fireflies_xml}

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
