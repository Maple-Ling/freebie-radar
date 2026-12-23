#!/usr/bin/env python3
# 每日热词推送：读取本地 freebie-radar /api/hot，格式化后通过 Telegram Bot 发送
import json, urllib.request, os, re, sys

ENV_FILE = "/vol1/1000/docker/freebie-radar/.env"
API_URL = "http://127.0.0.1:33334/api/hot?hours=24"

def read_env(path):
    env = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return env

env = read_env(ENV_FILE)
TOKEN = env.get("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = env.get("TELEGRAM_CHAT_ID", "")
PROXY = env.get("TELEGRAM_PROXY", "")

def get_json(url):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return json.load(opener.open(url, timeout=15))

def send_telegram(text):
    data = json.dumps({"chat_id": CHAT_ID, "text": text, "disable_web_page_preview": True}).encode()
    handlers = []
    if PROXY:
        handlers.append(urllib.request.ProxyHandler({"http": PROXY, "https": PROXY}))
    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data=data, headers={"Content-Type": "application/json"})
    return json.load(opener.open(req, timeout=20))

def main():
    if not TOKEN or not CHAT_ID:
        print("missing TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID", file=sys.stderr)
        return 1
    try:
        d = get_json(API_URL)
    except Exception as e:
        print("hot api failed:", e, file=sys.stderr)
        return 1
    words = d.get("words", [])[:12]
    if not words:
        text = "🔥 资源雷达 · 今日热词（近 24 小时）\n今日暂无热词数据"
    else:
        lines = ["🔥 资源雷达 · 今日热词（近 24 小时）"]
        for i, w in enumerate(words, 1):
            n = w.get("n", 0)
            delta = w.get("delta", 0)
            extra = f" (+{delta})" if delta else ""
            lines.append(f"{i}. {w.get('w','')} ×{n}{extra}")
        text = "\n".join(lines)
    res = send_telegram(text)
    print("sent:", res.get("ok"), "msg_id:", (res.get("result") or {}).get("message_id"))
    return 0 if res.get("ok") else 1

if __name__ == "__main__":
    sys.exit(main())
