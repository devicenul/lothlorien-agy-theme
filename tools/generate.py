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
        "sidebar": "#dad2c1",
        "card": "#faf8f2",
        "homeGlow": "#c7a23c26",
        "border": "#383b2c3d",
        "cardBorder": "#383b2c4d",
        "link": "#175478",
        "success": "#28603f",
        "warning": "#825105",
        "error": "#a12f27",
        "sidebarStrong": "#cdc3af",
        "cardStrong": "#f2ede2",
        "borderStrong": "#2b2f2161",
        "cardBorderStrong": "#2b2f2173",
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
            "opacity": 0.40,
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
            "opacity": 0.72,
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
    """Slow-falling organic golden mallorn leaves with varied sizes, midrib veins, and 3D tumble."""
    grad_ids = ["leafMoonA", "leafMoonB"] if is_dark else ["leafGoldA", "leafGoldB"]
    vein_col = "#6d5f36" if is_dark else "#9a6310"
    op = ("0.72" if is_dark else "0.88") if is_home else ("0.62" if is_dark else "0.82")
    # (x, y, scale, rot0, dur, delay, cls)
    if is_home:
        leaves = [
            (165, 78, 1.08, -22, 27.1, -3.7, "leaf-a"),
            (310, 128, 0.88, 18, 33.7, -14.2, "leaf-b"),
            (465, 84, 1.15, -34, 29.3, -21.8, "leaf-c"),
            (615, 138, 0.92, 26, 36.1, -8.4, "leaf-b"),
            (775, 92, 1.04, -14, 28.3, -17.1, "leaf-a"),
            (935, 118, 1.16, 30, 34.9, -5.9, "leaf-c"),
            (1095, 96, 0.96, -28, 31.1, -24.3, "leaf-a"),
            (255, 275, 0.94, 15, 32.3, -19.7, "leaf-c"),
            (545, 248, 1.06, -20, 26.3, -11.3, "leaf-a"),
            (855, 268, 0.86, 24, 37.9, -2.9, "leaf-b"),
            (1165, 236, 1.00, -18, 30.7, -15.6, "leaf-b"),
        ]
    else:
        # Calm chat profile: 5 outer-edge leaves framing the conversation
        leaves = [
            (135, 88, 1.02, -20, 29.3, -5.3, "leaf-a"),
            (215, 242, 0.90, 22, 34.7, -18.8, "leaf-c"),
            (1085, 94, 1.10, -26, 31.7, -11.1, "leaf-b"),
            (1165, 228, 0.92, 16, 37.1, -23.4, "leaf-c"),
            (1235, 148, 0.86, -12, 33.1, -8.7, "leaf-a"),
        ]
    leaf_d = "M0,-7.5 C4.2,-4.4 5.0,1.4 1.0,7.2 C0.3,8.0 -0.3,8.0 -1.0,7.2 C-4.8,1.6 -3.8,-4.4 0,-7.5 Z"
    vein_d = "M0,-6.4 Q0.7,0 0,6.6"
    out = []
    for idx, (x, y, sc, rot0, dur, delay, cls) in enumerate(leaves):
        gid = grad_ids[idx % len(grad_ids)]
        out.append(
            f'<g transform="translate({x},{y})" opacity="{op}">'
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<g transform="rotate({rot0}) scale({sc:.2f})">'
            f'<path d="{leaf_d}" fill="url(#{gid})"/>'
            f'<path d="{vein_d}" fill="none" stroke="{vein_col}" stroke-width="0.6" opacity="0.38"/>'
            f"</g></g></g>"
        )
    return "\n      ".join(out)


def build_star_lanterns() -> str:
    """Ethereal silver-white and pale-gold elven star-lanterns shimmering gently in Caras Galadhon."""
    # (cx, cy, r_core, r_halo, dur, delay, cls, halo_id)
    lanterns = [
        # Left flet arches
        (158, 162, 4.6, 19, 9.7, -1.5, "star-a", "lanternSilver"),
        (204, 152, 5.2, 22, 12.1, -6.4, "star-b", "lanternGold"),
        (254, 154, 5.0, 21, 10.9, -3.8, "star-c", "lanternSilver"),
        (304, 166, 4.6, 18, 14.3, -9.1, "star-a", "lanternGold"),
        # Left-to-center bridge
        (368, 186, 4.0, 15, 11.7, -5.6, "star-b", "lanternSilver"),
        (418, 186, 4.0, 15, 13.3, -8.2, "star-c", "lanternGold"),
        (562, 198, 4.0, 15, 9.3, -2.1, "star-a", "lanternSilver"),
        (612, 206, 4.2, 16, 15.7, -11.0, "star-b", "lanternGold"),
        (662, 214, 4.0, 15, 10.3, -1.9, "star-c", "lanternSilver"),
        # Center flet
        (714, 218, 4.8, 20, 12.7, -7.7, "star-a", "lanternGold"),
        (756, 214, 5.4, 24, 10.1, -4.1, "star-b", "lanternSilver"),
        (798, 218, 4.8, 20, 14.1, -9.8, "star-c", "lanternGold"),
        # Center-to-right bridge
        (856, 206, 4.0, 15, 11.1, -2.8, "star-a", "lanternSilver"),
        (904, 192, 4.2, 16, 13.7, -10.3, "star-b", "lanternGold"),
        (946, 178, 4.0, 15, 9.5, -5.8, "star-c", "lanternSilver"),
        # Right grand flet
        (990, 146, 5.0, 21, 15.3, -1.6, "star-a", "lanternGold"),
        (1044, 134, 5.8, 26, 11.3, -6.2, "star-b", "lanternSilver"),
        (1102, 134, 5.6, 25, 13.1, -3.9, "star-c", "lanternGold"),
        (1148, 144, 5.0, 21, 9.1, -7.9, "star-a", "lanternSilver"),
        # Spiral stairs
        (286, 370, 3.8, 14, 10.7, -4.4, "star-b", "lanternGold"),
        (222, 418, 3.8, 14, 13.9, -8.6, "star-c", "lanternSilver"),
        (1088, 256, 4.0, 15, 9.9, -2.2, "star-a", "lanternSilver"),
        (1018, 326, 4.2, 16, 14.7, -11.7, "star-b", "lanternGold"),
        (1132, 442, 4.0, 15, 11.9, -1.8, "star-c", "lanternSilver"),
        (1084, 488, 3.8, 14, 12.3, -6.5, "star-a", "lanternGold"),
        # Branch junctions & talan eaves
        (236, 140, 3.4, 13, 10.5, -4.0, "star-b", "lanternSilver"),
        (690, 182, 3.6, 14, 14.9, -8.1, "star-c", "lanternSilver"),
        (1030, 100, 3.4, 13, 11.5, -3.6, "star-a", "lanternGold"),
        (1118, 118, 3.6, 14, 16.3, -10.2, "star-b", "lanternSilver"),
    ]
    items = []
    for cx, cy, rc, rh, dur, delay, cls, hid in lanterns:
        core_id = "lanternCoreSilver" if hid == "lanternSilver" else "lanternCoreGold"
        items.append(
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#{hid})"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{rc:.1f}" fill="url(#{core_id})"/>'
            f"</g>"
        )
    return "\n        ".join(items)


def build_light_motes(is_dark: bool, is_home: bool) -> str:
    """Gentle drifting elven light / sunlit pollen motes with soft radial halo + crisp core."""
    halo_id = "moteHaloDark" if is_dark else "moteHaloLight"
    core_col = "#dcf0ff" if is_dark else "#fffbe0"
    r_halo = 3.8 if is_dark else 4.4
    if is_home:
        if is_dark:
            motes = [
                (460, 480, 1.5, 15.7, -2.3, "mote-a"),
                (540, 520, 1.3, 19.9, -6.4, "mote-b"),
                (690, 460, 1.5, 17.1, -10.2, "mote-c"),
                (820, 510, 1.6, 16.9, -4.1, "mote-a"),
                (875, 540, 1.4, 18.3, -8.8, "mote-b"),
                (960, 475, 1.5, 20.7, -12.5, "mote-c"),
                (620, 585, 1.3, 21.3, -3.3, "mote-a"),
                (785, 430, 1.4, 23.1, -7.6, "mote-b"),
            ]
        else:
            # Sunlit pollen motes drifting through the morning sunbeam shafts
            motes = [
                (485, 360, 1.6, 17.3, -2.9, "mote-a"),
                (565, 455, 1.5, 21.1, -8.4, "mote-b"),
                (645, 295, 1.7, 19.7, -13.2, "mote-c"),
                (725, 415, 1.6, 16.3, -4.7, "mote-a"),
                (815, 335, 1.7, 22.9, -11.1, "mote-b"),
                (895, 465, 1.5, 18.1, -6.3, "mote-c"),
                (975, 265, 1.6, 20.3, -15.4, "mote-a"),
                (685, 520, 1.5, 23.7, -9.2, "mote-b"),
            ]
    else:
        motes = [
            (260, 490, 1.4, 18.3, -3.7, "mote-a"),
            (420, 560, 1.3, 21.7, -11.2, "mote-b"),
            (945, 535, 1.4, 19.9, -6.8, "mote-c"),
            (1080, 470, 1.3, 23.1, -14.1, "mote-a"),
        ]
    return "\n      ".join(
        f'<g transform="translate({x},{y})">'
        f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
        f'<circle cx="0" cy="0" r="{r_halo}" fill="url(#{halo_id})"/>'
        f'<circle cx="0" cy="0" r="{r}" fill="{core_col}"/>'
        f"</g></g>"
        for x, y, r, dur, delay, cls in motes
    )


def build_elven_fireflies(is_dark: bool, is_home: bool) -> str:
    """Glowing elven fireflies dancing calmly through the moonlit Mallorn grove (Dark mode)."""
    if not is_dark:
        return ""
    # 9 well-spaced fireflies with calm 9.7-16.9s single-peak breathing
    # (x, y, r_core, r_halo, drift_cls, drift_dur, drift_delay, blink_cls, blink_dur, blink_delay, is_gold)
    fireflies = [
        (178, 372, 1.8, 12, "ff-drift-a", 21.1, -2.7, "ff-blink-a", 9.7, -1.3, True),
        (285, 498, 2.0, 14, "ff-drift-b", 24.7, -9.4, "ff-blink-b", 12.7, -5.9, False),
        (418, 462, 1.9, 13, "ff-drift-c", 27.1, -15.2, "ff-blink-c", 14.9, -8.5, True),
        (548, 408, 1.8, 12, "ff-drift-a", 22.9, -6.6, "ff-blink-b", 11.3, -3.4, False),
        (688, 456, 2.0, 14, "ff-drift-b", 26.3, -12.8, "ff-blink-a", 13.9, -7.2, True),
        (786, 534, 2.1, 15, "ff-drift-c", 19.7, -4.9, "ff-blink-c", 16.3, -2.5, False),
        (932, 438, 1.9, 13, "ff-drift-a", 25.1, -16.4, "ff-blink-b", 10.9, -6.3, True),
        (1062, 486, 2.0, 14, "ff-drift-b", 23.3, -8.2, "ff-blink-a", 15.7, -9.9, False),
        (1176, 424, 1.8, 12, "ff-drift-c", 29.3, -13.6, "ff-blink-c", 16.9, -4.1, True),
    ]
    out = []
    for x, y, rc, rh, d_cls, d_dur, d_del, b_cls, b_dur, b_del, is_gold in fireflies:
        halo_id = "fireflyGold" if is_gold else "fireflySilver"
        core_col = "#fffbe0" if is_gold else "#eefaff"
        out.append(
            f'<g transform="translate({x},{y})">'
            f'<g class="{d_cls}" style="animation-duration:{d_dur:.1f}s;animation-delay:{d_del:.1f}s">'
            f'<g class="{b_cls}" style="animation-duration:{b_dur:.1f}s;animation-delay:{b_del:.1f}s">'
            f'<circle cx="0" cy="0" r="{rh}" fill="url(#{halo_id})"/>'
            f'<circle cx="0" cy="0" r="{rc:.1f}" fill="{core_col}"/>'
            f"</g></g></g>"
        )
    ff_op = "0.90" if is_home else "0.78"
    calm_attr = "" if is_home else ' class="calm-hide"'
    inner = "\n        ".join(out)
    return (
        f'      <g id="elven-fireflies"{calm_attr} opacity="{ff_op}">\n'
        f"        {inner}\n"
        "      </g>"
    )


def build_mirror_forest_glow(is_dark: bool, is_home: bool) -> str:
    """Luminous upward silver-blue / starlight illumination from the Mirror of Galadriel into the surrounding mallorn forest."""
    glow_op = ("0.85" if is_home else "0.62") if is_dark else ("0.42" if is_home else "0.48")
    return (
        f'      <g id="mirror-forest-glow" opacity="{glow_op}">\n'
        f'        <!-- Soft upward radial wash illuminating overhanging mallorn boughs & clearing air -->\n'
        f'        <ellipse cx="842" cy="434" rx="285" ry="215" fill="url(#mirrorUpwardWash)" class="mirror-forest-pulse" '
        f'style="animation-duration:37.1s;animation-delay:-14.3s"/>\n'
        f'        <!-- Reflected silver-blue bounce onto nearby mallorn trunks, roots & stone pedestal -->\n'
        f'        <ellipse cx="722" cy="524" rx="148" ry="116" fill="url(#mirrorTrunkWash)" class="mirror-forest-pulse" '
        f'style="animation-duration:29.3s;animation-delay:-8.7s"/>\n'
        f'        <ellipse cx="994" cy="516" rx="156" ry="124" fill="url(#mirrorTrunkWash)" class="mirror-forest-pulse" '
        f'style="animation-duration:31.7s;animation-delay:-19.1s"/>\n'
        f'        <ellipse cx="842" cy="604" rx="126" ry="52" fill="url(#mirrorTrunkWash)" class="mirror-forest-pulse" '
        f'style="animation-duration:23.9s;animation-delay:-5.3s"/>\n'
        f'        <!-- Soft low basin mist halo hugging the pedestal rim -->\n'
        f'        <ellipse cx="842" cy="584" rx="138" ry="24" fill="url(#mirrorRimMist)" class="mirror-forest-pulse" '
        f'style="animation-duration:19.7s;animation-delay:-11.9s"/>\n'
        f'        <g opacity="0.72">\n'
        f'          <ellipse cx="842" cy="572" rx="182" ry="38" fill="url(#mirrorRimMist)" class="mirror-forest-pulse" '
        f'style="animation-duration:26.3s;animation-delay:-3.1s"/>\n'
        f'        </g>\n'
        f'      </g>'
    )


def build_mirror_wisps(is_dark: bool, is_home: bool) -> str:
    """Occasional solitary pale-silver/gold starlight wisps rising gently out of the Mirror of Galadriel."""
    wisp_op = ("0.86" if is_dark else "0.58") if is_home else ("0.72" if is_dark else "0.52")
    calm_attr = "" if is_home else ' class="calm-hide"'
    c_silver = "#e6f5ff" if is_dark else "#f2f8ff"
    c_gold = "#fff2c2" if is_dark else "#fff6d4"
    return (
        f'      <g id="mirror-starlight-wisps"{calm_attr} opacity="{wisp_op}">\n'
        f'        <g class="mirror-wisp-a">\n'
        f'          <circle cx="834" cy="576" r="7.5" fill="url(#mirrorWispSilver)"/>\n'
        f'          <circle cx="834" cy="576" r="1.6" fill="{c_silver}"/>\n'
        f'        </g>\n'
        f'        <g class="mirror-wisp-b">\n'
        f'          <circle cx="852" cy="578" r="6.8" fill="url(#mirrorWispGold)"/>\n'
        f'          <circle cx="852" cy="578" r="1.4" fill="{c_gold}"/>\n'
        f'        </g>\n'
        f'      </g>'
    )


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    is_home = surface == "home"
    y_shift = -46 if is_home else 0

    leaves_xml = build_mallorn_leaves(is_dark, is_home)
    motes_xml = build_light_motes(is_dark, is_home)
    motes_op = ("0.95" if is_dark else "0.82") if is_home else ("0.78" if is_dark else "0.70")
    beam_op = "1" if is_home else "0.62"

    base_bg = "#0b111c" if is_dark else "#efeae0"
    img_filter = ' filter="url(#nightGrade)"' if is_dark else ' filter="url(#dayRichness)"'

    if is_home:
        # Image ends at y = 756 - 46 = 710; fade reaches stop-opacity="1" at y=710, then solid fill covers 709..756
        extra_fade = (
            '<rect x="0" y="500" width="1344" height="210" fill="url(#homeBottomFade)"/>\n'
            f'  <rect x="0" y="709" width="1344" height="47" fill="{base_bg}"/>'
        )
        surface_grad = f"""    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="45%" stop-color="{base_bg}" stop-opacity="0.58"/>
      <stop offset="78%" stop-color="{base_bg}" stop-opacity="0.94"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>"""
    else:
        extra_fade = '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'
        surface_grad = f"""    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.26 if is_dark else 0.05}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.38 if is_dark else 0.12}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.64 if is_dark else 0.24}"/>
    </radialGradient>"""

    beam_mask_defs = """    <linearGradient id="beamEdgeH" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#000"/>
      <stop offset="26%" stop-color="#fff"/>
      <stop offset="74%" stop-color="#fff"/>
      <stop offset="100%" stop-color="#000"/>
    </linearGradient>
    <mask id="beamFeatherMask" maskUnits="userSpaceOnUse" x="-110" y="-10" width="220" height="680">
      <rect x="-95" y="0" width="190" height="660" fill="url(#beamEdgeH)"/>
    </mask>"""

    leaf_defs = (
        """    <linearGradient id="leafMoonA" x1="15%" y1="0%" x2="85%" y2="100%">
      <stop offset="0%" stop-color="#ead99e"/>
      <stop offset="55%" stop-color="#c4ae6e"/>
      <stop offset="100%" stop-color="#8f7d4b"/>
    </linearGradient>
    <linearGradient id="leafMoonB" x1="20%" y1="0%" x2="80%" y2="100%">
      <stop offset="0%" stop-color="#e2dab8"/>
      <stop offset="55%" stop-color="#b6ab84"/>
      <stop offset="100%" stop-color="#827858"/>
    </linearGradient>
    <radialGradient id="moteHaloDark" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#d8efff" stop-opacity="0.82"/>
      <stop offset="50%" stop-color="#8cc4f2" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#4e88cc" stop-opacity="0"/>
    </radialGradient>"""
        if is_dark
        else """    <linearGradient id="leafGoldA" x1="15%" y1="0%" x2="85%" y2="100%">
      <stop offset="0%" stop-color="#f8e182"/>
      <stop offset="52%" stop-color="#e4ab2c"/>
      <stop offset="100%" stop-color="#b57410"/>
    </linearGradient>
    <linearGradient id="leafGoldB" x1="20%" y1="0%" x2="80%" y2="100%">
      <stop offset="0%" stop-color="#fbe99a"/>
      <stop offset="54%" stop-color="#d89d22"/>
      <stop offset="100%" stop-color="#a3650c"/>
    </linearGradient>
    <radialGradient id="moteHaloLight" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff9db" stop-opacity="0.86"/>
      <stop offset="50%" stop-color="#f5d26b" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#d49b2a" stop-opacity="0"/>
    </radialGradient>"""
    )

    if is_dark:
        lanterns_xml = build_star_lanterns()
        lantern_op = "1" if is_home else "0.62"
        mirror_op = "1" if is_home else "0.64"
        ripple_cls = "mirror-ripple" if is_home else "mirror-ripple calm-hide"
        ripple_xml = (
            f'        <ellipse cx="842" cy="580" rx="52" ry="7.2" fill="none" stroke="#d8f2ff" stroke-width="0.95" class="{ripple_cls}" style="animation-duration:8.9s;animation-delay:-2.1s"/>\n'
            f'        <ellipse cx="842" cy="580" rx="52" ry="7.2" fill="none" stroke="#b0dcfa" stroke-width="0.8" class="{ripple_cls}" style="animation-duration:11.3s;animation-delay:-6.7s"/>'
        )

        defs_mode = f"""{beam_mask_defs}
    <!-- Cinematic Fellowship nocturnal Caras Galadhon color grade (midnight blue-indigo & silver moonlight) -->
    <filter id="nightGrade" color-interpolation-filters="sRGB">
      <feColorMatrix type="matrix"
        values="0.24 0.16 0.08 0 -0.02
                0.14 0.30 0.18 0 -0.01
                0.16 0.34 0.56 0  0.03
                0    0    0    1  0"/>
    </filter>

    <!-- Moonbeams, Elven Star-Lanterns & Galadriel's Mirror -->
    <linearGradient id="moonBeamGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#c8e4ff" stop-opacity="0.22"/>
      <stop offset="52%" stop-color="#84b4e8" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#5882b8" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="lanternSilver" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#eef7ff" stop-opacity="0.86"/>
      <stop offset="40%" stop-color="#9ad0ff" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#4e88cc" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lanternGold" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4c4" stop-opacity="0.84"/>
      <stop offset="40%" stop-color="#f0c464" stop-opacity="0.36"/>
      <stop offset="100%" stop-color="#b87e1c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lanternCoreSilver" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f6fbff" stop-opacity="0.96"/>
      <stop offset="55%" stop-color="#d8efff" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="#9ad0ff" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lanternCoreGold" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fffbe0" stop-opacity="0.96"/>
      <stop offset="55%" stop-color="#ffebb0" stop-opacity="0.56"/>
      <stop offset="100%" stop-color="#f0c464" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mirrorGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#e0f4ff" stop-opacity="0.86"/>
      <stop offset="46%" stop-color="#7ec4f2" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#3c78b8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mirrorCoreGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#e8f6ff" stop-opacity="0.90"/>
      <stop offset="62%" stop-color="#c2e8ff" stop-opacity="0.46"/>
      <stop offset="100%" stop-color="#7ec4f2" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mirrorMist" cx="50%" cy="60%" r="50%">
      <stop offset="0%" stop-color="#b8e2ff" stop-opacity="0.30"/>
      <stop offset="62%" stop-color="#6ca8de" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#386498" stop-opacity="0"/>
    </radialGradient>"""

        dark_css = """    @keyframes mirrorPulse {
      0%, 100% { opacity: 0.70; transform: scale(0.98); }
      50% { opacity: 0.90; transform: scale(1.02); }
    }
    @keyframes starA {
      0%, 100% { opacity: 0.74; }
      50% { opacity: 0.94; }
    }
    @keyframes starB {
      0%, 100% { opacity: 0.90; }
      50% { opacity: 0.72; }
    }
    @keyframes starC {
      0%, 100% { opacity: 0.78; }
      45% { opacity: 0.95; }
      80% { opacity: 0.74; }
    }
    .mirror-pulse { transform-box: fill-box; transform-origin: center; animation: mirrorPulse 21.1s ease-in-out infinite; }
    .star-a { animation: starA 11.1s ease-in-out infinite; }
    .star-b { animation: starB 13.3s ease-in-out infinite; }
    .star-c { animation: starC 12.1s ease-in-out infinite; }"""

        dark_reduced = """.star-a, .star-b, .star-c { opacity: 0.86; }
      .mirror-pulse { opacity: 0.80; transform: none; }"""

        atmosphere_mode_fx = f"""
      <!-- 2. Ethereal Silver-Blue Moonbeams through the Mallorn Canopy (gradient-feathered, no blur filter) -->
      <g id="night-beams" opacity="{beam_op}">
        <g transform="translate(930,-20) rotate(27.4)">
          <rect x="-95" y="0" width="190" height="640" fill="url(#moonBeamGrad)" mask="url(#beamFeatherMask)" class="beam-a"/>
        </g>
        <g transform="translate(650,-20) rotate(24.8)" opacity="0.72">
          <rect x="-82" y="0" width="164" height="600" fill="url(#moonBeamGrad)" mask="url(#beamFeatherMask)" class="beam-b"/>
        </g>
      </g>

      <!-- 3. The Mirror of Galadriel (ethereal shimmering water surface at 842, 580) -->
      <g id="galadriel-mirror" opacity="{mirror_op}">
        <ellipse cx="842" cy="580" rx="92" ry="12" fill="url(#mirrorGlow)" class="mirror-pulse" style="animation-duration:21.1s;animation-delay:-6.7s"/>
        <g opacity="0.64">
          <ellipse cx="842" cy="580" rx="62" ry="7.2" fill="url(#mirrorCoreGrad)" class="mirror-pulse" style="animation-duration:13.1s;animation-delay:-4.3s"/>
        </g>
        <ellipse cx="842" cy="566" rx="76" ry="28" fill="url(#mirrorMist)" class="mirror-pulse" style="animation-duration:27.7s;animation-delay:-15.9s"/>
{ripple_xml}
      </g>"""

        lanterns_group = f"""
      <!-- 4. Gently Shimmering Elven Star-Lanterns in the Boughs & Flets -->
      <g id="star-lanterns" opacity="{lantern_op}">
        {lanterns_xml}
      </g>"""
    else:
        defs_mode = f"""{beam_mask_defs}
    <filter id="dayRichness" color-interpolation-filters="sRGB">
      <feColorMatrix type="saturate" values="1.12" result="sat"/>
      <feComponentTransfer in="sat">
        <feFuncR type="linear" slope="0.92" intercept="-0.01"/>
        <feFuncG type="linear" slope="0.92" intercept="-0.01"/>
        <feFuncB type="linear" slope="0.91" intercept="-0.01"/>
      </feComponentTransfer>
    </filter>

    <!-- Golden Morning Sunbeam Gradient -->
    <linearGradient id="sunBeamGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#fff4c8" stop-opacity="0.30"/>
      <stop offset="52%" stop-color="#ffd97d" stop-opacity="0.11"/>
      <stop offset="100%" stop-color="#ffd97d" stop-opacity="0"/>
    </linearGradient>"""

        dark_css = ""
        dark_reduced = ""
        lanterns_group = ""

        light_ripple_cls = "mirror-ripple" if is_home else "mirror-ripple calm-hide"
        light_ripple_op = "0.82" if is_home else "0.68"
        light_ripple_xml = (
            '\n      <!-- 3. Subtle Sunlit Ripples on the Mirror of Galadriel (842, 580) -->\n'
            f'      <g id="galadriel-mirror-ripples" opacity="{light_ripple_op}">\n'
            f'        <ellipse cx="842" cy="580" rx="52" ry="7.2" fill="none" stroke="#fff9de" stroke-width="1.05" class="{light_ripple_cls}" style="animation-duration:8.9s;animation-delay:-2.1s"/>\n'
            f'        <ellipse cx="842" cy="580" rx="52" ry="7.2" fill="none" stroke="#e4f4ff" stroke-width="0.9" class="{light_ripple_cls}" style="animation-duration:11.3s;animation-delay:-6.7s"/>\n'
            "      </g>"
        )
        atmosphere_mode_fx = f"""
      <!-- 2. Dappled Golden Morning Sunbeams slanting through the Mallorn Canopy (gradient-feathered) -->
      <g id="day-beams" opacity="{beam_op}">
        <g transform="translate(1050,-20) rotate(30.5)">
          <rect x="-95" y="0" width="190" height="655" fill="url(#sunBeamGrad)" mask="url(#beamFeatherMask)" class="beam-a"/>
        </g>
        <g transform="translate(720,-20) rotate(26.6)" opacity="0.72">
          <rect x="-85" y="0" width="170" height="610" fill="url(#sunBeamGrad)" mask="url(#beamFeatherMask)" class="beam-b"/>
        </g>
      </g>{light_ripple_xml}"""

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

    wisp_defs = """    <radialGradient id="mirrorWispSilver" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f0f8ff" stop-opacity="0.88"/>
      <stop offset="45%" stop-color="#a8d8ff" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#5c98d8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mirrorWispGold" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff6d4" stop-opacity="0.86"/>
      <stop offset="45%" stop-color="#f2cf78" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#b88828" stop-opacity="0"/>
    </radialGradient>"""
    if is_dark:
        wisp_defs += """
    <radialGradient id="fireflyGold" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff8d6" stop-opacity="0.92"/>
      <stop offset="32%" stop-color="#f7d66d" stop-opacity="0.48"/>
      <stop offset="68%" stop-color="#d49b2a" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#a86d10" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="fireflySilver" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#f2fbff" stop-opacity="0.92"/>
      <stop offset="32%" stop-color="#9ad8ff" stop-opacity="0.48"/>
      <stop offset="68%" stop-color="#4e94d4" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#285c94" stop-opacity="0"/>
    </radialGradient>"""

    home_fx_css = """    @keyframes mirrorRipple {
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
    .mirror-ripple { transform-box: fill-box; transform-origin: center; animation: mirrorRipple 8.9s ease-out infinite; }
    .mirror-wisp-a { transform-box: fill-box; transform-origin: center; animation: mirrorWispA 19.7s ease-in-out infinite -5.1s; }
    .mirror-wisp-b { transform-box: fill-box; transform-origin: center; animation: mirrorWispB 29.3s ease-in-out infinite -16.7s; }"""
    home_fx_reduced = (
        ".mirror-ripple { opacity: 0; }\n"
        "      .mirror-wisp-a, .mirror-wisp-b { opacity: 0; display: none; }"
    )
    if is_dark:
        home_fx_css += """
    @keyframes ffDriftA {
      0%, 100% { transform: translate(0px, 0px); }
      25% { transform: translate(20px, -14px); }
      52% { transform: translate(6px, -26px); }
      78% { transform: translate(-16px, -10px); }
    }
    @keyframes ffDriftB {
      0%, 100% { transform: translate(0px, 0px); }
      28% { transform: translate(-22px, -12px); }
      56% { transform: translate(-6px, -24px); }
      82% { transform: translate(18px, -8px); }
    }
    @keyframes ffDriftC {
      0%, 100% { transform: translate(0px, 0px); }
      24% { transform: translate(14px, 10px); }
      50% { transform: translate(24px, -12px); }
      76% { transform: translate(-10px, -20px); }
    }
    @keyframes ffBlinkA {
      0%, 100% { opacity: 0.36; transform: scale(0.88); }
      46% { opacity: 0.84; transform: scale(1.06); }
    }
    @keyframes ffBlinkB {
      0%, 100% { opacity: 0.38; transform: scale(0.90); }
      52% { opacity: 0.82; transform: scale(1.05); }
    }
    @keyframes ffBlinkC {
      0%, 100% { opacity: 0.35; transform: scale(0.88); }
      58% { opacity: 0.85; transform: scale(1.06); }
    }
    .ff-drift-a { animation: ffDriftA 21.1s ease-in-out infinite; }
    .ff-drift-b { animation: ffDriftB 24.7s ease-in-out infinite; }
    .ff-drift-c { animation: ffDriftC 27.1s ease-in-out infinite; }
    .ff-blink-a { transform-box: fill-box; transform-origin: center; animation: ffBlinkA 11.3s ease-in-out infinite; }
    .ff-blink-b { transform-box: fill-box; transform-origin: center; animation: ffBlinkB 13.9s ease-in-out infinite; }
    .ff-blink-c { transform-box: fill-box; transform-origin: center; animation: ffBlinkC 15.7s ease-in-out infinite; }"""
        home_fx_reduced += (
            "\n      .ff-drift-a, .ff-drift-b, .ff-drift-c { transform: none; }\n"
            "      .ff-blink-a, .ff-blink-b, .ff-blink-c { opacity: 0.62; transform: none; }"
        )

    fireflies_xml = build_elven_fireflies(is_dark, is_home)
    wisps_xml = build_mirror_wisps(is_dark, is_home)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
{defs_mode}
{leaf_defs}
{mirror_forest_defs}
{wisp_defs}

    <!-- Surface Fade -->
{surface_grad}
  </defs>

  <style>
    @keyframes beamSwayA {{
      0%, 100% {{ opacity: 0.54; transform: translateX(0px) scaleX(0.97) skewX(0deg); }}
      50% {{ opacity: 0.90; transform: translateX(13px) scaleX(1.04) skewX(1.2deg); }}
    }}
    @keyframes beamSwayB {{
      0%, 100% {{ opacity: 0.48; transform: translateX(8px) scaleX(1.02) skewX(-0.8deg); }}
      50% {{ opacity: 0.84; transform: translateX(-10px) scaleX(0.96) skewX(1.0deg); }}
    }}
    @keyframes leafDriftA {{
      0% {{ transform: translate(0px, 0px) rotate(0deg) scaleY(1); opacity: 0; }}
      12% {{ opacity: 0.92; }}
      34% {{ transform: translate(34px, 108px) rotate(95deg) scaleY(0.32); opacity: 0.88; }}
      64% {{ transform: translate(54px, 212px) rotate(195deg) scaleY(-0.85); opacity: 0.76; }}
      88% {{ opacity: 0.56; }}
      100% {{ transform: translate(18px, 320px) rotate(285deg) scaleY(0.45); opacity: 0; }}
    }}
    @keyframes leafDriftB {{
      0% {{ transform: translate(0px, 0px) rotate(0deg) scaleY(1); opacity: 0; }}
      14% {{ opacity: 0.88; }}
      38% {{ transform: translate(-38px, 114px) rotate(-105deg) scaleY(0.28); opacity: 0.82; }}
      68% {{ transform: translate(-18px, 210px) rotate(-190deg) scaleY(-0.80); opacity: 0.70; }}
      86% {{ opacity: 0.52; }}
      100% {{ transform: translate(24px, 305px) rotate(-265deg) scaleY(0.50); opacity: 0; }}
    }}
    @keyframes leafDriftC {{
      0% {{ transform: translate(0px, 0px) rotate(12deg) scaleY(0.9); opacity: 0; }}
      13% {{ opacity: 0.88; }}
      40% {{ transform: translate(24px, 122px) rotate(-72deg) scaleY(-0.72); opacity: 0.82; }}
      72% {{ transform: translate(-26px, 232px) rotate(48deg) scaleY(0.34); opacity: 0.66; }}
      88% {{ opacity: 0.48; }}
      100% {{ transform: translate(-8px, 315px) rotate(145deg) scaleY(0.85); opacity: 0; }}
    }}
    @keyframes moteFloatA {{
      0% {{ transform: translate(0px, 8px) scale(0.68); opacity: 0; }}
      18% {{ opacity: 0.78; }}
      52% {{ transform: translate(14px, -22px) scale(1.10); opacity: 0.82; }}
      84% {{ opacity: 0.46; }}
      100% {{ transform: translate(-6px, -44px) scale(0.75); opacity: 0; }}
    }}
    @keyframes moteFloatB {{
      0% {{ transform: translate(0px, 10px) scale(0.70); opacity: 0; }}
      20% {{ opacity: 0.74; }}
      55% {{ transform: translate(-16px, -18px) scale(1.08); opacity: 0.80; }}
      85% {{ opacity: 0.42; }}
      100% {{ transform: translate(8px, -40px) scale(0.72); opacity: 0; }}
    }}
    @keyframes moteFloatC {{
      0% {{ transform: translate(0px, 6px) scale(0.72); opacity: 0; }}
      16% {{ opacity: 0.76; }}
      48% {{ transform: translate(10px, -26px) scale(1.12); opacity: 0.78; }}
      82% {{ opacity: 0.44; }}
      100% {{ transform: translate(-12px, -48px) scale(0.70); opacity: 0; }}
    }}
    @keyframes mirrorForestPulse {{
      0%, 100% {{ opacity: 0.70; transform: scale(0.98); }}
      50% {{ opacity: 0.90; transform: scale(1.02); }}
    }}
{dark_css}
{home_fx_css}
    .mirror-forest-pulse {{ transform-box: fill-box; transform-origin: center; animation: mirrorForestPulse 29.3s ease-in-out infinite; }}
    .beam-a {{ transform-box: fill-box; transform-origin: top center; animation: beamSwayA 23.7s ease-in-out infinite -6.4s; }}
    .beam-b {{ transform-box: fill-box; transform-origin: top center; animation: beamSwayB 31.3s ease-in-out infinite -17.9s; }}
    .leaf-a {{ transform-box: fill-box; transform-origin: center; animation: leafDriftA 29.3s ease-in-out infinite; }}
    .leaf-b {{ transform-box: fill-box; transform-origin: center; animation: leafDriftB 34.7s ease-in-out infinite; }}
    .leaf-c {{ transform-box: fill-box; transform-origin: center; animation: leafDriftC 31.7s ease-in-out infinite; }}
    .mote-a {{ transform-box: fill-box; transform-origin: center; animation: moteFloatA 17.3s ease-in-out infinite; }}
    .mote-b {{ transform-box: fill-box; transform-origin: center; animation: moteFloatB 21.1s ease-in-out infinite; }}
    .mote-c {{ transform-box: fill-box; transform-origin: center; animation: moteFloatC 19.7s ease-in-out infinite; }}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .beam-a {{ opacity: 0.68; transform: none; }}
      .beam-b {{ opacity: 0.54; transform: none; }}
      .leaf-a {{ opacity: 0.76; transform: translate(22px, 118px) rotate(42deg); }}
      .leaf-b {{ opacity: 0.72; transform: translate(-18px, 146px) rotate(-54deg); }}
      .leaf-c {{ opacity: 0.70; transform: translate(10px, 174px) rotate(24deg); }}
      .mote-a, .mote-b, .mote-c {{ opacity: 0.50; }}
      .mirror-forest-pulse {{ opacity: 0.80; transform: none; }}
      {dark_reduced}
      {home_fx_reduced}
    }}
  </style>

  <!-- Base theme fill -->
  <rect width="1344" height="756" fill="{base_bg}"/>

  <g transform="translate(0, {y_shift})">
    <!-- 1. Photorealistic Caras Galadhon Matte Painting Base -->
    <image href="data:image/jpeg;base64,{b64_img}" x="0" y="0" width="1344" height="756" preserveAspectRatio="none"{img_filter}/>

    <!-- 2. Atmospheric Screen-Blended Lighting (Mirror Wash, Beams, Mirror Surface) -->
    <g id="screen-atmosphere" style="mix-blend-mode:screen">
{mirror_forest_xml}{atmosphere_mode_fx}
    </g>

    <!-- 3. Screen-Blended Point Lights & Particles (Lanterns, Wisps, Motes, Fireflies) -->
    <g id="screen-lights" style="mix-blend-mode:screen">{lanterns_group}
{wisps_xml}
      <g id="light-motes" opacity="{motes_op}">
      {motes_xml}
      </g>
{fireflies_xml}
    </g>

    <!-- 4. Falling Golden Mallorn Leaves -->
    <g id="mallorn-leaves">
      {leaves_xml}
    </g>
  </g>

  <!-- 5. Surface-specific edge glaze / Home bottom fade -->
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
