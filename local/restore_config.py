#!/usr/bin/env python3
"""把 backup/config.json 中的频道、推送规则、数据源配置恢复到 freebie-radar 实例。
用法:
  RADAR_URL=http://127.0.0.1:33334 ADMIN_TOKEN=xxx python3 restore_config.py
"""
import json, os, sys, urllib.request, urllib.error

BASE = os.environ.get("RADAR_URL", "http://127.0.0.1:33334").rstrip("/")
TOKEN = os.environ.get("ADMIN_TOKEN", "")
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backup", "config.json")
HDR = {"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"}

def req(method, path, body=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, headers=HDR, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            txt = resp.read().decode()
            return resp.status, (json.loads(txt) if txt else {})
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()

def main():
    if not TOKEN:
        print("请设置 ADMIN_TOKEN 环境变量", file=sys.stderr)
        return 1
    cfg = json.load(open(CONFIG_PATH, encoding="utf-8"))

    # 1) 频道
    st, tax = req("GET", "/api/taxonomy")
    if st != 200:
        print("读取 taxonomy 失败", st, tax, file=sys.stderr); return 1
    st, res = req("PUT", "/api/channels", {"version": tax.get("channelsVersion"), "channels": cfg["channels"]})
    print("channels:", st, "ok" if st == 200 else res)

    # 2) 推送设置
    st, res = req("PATCH", "/api/push", cfg["push"])
    print("push:", st, "routes=" + str(len(cfg["push"].get("routes", []))) if st == 200 else res)

    # 3) 数据源
    st, cur = req("GET", "/api/sources")
    existing = {s["id"]: s for s in cur.get("sources", [])} if st == 200 else {}
    created = {}
    for s in cfg["sources"]:
        sid = s["id"]
        if sid in existing:
            target = sid
        else:
            # 自定义源：按原配置创建（内置源应已存在）
            c = s.get("config") or {}
            feeds = c.get("feeds") or []
            url = (feeds[0].get("url") if feeds else "") or ""
            if not url:
                print("skip missing custom source (no url):", sid); continue
            body = {"name": s["name"], "url": url,
                    "kindHint": c.get("kindHint"), "categoryHint": c.get("categoryHint"),
                    "fixedCategory": c.get("fixedCategory")}
            st, res = req("POST", "/api/sources", body)
            if st != 200:
                print("create failed", sid, st, res); continue
            target = res.get("id")
            created[target] = True
        patch = {"enabled": bool(s.get("enabled"))}
        if s.get("interval_sec"):
            patch["interval_sec"] = s["interval_sec"]
        if s.get("config") is not None:
            patch["config"] = s["config"]
        st, res = req("PATCH", "/api/sources/" + target, patch)
        if st != 200:
            print("patch failed", target, st, res)
    print("sources restored:", len(cfg["sources"]), "created:", len(created))
    return 0

if __name__ == "__main__":
    sys.exit(main())
