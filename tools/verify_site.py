#!/usr/bin/env python3
"""Static verification for the Project CORE site (stdlib only; PIL/node optional).

Run from anywhere:
    python3 tools/verify_site.py

Checks HTML structure, every internal anchor and asset reference, i18n key
parity (EN/DE) and fallback-text sync, CSS sanity + WCAG contrast of the main
text/background token pairs, JS syntax (if node is available) and the
width/height attributes of every <img> (if Pillow is available).
Exit code 0 = all checks passed.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from html import unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAILS = []
PASSES = 0


def check(cond, name, detail=""):
    global PASSES
    if cond:
        PASSES += 1
        print("PASS", name)
    else:
        FAILS.append(name + (": " + str(detail) if detail else ""))
        print("FAIL", name, ("-- " + str(detail)) if detail else "")
    return bool(cond)


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
        return fh.read()


def js_string(raw):
    """Decode a JS single-quoted string literal body."""
    def repl(m):
        esc = m.group(1)
        if esc[0] == "u":
            return chr(int(esc[1:], 16))
        return {"n": "\n", "t": "\t", "r": "\r"}.get(esc, esc)
    return re.sub(r"\\(u[0-9a-fA-F]{4}|.)", repl, raw)


def parse_i18n(js):
    en_block = js[js.index("en: {"):js.index("de: {")]
    de_block = js[js.index("de: {"):js.index("var DEFAULT_LANG")]
    pattern = re.compile(r"'([A-Za-z0-9_.]+)':\s*'((?:[^'\\]|\\.)*)'")

    def parse(block):
        return {m.group(1): js_string(m.group(2)) for m in pattern.finditer(block)}
    return parse(en_block), parse(de_block)


def luminance(hex_color):
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def main():
    html = read("index.html")
    css = read("styles.css")
    js = read("script.js")

    # ---------- Files ----------
    for f in ("index.html", "styles.css", "script.js", "robots.txt", "sitemap.xml", "README.md"):
        check(os.path.isfile(os.path.join(ROOT, f)), "file exists: " + f)

    # ---------- HTML ----------
    ids = re.findall(r'\bid="([^"]+)"', html)
    dups = sorted({i for i in ids if ids.count(i) > 1})
    check(not dups, "no duplicate element ids", dups)

    anchors = set(re.findall(r'href="#([^"]+)"', html))
    check(anchors <= set(ids), "all in-page anchor targets exist", sorted(anchors - set(ids)))
    check("main" in ids and "top" in ids, "skip-link targets #main and brand targets #top")

    refs = set(re.findall(r'(?:src|href)="(assets/[^"]+)"', html))
    refs |= set(re.findall(r"url\('(assets/[^']+)'\)", css))
    missing = sorted(r for r in refs if not os.path.exists(os.path.join(ROOT, r)))
    check(not missing, "all referenced assets exist (%d refs)" % len(refs), missing)

    empty_src = re.findall(r'<img\b[^>]*\bsrc=""[^>]*>', html)
    check(not empty_src, "no <img> with empty src", empty_src)

    check('<main id="main" tabindex="-1">' in html,
          "skip-link target #main is programmatically focusable")

    lightbox_links = re.findall(
        r'<a class="(?:gallery|poster)-item lightbox-item[^"]*" href="([^"]+)">\s*'
        r'<img src="([^"]+)"', html)
    check(len(lightbox_links) == 13 and all(href == src for href, src in lightbox_links),
          "all 13 gallery/poster items are real links to their full-size image",
          len(lightbox_links))
    check(not re.search(r'<button class="(?:gallery|poster)-item', html),
          "no JS-only gallery/poster buttons remain")

    h1s = re.findall(r"<h1\b", html)
    check(len(h1s) == 1, "exactly one <h1>", len(h1s))

    figures = re.findall(r"<figure\b.*?</figure>", html, re.S)
    over = [f[:40] for f in figures if f.count("<figcaption") > 1]
    check(not over, "at most one <figcaption> per <figure>", over)

    blank = [m.group(0) for m in re.finditer(r'<a\b[^>]*target="_blank"[^>]*>', html)
             if "noopener" not in (re.search(r'rel="([^"]*)"', m.group(0)) or [""])[0]]
    check(not blank, 'every target="_blank" link has rel="noopener"', len(blank))

    ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    try:
        data = json.loads(ld.group(1))
        ok_ld = data.get("@type") == "VideoGame" and data.get("name") == "Project CORE"
        check(ok_ld, "JSON-LD parses and describes the VideoGame")
        for shot in data.get("screenshot", []):
            rel = shot.replace("https://gl2006.github.io/project-core-site/", "")
            if not os.path.exists(os.path.join(ROOT, rel)):
                check(False, "JSON-LD screenshot exists: " + rel)
    except Exception as exc:  # noqa: BLE001
        check(False, "JSON-LD parses", exc)

    check('<meta name="color-scheme" content="dark">' in html, "meta color-scheme present")
    check('rel="preload" as="image" href="assets/img/hero-banner.jpg"' in html, "hero image preloaded")
    check(re.search(r'class="[^"]*\breveal\b', html) is not None
          and "documentElement.classList.add('js')" in html,
          "JS-opt-in class is set by the inline head script")

    # ---------- i18n ----------
    en, de = parse_i18n(js)
    check(len(en) > 90, "EN dictionary parsed (%d keys)" % len(en))
    check(set(en) == set(de), "EN/DE key sets identical", sorted(set(en) ^ set(de)))
    check(all(v.strip() for v in en.values()) and all(v.strip() for v in de.values()),
          "no empty translation values")
    fake = [k for k, v in en.items() if v == k or v.startswith("TODO")]
    check(not fake, "no placeholder translations", fake)

    used = set()
    bad_attr = []
    for m in re.finditer(r'data-i18n-attr="([^"]+)"', html):
        for pair in m.group(1).split(";"):
            parts = pair.split(":")
            if len(parts) != 2 or not parts[1].strip():
                bad_attr.append(pair)
            else:
                used.add(parts[1].strip())
    check(not bad_attr, "data-i18n-attr entries are well-formed", bad_attr)
    used |= set(re.findall(r'data-i18n(?:-html)?="([^"]+)"', html))
    missing_keys = sorted(used - set(en))
    check(not missing_keys, "all HTML i18n keys exist in both languages", missing_keys)

    # Static fallback text must match the EN dictionary so the page does not
    # shift wording when script.js applies the translation.
    import datetime
    year = str(datetime.date.today().year)
    mismatches = []
    for m in re.finditer(r'<([a-z0-9]+)\b[^>]*\bdata-i18n="([^"]+)"[^>]*>(.*?)</\1>', html, re.S):
        key, inner = m.group(2), m.group(3)
        text = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", inner))).strip()
        expected = re.sub(r"\s+", " ", en.get(key, "").replace("{year}", year)).strip()
        if key in en and expected != text:
            mismatches.append(key)
    check(not mismatches, "static EN fallback text matches the dictionary", mismatches)

    for m in re.finditer(r'class="video-facade[^"]*"[^>]*data-title-i18n="([^"]+)"', html):
        if m.group(1) not in en:
            check(False, "video facade data-title-i18n key exists: " + m.group(1))
    facades = re.findall(r'class="video-facade', html)
    keyed = re.findall(r'data-title-i18n="', html)
    check(len(facades) == len(keyed) == 3, "all three video facades carry a translated title key", (len(facades), len(keyed)))

    check("data-caption-key" not in html, "no dead data-caption-key attributes")

    # Head metadata keeps its static EN fallback in step with the dictionary,
    # and the language switch updates the social cards too.
    for meta_re, key, label in (
        (r'<meta name="description" content="([^"]*)"', 'meta.description', 'meta description'),
        (r'<meta property="og:title" content="([^"]*)"', 'meta.ogTitle', 'og:title'),
        (r'<meta name="twitter:title" content="([^"]*)"', 'meta.ogTitle', 'twitter:title'),
        (r'<meta property="og:description" content="([^"]*)"', 'meta.ogDescription', 'og:description'),
        (r'<meta name="twitter:description" content="([^"]*)"', 'meta.ogDescription', 'twitter:description'),
        (r'<meta property="og:locale" content="([^"]*)"', 'meta.locale', 'og:locale'),
        (r'<meta property="og:locale:alternate" content="([^"]*)"', 'meta.altLocale', 'og:locale:alternate'),
    ):
        m = re.search(meta_re, html)
        check(m is not None and unescape(m.group(1)) == en.get(key),
              "static %s matches EN dictionary" % label, m and m.group(1))
    for selector in ('meta[property="og:title"]', 'meta[name="twitter:title"]',
                     'meta[property="og:description"]', 'meta[name="twitter:description"]',
                     'meta[property="og:locale"]', 'meta[property="og:locale:alternate"]'):
        check(selector in js, "applyLanguage updates %s" % selector)

    # ---------- CSS ----------
    check(css.count("{") == css.count("}"), "CSS braces balanced", (css.count("{"), css.count("}")))
    check("color-scheme: dark" in css, "CSS color-scheme dark")
    unscoped = re.search(r"(?m)^\s*\.reveal\s*\{[^}]*opacity:\s*0", css)
    check(not unscoped, ".reveal is only hidden once JS opted in (.js)")
    check(re.search(r"\.js\s+\.reveal\s*\{[^}]*opacity:\s*0", css) is not None, ".js .reveal initial hidden state exists")
    check(re.search(r"\.js\s+\.reveal\s*\{[^}]*opacity:\s*1", css) is not None,
          "reduced-motion override keeps .reveal visible")
    check(re.search(r"\.gallery-item:focus-visible,\s*\.poster-item:focus-visible\s*\{[^}]*outline:\s*2px solid", css) is not None,
          "gallery/poster items restore a visible focus outline after all: unset")
    check(re.search(r"html:not\(\.js\)\s+\.site-nav\s*\{[^}]*visibility:\s*visible", css) is not None,
          "mobile navigation is usable with JavaScript disabled")

    root_block = css[css.index(":root"):css.index("}", css.index(":root"))]
    tokens = dict(re.findall(r"--([a-z-]+):\s*(#[0-9a-fA-F]{3,6})", root_block))
    pairs = [
        ("on-accent on accent", tokens.get("on-accent"), tokens.get("accent")),
        ("on-accent on accent-hover", tokens.get("on-accent"), tokens.get("accent-hover")),
        ("muted on bg", tokens.get("muted"), tokens.get("bg")),
        ("muted on bg-alt", tokens.get("muted"), tokens.get("bg-alt")),
        ("muted on surface", tokens.get("muted"), tokens.get("surface")),
        ("accent on bg", tokens.get("accent"), tokens.get("bg")),
        ("accent on bg-alt", tokens.get("accent"), tokens.get("bg-alt")),
        ("text on bg", tokens.get("text"), tokens.get("bg")),
    ]
    for label, fg, bg in pairs:
        if not fg or not bg:
            check(False, "contrast pair defined: " + label)
            continue
        ratio = contrast(fg, bg)
        check(ratio >= 4.5, "contrast >= 4.5:1: %s (%.2f)" % (label, ratio), (fg, bg))

    # ---------- JS ----------
    node = shutil.which("node")
    if node:
        res = subprocess.run([node, "--check", os.path.join(ROOT, "script.js")],
                             capture_output=True, text=True)
        check(res.returncode == 0, "script.js passes node --check", res.stderr.strip()[:200])
    else:
        print("SKIP node --check (node not installed)")

    check("applyLanguage(detectLang(), false)" in js, "auto-detected language is not persisted")
    check(re.search(r"applyLanguage\(btn\.getAttribute\('data-lang'\), true\)", js) is not None,
          "explicit language click persists the choice")
    check("hasLang(stored)" in js and "Object.prototype.hasOwnProperty.call(I18N, lang)" in js,
          "language lookup is prototype-safe")
    check("replace(/\\{year\\}/g" in js, "footer year placeholder replaced globally")

    check("setInert(navBackground, open)" in js and "setInert(lightboxBackground, true)" in js
          and "setInert(lightboxBackground, false)" in js,
          "mobile menu and lightbox take the background out of the tab order")
    check("if (open) focusNavLink();" in js,
          "opening the mobile menu moves focus into the navigation")
    check("event.metaKey || event.ctrlKey || event.shiftKey || event.altKey" in js
          and "event.preventDefault();" in js,
          "lightbox links keep modified-click/new-tab behaviour")

    # ---------- robots / sitemap ----------
    robots = read("robots.txt")
    check("Sitemap: https://gl2006.github.io/project-core-site/sitemap.xml" in robots, "robots.txt references the sitemap")
    try:
        tree = ET.fromstring(read("sitemap.xml"))
        locs = [el.text for el in tree.iter() if el.tag.endswith("loc")]
        check(locs == ["https://gl2006.github.io/project-core-site/"], "sitemap.xml has the canonical URL", locs)
    except Exception as exc:  # noqa: BLE001
        check(False, "sitemap.xml is well-formed XML", exc)

    # ---------- Image dimensions (optional PIL) ----------
    try:
        from PIL import Image  # type: ignore
    except Exception:  # noqa: BLE001
        print("SKIP image dimension check (Pillow not installed)")
        Image = None
    if Image is not None:
        bad_dims = []
        for tag in re.findall(r"<img\b[^>]*>", html):
            src = re.search(r'\bsrc="([^"]+)"', tag)
            if not src or not src.group(1).startswith("assets/"):
                continue
            w = re.search(r'\bwidth="(\d+)"', tag)
            h = re.search(r'\bheight="(\d+)"', tag)
            with Image.open(os.path.join(ROOT, src.group(1))) as im:
                if not w or not h or (int(w.group(1)), int(h.group(1))) != im.size:
                    bad_dims.append((src.group(1), (w and w.group(1), h and h.group(1)), im.size))
        check(not bad_dims, "img width/height attributes match real images", bad_dims)

    print("\n%d passed, %d failed" % (PASSES, len(FAILS)))
    if FAILS:
        print("FAILURES:")
        for f in FAILS:
            print(" -", f)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
