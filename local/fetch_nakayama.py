#!/usr/bin/env python3
# 抓取 nakayama.us.ci/data.json 并生成 RSS 供 freebie-radar 采集
import json, urllib.request, html, os, sys, time
from datetime import datetime
from email.utils import format_datetime

SRC = "https://nakayama.us.ci/data.json"
PROXY = "http://192.168.1.34:7890"
OUT_DIR = "/vol1/1000/docker/freebie-radar/local-feeds"
OUT = os.path.join(OUT_DIR, "nakayama.xml")

def fetch():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))
    req = urllib.request.Request(SRC, headers={"User-Agent": "Mozilla/5.0"})
    return json.loads(opener.open(req, timeout=25).read().decode("utf-8"))

def esc(s):
    return html.escape(str(s or ""), quote=True)

def main():
    d = fetch()
    deals = d.get("deals", [])
    updated = d.get("updated") or datetime.now().strftime("%Y-%m-%d")
    try:
        dt = datetime.strptime(updated, "%Y-%m-%d").replace(hour=8)
    except Exception:
        dt = datetime.now()
    pub = format_datetime(dt)
    items = []
    for x in deals:
        name = x.get("name") or ""
        benefit = x.get("benefit") or ""
        title = f"{name} · {benefit}".strip(" ·")
        link = x.get("url") or ""
        if not title or not link:
            continue
        desc_parts = [x.get("cat") or "", benefit, x.get("desc") or ""]
        tags = x.get("tags") or []
        if tags:
            desc_parts.append("标签：" + "、".join(tags))
        if x.get("date"):
            desc_parts.append("更新：" + x["date"])
        desc = "\n".join(p for p in desc_parts if p)
        item_date = x.get("date") or updated
        try:
            idt = datetime.strptime(item_date, "%Y-%m-%d").replace(hour=8)
            ipub = format_datetime(idt)
        except Exception:
            ipub = pub
        items.append(
            "    <item>\n"
            f"      <title>{esc(title)}</title>\n"
            f"      <link>{esc(link)}</link>\n"
            f"      <guid isPermaLink=\"true\">{esc(link)}</guid>\n"
            f"      <description>{esc(desc)}</description>\n"
            f"      <pubDate>{esc(ipub)}</pubDate>\n"
            "    </item>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        "    <title>薅羊毛情报站 · Nakayama</title>\n"
        "    <link>https://nakayama.us.ci/</link>\n"
        "    <description>免费模型/视频/机器/域名/流量 每日更新</description>\n"
        f"    <lastBuildDate>{esc(pub)}</lastBuildDate>\n"
        + "\n".join(items) + "\n"
        "  </channel>\n"
        "</rss>\n"
    )
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(xml)
    os.replace(tmp, OUT)
    print("generated", len(items), "items ->", OUT)

if __name__ == "__main__":
    sys.exit(main())
