"""
StreamPulse Static Bundle Builder.

Compacts `static/catalog_data.js` (removing redundant duplicated offer arrays while
preserving all exact JustWatch direct links, scores, and category mappings) and embeds
CSS, catalog data, and JS into the self-contained `index.html` for GitHub Pages and local use.
"""

from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"
CATALOG_JS_PATH = STATIC_DIR / "catalog_data.js"
STYLES_PATH = STATIC_DIR / "styles.css"
APP_JS_PATH = STATIC_DIR / "app.js"
INDEX_PATH = ROOT / "index.html"
STATIC_INDEX_PATH = STATIC_DIR / "index.html"

PREFIX = "window.STREAMPULSE_STATIC_DATA = "


def compact_catalog_data(raw_js: str) -> str:
    """Strip redundant offer duplicates and unused fields from catalog_data.js."""
    if not raw_js.startswith(PREFIX):
        raise ValueError("static/catalog_data.js does not start with expected assignment.")
    data = json.loads(raw_js[len(PREFIX) :].rstrip().rstrip(";"))

    compact_catalog: dict[str, list[dict]] = {}
    for cc, items in (data.get("catalog") or {}).items():
        compact_items = []
        for it in items:
            all_offers = (it.get("offers") or {}).get("all") or []
            compact_offers = [
                {
                    "providerId": o.get("providerId"),
                    "providerName": o.get("providerName"),
                    "providerShortName": o.get("providerShortName"),
                    "icon": o.get("icon"),
                    "monetizationType": o.get("monetizationType"),
                    "category": o.get("category"),
                    "quality": o.get("quality"),
                    "url": o.get("url"),
                }
                for o in all_offers
                if o.get("url")
            ]
            compact_items.append(
                {
                    "id": it.get("id"),
                    "tmdbId": it.get("tmdbId"),
                    "mediaType": it.get("mediaType"),
                    "imdbScore": it.get("imdbScore"),
                    "genreCodes": it.get("genreCodes") or [],
                    "offers": {"all": compact_offers},
                }
            )
        compact_catalog[cc] = compact_items

    compact_payload = {
        "countries": data.get("countries") or [],
        "categories": data.get("categories") or [],
        "providers": data.get("providers") or {},
        "catalog": compact_catalog,
    }
    return PREFIX + json.dumps(compact_payload, separators=(",", ":"), ensure_ascii=False) + ";\n"


def build() -> None:
    orig_cat_js = CATALOG_JS_PATH.read_text(encoding="utf-8")
    compact_cat_js = compact_catalog_data(orig_cat_js)
    CATALOG_JS_PATH.write_text(compact_cat_js, encoding="utf-8")

    css = STYLES_PATH.read_text(encoding="utf-8")
    app_js = APP_JS_PATH.read_text(encoding="utf-8")
    html = INDEX_PATH.read_text(encoding="utf-8").replace("\r\n", "\n")

    html, c_style = re.subn(
        r'<style id="embedded-styles">.*?</style>',
        lambda _m: f'<style id="embedded-styles">\n{css}\n</style>',
        html,
        count=1,
        flags=re.DOTALL,
    )
    html, c_cat = re.subn(
        r'<script id="embedded-catalog-data">.*?</script>',
        lambda _m: f'<script id="embedded-catalog-data">\n{compact_cat_js}\n</script>',
        html,
        count=1,
        flags=re.DOTALL,
    )
    html, c_app = re.subn(
        r'<script id="embedded-app-js">.*?</script>',
        lambda _m: f'<script id="embedded-app-js">\n{app_js}\n</script>',
        html,
        count=1,
        flags=re.DOTALL,
    )
    if (c_style, c_cat, c_app) != (1, 1, 1):
        raise RuntimeError(f"Expected 1 replacement each, got style={c_style}, catalog={c_cat}, app={c_app}")

    INDEX_PATH.write_text(html, encoding="utf-8")
    STATIC_INDEX_PATH.write_text(html, encoding="utf-8")
    print(f"catalog_data.js: {len(orig_cat_js):,} -> {len(compact_cat_js):,} bytes")
    print(f"index.html:      {len(html):,} bytes")


if __name__ == "__main__":
    build()
