#!/usr/bin/env python3
"""Regenerate the app list in index.html from apps.json.

Usage: python3 scripts/build.py
Edit apps.json, never the content between BUILD markers in index.html.
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLAY_URL = "https://play.google.com/store/apps/details?id="

CARD = """          <article class="app-card">
            <div class="icon-wrap">
              <div class="app-icon" style="background: {iconBackground}"><img src="{icon}" alt="{name} Icon"></div>
            </div>
            <div class="app-body">
              <h3 class="app-name">{name}</h3>
              <span class="app-tag">{tag}</span>
              <p class="app-desc">
                {description}
              </p>
              <a class="app-link" href="{url}" target="_blank" rel="noopener noreferrer">View on Google Play</a>
            </div>
          </article>"""

SECTION = """      <section class="app-section" aria-labelledby="{id}-title">
        <h2 class="section-title" id="{id}-title">{title}</h2>
        <div class="apps">
{cards}
        </div>
      </section>"""


def card(app):
    values = {k: html.escape(v) for k, v in app.items()}
    return CARD.format(url=PLAY_URL + values["package"], **values)


def item_list(apps):
    elements = []
    for position, app in enumerate(apps, 1):
        item = {"@type": app["schemaType"], "name": app["name"]}
        if app["schemaType"] == "VideoGame":
            item["gamePlatform"] = "Android"
        else:
            item["applicationCategory"] = app["applicationCategory"]
            item["operatingSystem"] = "Android"
        item["url"] = PLAY_URL + app["package"]
        elements.append({"@type": "ListItem", "position": position, "item": item})
    data = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Bamboo Grove Studio Apps",
        "itemListElement": elements,
    }
    body = json.dumps(data, indent=2, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">\n{body}\n</script>'


def fill(page, marker, content):
    pattern = rf"(<!-- BUILD:{marker} -->\n).*?([ \t]*<!-- /BUILD:{marker} -->)"
    page, count = re.subn(pattern, lambda m: m[1] + content + "\n" + m[2], page, flags=re.S)
    if count != 1:
        raise SystemExit(f"marker BUILD:{marker} not found in index.html")
    return page


def set_meta(page, key, value):
    pattern = rf'(<meta (?:name|property)="{key}" content=")[^"]*(")'
    page, count = re.subn(pattern, lambda m: m[1] + html.escape(value) + m[2], page)
    if count != 1:
        raise SystemExit(f"meta {key} not found in index.html")
    return page


def main():
    sections = json.loads((ROOT / "apps.json").read_text(encoding="utf-8"))["sections"]
    apps = [app for section in sections for app in section["apps"]]
    names = [app["name"] for app in apps]
    listed = ", ".join(names[:-1]) + ", and " + names[-1]

    path = ROOT / "index.html"
    page = path.read_text(encoding="utf-8")
    page = fill(page, "itemlist", item_list(apps))
    page = fill(page, "apps", "\n\n".join(
        SECTION.format(id=s["id"], title=html.escape(s["title"]),
                       cards="\n\n".join(card(a) for a in s["apps"]))
        for s in sections))
    page = set_meta(page, "description", f"Bamboo Grove Studio develops lightweight Android apps and games, including {listed}.")
    page = set_meta(page, "keywords", ", ".join(["Bamboo Grove Studio", "Android apps", *names]))
    page = set_meta(page, "og:description", f"A showcase of lightweight Android apps and games: {listed}.")
    path.write_text(page, encoding="utf-8")
    print(f"index.html updated with {len(apps)} apps")


if __name__ == "__main__":
    main()
