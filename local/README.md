# 本地部署附加脚本（local）

这些文件是部署在 NAS 上的自定义脚本与 systemd 服务，不属于项目源码。它们不包含任何密码、Token 或数据库。

## 文件说明

- `translate_github.py`：抓取 GitHub Trending 的日榜/周榜/月榜，按榜单顺序生成排名标签（月榜前 10、周榜前 5、日榜前 3），并把英文简介翻译成中文写回 `items.summary`；只保留各榜前 N 名，其余条目删除（某榜抓取失败时不会删除）。
  - 需要修改脚本顶部的 `DB` 数据库路径和 `PROXY` 代理地址。
- `fetch_nakayama.py`：抓取 `https://nakayama.us.ci/data.json`（薅羊毛情报站）并生成 RSS 到 `local-feeds/nakayama.xml`。
  - 配合 `radar-local-feeds.service`（HTTP 33338 提供 RSS）和 `radar-nakayama-fetch.timer`（每 2 小时刷新）使用；在 freebie-radar 中添加自定义 RSS 源 `http://<NAS_IP>:33338/nakayama.xml`。
- `hot_push.py`：读取 `/api/hot` 热词并推送到 Telegram（可选，已停用；如需启用修改 `.env` 中的 Bot 配置并启用 `radar-hot-push.timer`）。
- `systemd/`：对应的 systemd 服务与定时器。
- `docker-compose.yml`、`env.example`：本部署使用的 compose 和 `.env` 模板（端口 33334，去掉敏感信息）。

## 安装示例

```bash
# 假设项目部署在 /vol1/1000/docker/freebie-radar
cp local/translate_github.py local/fetch_nakayama.py local/hot_push.py /vol1/1000/docker/freebie-radar/
sudo cp local/systemd/*.service local/systemd/*.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now radar-github-translate.timer radar-nakayama-fetch.timer radar-local-feeds.service
```

## 注意

- 不要提交 `.env`、`radar.db`、Bot Token、Chat ID 等敏感信息。
- 脚本中的路径和代理地址按实际环境修改。
