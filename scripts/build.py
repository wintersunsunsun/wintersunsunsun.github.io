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
              <h4 class="app-name">{name}</h4>
              <span class="app-tag">{tag_both}</span>
              <p class="app-desc">
                {description_both}
              </p>
              <p class="app-privacy"><a class="privacy-link" href="{privacy}">{privacy_label}</a></p>
              <div class="app-actions">
                <a class="button" href="{url}" target="_blank" rel="noopener noreferrer">{play_label}</a>
              </div>
            </div>
          </article>"""

SECTION = """      <section class="app-section" aria-labelledby="{id}-title">
        <h3 class="section-title" id="{id}-title">{title}</h3>
        <div class="apps">
{cards}
        </div>
      </section>"""


def both(zh, en):
    """Both languages in the markup; CSS shows the active one."""
    return f'<span lang="zh-Hant">{zh}</span><span lang="en">{en}</span>'


def card(app):
    values = {k: html.escape(v) for k, v in app.items()}
    if not (ROOT / app["privacy"]).is_file():
        raise SystemExit(f"privacy page {app['privacy']} not found")
    return CARD.format(
        url=PLAY_URL + values["package"],
        tag_both=both(values["tagZh"], values["tag"]),
        description_both=both(values["descriptionZh"], values["description"]),
        play_label=both("前往 Google Play", "View on Google Play"),
        privacy_label=both("隱私權政策", "Privacy Policy"),
        **values)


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
        SECTION.format(id=s["id"], title=both(html.escape(s["titleZh"]), html.escape(s["title"])),
                       cards="\n\n".join(card(a) for a in s["apps"]))
        for s in sections))
    page = set_meta(page, "description", f"Leo Chen (Bamboo Grove Studio) — freelance app and web system developer. 承接 App 與網頁系統開發。Apps: {listed}.")
    page = set_meta(page, "keywords", ", ".join(["Leo Chen", "Bamboo Grove Studio", "Android developer", "web developer", "freelance", "App 接案", "系統開發", *names]))
    page = set_meta(page, "og:description", f"App 與網頁系統接案、作品展示 · Freelance app and web system development. {listed}.")
    path.write_text(page, encoding="utf-8")
    print(f"index.html updated with {len(apps)} apps")


if __name__ == "__main__":
    main()
