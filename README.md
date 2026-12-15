# Project CORE — Official Website

Static one-page website for **Project CORE**, the sci-fi action adventure by Gernot Lepschy (G.L. Studios).
It replaces the former Google Sites page (`sites.google.com/view/project-core`).

Live (after publishing): **https://gl2006.github.io/project-core-site/**

## Highlights

- **Plain HTML / CSS / JS** — no build step, no framework.
- **English + German** language toggle (an explicit click is saved in `localStorage`; otherwise the browser's language list is followed, so changing the browser language later still takes effect).
- **Self-hosted media** — key art, posters, screenshots and trailer thumbnails were pulled from the Microsoft Store, the itch.io page and the previous Google Site, so the site has no image hotlinks.
- **Self-hosted fonts** — Inter and Orbitron (SIL Open Font License), with the hero image and body font preloaded.
- **Privacy-friendly video** — trailers are click-to-play facades; the YouTube (nocookie) player is only loaded after a click, and its accessible title follows the active language.
- **Lightbox gallery** for screenshots and posters (keyboard navigable, focus-trapped, background inert, returns focus on close). Every item is a real link to its full-size image, so Ctrl/Cmd-click and middle-click keep native new-tab behaviour.
- **Visible without JS** — scroll-reveal animation is opt-in via `html.js`, the mobile header falls back to a static wrapped navigation list, and gallery/poster links open the full-size image directly, so content and navigation stay usable if JavaScript is blocked or fails.
- Responsive, accessible (skip link with a focusable main target, visible focus rings, translated ARIA labels, mobile-menu focus handoff/inert background, WCAG AA contrast for buttons/text, reduced-motion support) and SEO-ready (Open Graph/Twitter metadata that follows the active language, JSON-LD `VideoGame`, `robots.txt`, `sitemap.xml`).

## Structure

```
project-core-site/
├── index.html          # single page, all sections
├── styles.css          # design system + layout
├── script.js           # i18n dictionaries + interactions
├── assets/
│   ├── fonts/          # Inter + Orbitron (woff2)
│   └── img/            # key art, posters, screenshots, trailer thumbs, icons
├── tools/
│   └── verify_site.py  # static checks (links, assets, i18n, contrast, ...)
├── robots.txt
├── sitemap.xml
├── .nojekyll
└── README.md
```

## Verification

```bash
python3 tools/verify_site.py
```

Stdlib only (Pillow and Node are used for extra checks when available). It verifies
in-page anchors, asset references, duplicate IDs, image `width`/`height` metadata,
JSON-LD, EN/DE dictionary parity, that the static English fallback text in
`index.html` matches the dictionary, CSS brace balance, the `.js`-gated reveal rule,
WCAG contrast of the main text/background token pairs, `node --check script.js`,
`robots.txt` and `sitemap.xml`. Exit code 0 means everything passed.

## Local preview

```bash
cd project-core-site
python3 -m http.server 8000
# open http://localhost:8000
```

## Deployment

The site is published with **GitHub Pages** from the `main` branch root of
[`GL2006/project-core-site`](https://github.com/GL2006/project-core-site).
Any push to `main` updates the live site — no build step required.

## Updating content

- **Text / translations:** edit the `I18N` object in `script.js`. Elements in `index.html`
  are wired up with `data-i18n="key"` (text), `data-i18n-html="key"` (HTML content) and
  `data-i18n-attr="attr:key;attr2:key2"` (attributes such as `alt` and `aria-label`).
  Keep the static English text in `index.html` in sync with `I18N.en` (it is the no-JS
  fallback; `tools/verify_site.py` fails if they drift apart). Video facades use
  `data-title-i18n="key"` for their translated accessible label / player title.
- **Store links / socials:** search for the URLs in `index.html` (footer links, hero
  buttons, contact section).
- **Colours:** buttons on the blue accent use `--on-accent` (dark navy) instead of white
  to stay above the WCAG AA 4.5:1 contrast threshold — keep that token when changing
  `--accent`.
- **Images:** drop replacements into `assets/img/` using the same file names.

## Sources & credits

- Game, screenshots, key art, posters and logos: © Gernot Lepschy / G.L. Studios.
- Media retrieved from the [Microsoft Store listing](https://www.microsoft.com/store/apps/9NKZWT6JXHT6) and the
  [itch.io page](https://gl2006.itch.io/project-core); trailer previews from the
  [official YouTube channel](https://www.youtube.com/channel/UCeONUDfCebWWo4wY8hXiqIw).
- Fonts: [Inter](https://fonts.google.com/specimen/Inter) & [Orbitron](https://fonts.google.com/specimen/Orbitron), SIL Open Font License.

## Related links

- Portfolio: https://gl2006.github.io/gernot_lepschy_portfolio/
- Microsoft Store: https://www.microsoft.com/store/apps/9NKZWT6JXHT6
- itch.io: https://gl2006.itch.io/project-core
- Playable demo (Unity Play): https://play.unity.com/mg/other/project-core-demo-version

> Tip: to make the store pages point at this new site, update the website/homepage URL in the
> Microsoft Partner Center listing and in the itch.io project settings.
