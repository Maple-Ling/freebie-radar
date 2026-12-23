#!/usr/bin/env python3
# GitHub Trending：抓取榜单顺序生成排名标签，并把英文简介翻译成中文写回 items.summary
import sqlite3, urllib.request, urllib.parse, re, json, sys, time, html
import xml.etree.ElementTree as ET

DB = "/vol1/1000/docker/freebie-radar/data/radar.db"
PROXY = "http://192.168.1.34:7890"
CJK = re.compile(r"[\u4e00-\u9fff]")
FEEDS = [
    ("daily", "日榜", "https://rsshub.rssforever.com/github/trending/daily/any"),
    ("weekly", "周榜", "https://rsshub.rssforever.com/github/trending/weekly/any"),
    ("monthly", "月榜", "https://rsshub.rssforever.com/github/trending/monthly/any"),
]
# 各榜只保留前 N 名
KEEP_LIMITS = {"daily": 3, "weekly": 5, "monthly": 10}

def opener():
    return urllib.request.build_opener(urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))

def fetch(url):
    last = None
    for _ in range(3):
        try:
            return opener().open(url, timeout=30).read().decode("utf-8", errors="ignore")
        except Exception as e:
            last = e
            time.sleep(2)
    raise last

def translate(text):
    url = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=zh-CN&dt=t&q=" + urllib.parse.quote(text)
    d = json.loads(fetch(url))
    return "".join(seg[0] for seg in d[0] if seg and seg[0])

def strip_html(s):
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    return re.sub(r"\n{2,}", "\n", s).strip()

def parse_feed(url):
    """返回 {repo_url: (rank, desc_en, lang, stars, forks)}"""
    xml = fetch(url)
    root = ET.fromstring(xml)
    out = {}
    for idx, item in enumerate(root.iter("item"), 1):
        link = (item.findtext("link") or "").strip()
        title = (item.findtext("title") or "").strip()
        desc_raw = item.findtext("description") or ""
        text = strip_html(desc_raw)
        m = re.search(r"Language:\s*(\S+)\s+Stars:\s*(\d+)\s+Forks:\s*(\d+)", text)
        lang, stars, forks = (m.group(1), m.group(2), m.group(3)) if m else ("", "", "")
        desc = text[:m.start()].strip() if m else text
        desc = re.sub(r"\s+", " ", desc).strip()
        if link:
            out[link] = (idx, desc, lang, stars, forks)
        elif title:
            out["https://github.com/" + title] = (idx, desc, lang, stars, forks)
    return out

def main():
    ranks = {}
    meta = {}
    failed = set()
    for key, label, url in FEEDS:
        try:
            data = parse_feed(url)
        except Exception as e:
            print("feed failed", key, e, file=sys.stderr)
            failed.add(key)
            continue
        for link, (rank, desc, lang, stars, forks) in data.items():
            ranks.setdefault(link, {})[key] = (rank, label)
            meta[link] = (desc, lang, stars, forks)
    if not ranks:
        print("no ranks fetched", file=sys.stderr)
        return 1
    # 只保留每个榜的前 N 名
    for link in list(ranks.keys()):
        ranks[link] = {k: v for k, v in ranks[link].items() if v[0] <= KEEP_LIMITS.get(k, 999)}
        if not ranks[link]:
            del ranks[link]

    conn = sqlite3.connect(DB, timeout=30)
    conn.execute("PRAGMA busy_timeout=30000")
    rows = conn.execute(
        "SELECT id, url, summary FROM items WHERE source_id='rss-github-trending' AND url IS NOT NULL"
    ).fetchall()
    updated = 0
    deleted = 0
    for item_id, url, summary in rows:
        if url not in ranks:
            # 只有所有榜单都抓取成功时才删除掉榜条目，避免某榜超时误删
            if not failed:
                conn.execute("DELETE FROM items WHERE id=?", (item_id,))
                deleted += 1
            continue
        summary = summary or ""
        # 去掉旧排名前缀和元信息，保留已翻译的中文描述
        core = re.sub(r"^📈[^｜]*｜\s*", "", summary)
        core = re.split(r"\s*｜\s*语言：", core)[0].strip()
        core = re.split(r"\s*｜\s*Stars ", core)[0].strip()
        if CJK.search(core):
            zh = core
        else:
            desc, lang, stars, forks = meta.get(url, ("", "", "", ""))
            try:
                zh = translate(desc).strip() if desc else ""
            except Exception as e:
                print("translate failed", item_id, e, file=sys.stderr)
                zh = ""
            time.sleep(0.2)
        if not zh and summary:
            zh = core
        rank_parts = []
        for key, label, _ in FEEDS:
            if key in ranks[url]:
                rank_parts.append(f"{label} #{ranks[url][key][0]}")
        prefix = ("📈 " + " · ".join(rank_parts) + " ｜ ") if rank_parts else ""
        desc, lang, stars, forks = meta.get(url, ("", "", "", ""))
        info = []
        if lang: info.append(f"语言：{lang}")
        if stars: info.append(f"Stars {stars}")
        if forks: info.append(f"Forks {forks}")
        new_summary = prefix + zh + ((" ｜ " + " · ".join(info)) if info else "")
        if new_summary != summary:
            conn.execute("UPDATE items SET summary=? WHERE id=?", (new_summary, item_id))
            updated += 1
    conn.commit()
    conn.close()
    print("updated:", updated, "deleted:", deleted)

if __name__ == "__main__":
    sys.exit(main())
