# 本地部署附加脚本（local）

这些文件是部署在 NAS 上的自定义脚本、配置备份与 systemd 服务，不属于项目源码。不包含密码、Token 或数据库。

## 文件说明

- `translate_github.py`：抓取 GitHub Trending 日/周/月榜，生成排名标签（日榜前 3、周榜前 5、月榜前 10），把英文简介翻译成中文写回 `items.summary`；只保留各榜前 N 名（某榜抓取失败时不删除）。
- `fetch_nakayama.py`：抓取 `https://nakayama.us.ci/data.json`（薅羊毛情报站）生成 RSS 到 `local-feeds/nakayama.xml`。
- `hot_push.py`：热词推送脚本（已停用，可选）。
- `restore_config.py` + `backup/config.json`：一键恢复当前频道、推送规则、数据源配置（不含 Token/密码）。
- `systemd/`：对应的 systemd 服务与定时器。
- `docker-compose.yml`、`env.example`：本部署使用的 compose 和 `.env` 模板（端口 33334）。

## 全新部署 + 恢复当前配置

1. 部署项目（假设目录 `/vol1/1000/docker/freebie-radar`）：
   ```bash
   cp local/docker-compose.yml ./
   cp local/env.example .env   # 修改 ADMIN_TOKEN，填入 TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID / TELEGRAM_PROXY
   docker compose up -d
   ```
2. 复制脚本并启动本地服务：
   ```bash
   cp local/translate_github.py local/fetch_nakayama.py local/hot_push.py /vol1/1000/docker/freebie-radar/
   sudo cp local/systemd/*.service local/systemd/*.timer /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now radar-local-feeds.service radar-nakayama-fetch.timer radar-github-translate.timer
   # 首次生成 nakayama RSS
   sudo -u maple python3 /vol1/1000/docker/freebie-radar/fetch_nakayama.py
   ```
   注意：脚本中的 `DB` 路径和 `PROXY` 代理地址按实际环境修改。
3. 恢复配置（频道/推送/数据源）：
   ```bash
   RADAR_URL=http://127.0.0.1:33334 ADMIN_TOKEN=你的管理密码 python3 local/restore_config.py
   ```
4. 之后等待调度采集，或调用 `/api/sources/:id/collect` 手动触发。

## 当前配置摘要（backup/config.json）

- 7 个频道：购物好价、游戏限免、VPS/主机、社区/羊毛、科技/资讯、开源/AI、资源/破解
- 24 个启用源
- 推送路由：资源（software，60 分，攒批）、开源（opensource，55 分，攒批）；每日精选每天 08:30 推送
- 不推送福利频道；热词推送已停用
- 敏感信息（ADMIN_TOKEN、Telegram Bot Token、Chat ID）需在 `.env` 中补充
