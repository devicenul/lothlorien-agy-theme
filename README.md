# Lothlórien (Caras Galadhon)

A paired **Light & Dark** Antigravity UI theme set in the Golden Wood of Lothlórien — sunlit silver-barked *mallorn* trees and honey-gold leaves by day, midnight blue-indigo boughs lit by ethereal elven star-lanterns and the Mirror of Galadriel by night.

| Light Mode | Dark Mode |
| :---: | :---: |
| ![Lothlórien — Light](docs/preview-light.jpg) | ![Lothlórien — Dark](docs/preview-dark.jpg) |

*Static previews — inside Antigravity, golden mallorn leaves drift through slanted sunbeams by day, and after dusk star-lanterns twinkle across the high flets while the Mirror of Galadriel shimmers in the glade below.*

## What's Inside

- **Light Mode (`lothlorien-light`)** — Sunlit parchment-gold (`#efeae0`), deep woodland ink (`#1e2119`), burnished mallorn-gold primary (`#7c580e`), silver-sage accents (`#28603f`), and clear stream-blue links (`#175478`).
  - Dappled golden sunbeams slanting down through the *mallorn* canopy.
  - Slow-falling golden *mallorn* leaves drifting gently through the forest mist.
- **Dark Mode (`lothlorien-dark`)** — Iconic *Fellowship* midnight blue-indigo (`#0b111c`), starlight-silver text (`#e5ebf5`), pale elven-gold primary (`#ebd07a`), ethereal cyan-blue links (`#84c8eb`), and silver-sage success accents (`#78d1a0`).
  - Dozens of cool silver-white and pale-gold **elven star-lanterns** twinkling asynchronously high up in the *mallorn* branches and tree-platforms (*flets*).
  - **The Mirror of Galadriel:** Subtle silver-blue ethereal light shimmering softly from the carved stone basin in the glade below, paired with drifting forest light motes.

All color pairs pass WCAG 2.1 contrast checks automatically, all four SVGs stay under `400 KiB` (zero JS), and `@media (prefers-reduced-motion: reduce)` pauses every animation cleanly.

## How to Install

### Option 1: From a Release Zip (Easiest)

1. Download `lothlorien-theme.zip` from the [Releases](https://github.com/devicenul/lothlorien-agy-theme/releases) page — or install all nine realms at once with the [Middle-earth Theme Bundle (`devicenul/lotr-agy-theme`)](https://github.com/devicenul/lotr-agy-theme).
2. Unzip it into your Antigravity plugins folder so you end up with:
   ```text
   ~/.gemini/config/plugins/lothlorien/
     plugin.json
     README.md
     themes/
       lothlorien-light.json
       lothlorien-dark.json
     assets/
       lothlorien-light-home.svg
       lothlorien-light-chat.svg
       lothlorien-dark-home.svg
       lothlorien-dark-chat.svg
   ```

### Option 2: Straight from This Repo

```bash
git clone https://github.com/devicenul/lothlorien-agy-theme.git
mkdir -p ~/.gemini/config/plugins/lothlorien
cp -r lothlorien-agy-theme/{plugin.json,README.md,themes,assets} ~/.gemini/config/plugins/lothlorien/
```

## Applying & Reverting

- **Apply:** Open **Plugins** in Antigravity, enable **Lothlórien**, and click **Apply** on the theme card (or select **Lothlórien** under **Settings > Appearance > Preset**). Open **New chat** (Home) or any conversation to preview both Light and Dark scenes.
- **Revert:** Switch back to `Default` under **Settings > Appearance > Preset**, or disable/delete `~/.gemini/config/plugins/lothlorien/`.

## Tweaking & Rebuilding

Built deterministically with stdlib Python 3:

```bash
python3 -B tools/generate.py
```

Regenerates both theme JSONs and all four animated SVGs while enforcing WCAG contrast, XML well-formedness, and the `<= 400 KiB` SVG budget (identical to [CI](.github/workflows/build.yml)).
