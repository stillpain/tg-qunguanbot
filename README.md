# TG 群管机器人

基于 Python、aiogram 3、SQLAlchemy、Redis 的 Telegram 群管理机器人，支持群管理、关键词回复、积分和抽奖等常见群运营功能。

## 功能

- 群管理：封禁、禁言、踢出、删除消息、欢迎语、违规词、反刷屏
- 积分：签到积分、发言积分、邀请积分、积分排行、管理员加减积分
- 抽奖：普通抽奖、积分抽奖、活跃度抽奖、邀请抽奖、频道关注校验
- 数据库：默认 SQLite，也可切换 PostgreSQL
- 部署：支持本地运行和 Docker Compose

## 本地启动

```powershell
Copy-Item .env.example .env
# 编辑 .env，填入 BOT_TOKEN
docker compose up -d redis
python -m venv .venv
.\.venv\Scripts\pip install -e ".[dev]"
.\.venv\Scripts\python -m app.main
```

也可以完全通过 Docker 运行：

```powershell
Copy-Item .env.example .env
# 编辑 .env，填入 BOT_TOKEN
docker compose up --build bot
```

默认数据库为 SQLite：

```env
DATABASE_URL=sqlite+aiosqlite:///./data/bot.db
```

生产环境可改为 PostgreSQL：

```env
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/tgqunguan
```

## 常用命令

用户命令：

- `/start`、`/help`
- `/sign`、`/sign_in`
- `/points`、`/积分`
- `/points_rank`、`/积分排名`
- `/link`
- `/lottery`

管理员命令：

- `/ban`、`/unban`、`/mute`、`/unmute`、`/kick`、`/del`
- 回复用户后发送 `/points 10` 或 `/points -10`
- `/admin` 打开群配置面板

## 管理面板

在群内发送 `/admin` 后，机器人会通过按钮进入分步配置：

- 欢迎语
- 关键词回复
- 违禁词
- 反刷屏
- 积分规则
- 邀请规则
- 抽奖
- 频道关注校验

机器人需要群管理员权限，包括删除消息、封禁/禁言用户、管理邀请链接和读取成员状态。

## 隐私与配置

仓库只提交核心源码和示例配置，不提交真实运行配置。

- 真实 `BOT_TOKEN` 请放在本地 `.env` 中
- SQLite 数据库、缓存、虚拟环境和运行数据已在 `.gitignore` 中排除
- `.env.example` 仅作为配置模板使用
