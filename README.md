# 亚为亚语

游客论坛。先在全屏贴纸里找出能配对的两张图，通关后就能看帖、发帖、搜索和回帖。发帖人和回复者可以自由填写昵称，留空时显示匿名。同一帖内的匿名回复用楼层和访客编号辨认。

## 一键启动

在项目目录执行：

```sh
docker compose up -d --build --wait
```

打开 [http://127.0.0.1:8088](http://127.0.0.1:8088)。应用镜像打包 Vue 前端和 FastAPI 后端。Compose 等 PostgreSQL 就绪，应用启动前由 Alembic 更新数据库。项目自带的 `postgres-data` 卷存帖子、回复、附件记录和踢踩计数，`forum-files` 卷存上传文件和会话签名密钥。

部署到自己的公网服务器时，可以保留默认的回环监听，让服务器上的 HTTPS 反向代理转发到 `127.0.0.1:8088`。在项目目录的 `.env` 里设置 `FORUM_SECURE_COOKIES=true`，并让代理允许至少 73 MiB 的请求体。如果需要直接从当前机器以外访问容器端口，可以设置 `FORUM_BIND=0.0.0.0`。端口可用 `FORUM_PORT` 配置。

部署在已有站点的子路径时，设置 `FORUM_BASE_PATH=/yaweiyayu/` 并重新构建应用。以 Nginx 为例，使用 `location /yaweiyayu/` 和末尾带斜杠的 `proxy_pass http://127.0.0.1:8088/;`，将子路径剥离后转发，并用 `proxy_cookie_path / /yaweiyayu/;` 将会话 Cookie 限定在论坛路径。

连连看是趣味门槛，能猜中配对的访客也能进入。服务器签发七天有效的浏览器会话，帖子和媒体接口都检查该会话。应用进程重启后，正在玩的题目需要重新摆放。

## 发帖与附件

- 帖子和回复支持纯文字、纯附件、文字加附件。
- 每次最多三个文件，单个文件不超过 24 MiB。支持 PNG、JPEG、GIF、WebP、MP3、WAV、OGG、M4A、MP4 和 WebM。播放时浏览器需要支持文件内使用的编码。
- 搜索同时查帖子正文和回复正文，可按最新回复或最新发布浏览。
- 卡通脑袋和「踩一下」按钮有短动画，各自的次数保存在数据库。

## 素材

- 卡通草地由 Segel 创作，采用 CC0。[OpenGameArt 原图](https://opengameart.org/content/cartoon-field-game-background)
- 贴纸源自 Microsoft 的 Fluent Emoji Flat，采用 MIT。[Fluent Emoji](https://github.com/microsoft/fluentui-emoji) · [随附许可](frontend/public/stickers/LICENSE.txt)

## 开发验证

前端在 `frontend` 下运行 `npm ci` 和 `npm run build`。

后端在 `backend` 下安装 `requirements.txt` 和测试所需的 `httpx`，运行 `python -m unittest discover -s tests`。该测试使用临时数据库和附件目录。
