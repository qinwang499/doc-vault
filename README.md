# doc-vault

一个带用户系统的文档收藏 API：注册、登录、存链接、查链接，全部走 HTTP 接口。

**线上地址：** https://web-production-97a93d42.up.railway.app
**网页版（前端）：** https://web-production-97a93d42.up.railway.app/ui/
**接口文档（Swagger）：** https://web-production-97a93d42.up.railway.app/docs

---

## 它能做什么

| 功能 | 说明 |
|---|---|
| 用户注册 / 登录 | 密码用 bcrypt 哈希存库，登录发 JWT（30 分钟有效） |
| **网页版** | **`/ui/` 一个单文件前端：登录/注册、列表、新增、改名、删除** |
| 文档 CRUD | 新增、查单条、查列表、修改、删除，全部需要登录 |
| **数据归属** | **每篇文档属于创建它的用户；别人的文档既看不到、也改不了、删不掉（返回 404）** |
| 输入校验 | 标题长度、网址格式、分页范围都有约束；错误信息有中文提示 |
| 鉴权 | `Authorization: Bearer <token>`，未登录返回 401 |

---

## 技术栈

| 用途 | 选了什么 |
|---|---|
| Web 框架 | **FastAPI**（自动生成 Swagger 文档） |
| 数据校验 | **Pydantic v2** |
| ORM | **SQLAlchemy 2.x** |
| 数据库 | 本地 **SQLite**，线上 **PostgreSQL**（靠环境变量切换） |
| 认证 | **PyJWT**（HS256）+ **passlib/bcrypt** |
| 测试 | **pytest** + FastAPI `TestClient`（内存 SQLite，54 个测试） |
| 部署 | **Railway**（`Procfile` 指定启动命令） |

---

## 本地跑起来

需要 Python 3.12+ 和 [uv](https://docs.astral.sh/uv/)。

```bash
git clone git@github.com:qinwang499/doc-vault.git
cd doc-vault
uv sync
uv run fastapi dev main.py
```

打开 http://127.0.0.1:8000/docs 就能在浏览器里点接口。

> 本地不配任何环境变量也能跑：密钥会用开发默认值，数据库会用项目目录下的 `docvault.db`。

---

## 环境变量

| 变量 | 必填 | 默认值 | 说明 |
|---|---|---|---|
| `SECRET_KEY` | 线上必填 | 开发默认值 | JWT 签名密钥，**至少 32 字节**。生产环境必须换掉 |
| `TOKEN_EXPIRE_MINUTES` | 否 | `30` | token 有效期（分钟） |
| `DATABASE_URL` | 否 | `sqlite:///docvault.db` | 本地 SQLite / 线上 PostgreSQL |

生成一个随机密钥：

```bash
uv run python -c "import secrets; print(secrets.token_urlsafe(48))"
```

参考 `.env.example`。**不要提交 `.env`**（已在 `.gitignore` 里）。

---

## 接口一览

### 不需要登录

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/` | 健康检查，返回 `{"status":"ok","env":"prod"}` |
| `POST` | `/register` | 注册，201；用户名重复时 400 |
| `POST` | `/login` | 登录，返回 30 分钟有效的 token |

### 需要登录（`Authorization: Bearer <token>`）

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/documents?limit=3` | 列表，`limit` 范围 1–100 |
| `GET` | `/documents/{id}` | 查单条；不存在 404 |
| `POST` | `/documents` | 新增，201 |
| `PATCH` | `/documents/{id}` | 只改传了的字段 |
| `DELETE` | `/documents/{id}` | 删除，返回 `{"deleted": id}` |

---

## 跑一遍完整流程

```bash
BASE=http://127.0.0.1:8000

# 1. 注册
curl -X POST $BASE/register \
  -H "Content-Type: application/json" \
  -d '{"username":"demo_user","password":"mypass123"}'

# 2. 登录，拿 token（记下返回的 access_token）
curl -X POST $BASE/login \
  -H "Content-Type: application/json" \
  -d '{"username":"demo_user","password":"mypass123"}'

# 3. 带着 token 新增一条文档
curl -X POST $BASE/documents \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <你的token>" \
  -d '{"title":"Python 官方文档","url":"https://docs.python.org"}'

# 4. 查列表
curl $BASE/documents -H "Authorization: Bearer <你的token>"

# 5. 不带 token 访问 → 401
curl $BASE/documents
```

线上可以直接用演示账号：`persist2026` / `mypass123`。

---

## 运行测试

```bash
uv run pytest -q
```

```
54 passed
```

测试用**内存 SQLite**（`dependency_overrides` 换掉 `get_db`），每次测试前重建表，不会碰你的 `docvault.db`。

覆盖了：正常路径、每个字段的校验边界、401/404/422 错误、中文错误提示、鉴权（无 token / 坏 token）、"密码存的是哈希不是明文"。

---

## 项目结构

```
doc-vault/
├── main.py            接口（8 个路由）+ 鉴权依赖 + 中文错误处理器
├── models.py          Pydantic 数据模型（输入/输出/补丁）
├── db.py              SQLAlchemy 引擎、表定义、会话依赖
├── security.py        bcrypt 哈希 + JWT 签发/验证
├── test_main.py       54 个测试
├── Procfile           部署启动命令：uvicorn main:app --host 0.0.0.0 --port $PORT
├── requirements.txt   部署用依赖（pip 用）
├── pyproject.toml     本地依赖（uv 用）
├── .env.example       环境变量模板
├── try_db.py          上手试验脚本（不是启动路径的一部分）
└── try_password.py    上手试验脚本
```

---

## 部署

线上在 **Railway**，从 GitHub `main` 分支自动部署。

| 设置 | 值 |
|---|---|
| 启动命令 | `web: uvicorn main:app --host 0.0.0.0 --port $PORT`（`Procfile`） |
| 构建命令 | `pip install -r requirements.txt`（平台自动） |
| 数据库 | Railway PostgreSQL，`DATABASE_URL` 用变量引用 `${{Postgres.DATABASE_URL}}` |

> `--host 0.0.0.0` 不能省：只监听 127.0.0.1 的话平台访问不到，会一直显示部署失败。

---

## 已知限制

| 限制 | 说明 |
|---|---|
| token 过期要重登 | 单 token 模式，30 分钟过期；没有 refresh token |
| 表结构不会自动迁移 | `create_all` 只会建缺失的表；这次给 `documents` 加 `owner_id` 是手工 `ALTER TABLE` 做的，下次该上 Alembic |
| 前端只是最小版 | `/ui/` 只有登录/注册、列表、新增、改名、删除；不能改网址、没有搜索和分页 |

---

## 面向面试（想讲清楚的几个点）

| 点 | 怎么做的 |
|---|---|
| 密码怎么存 | bcrypt，cost 12，库里存 `$2b$...` 的哈希，不是明文 |
| 登录为什么统一提示 | 不区分"用户不存在"和"密码错"，防用户名枚举 |
| 鉴权怎么接 | `Depends(get_current_user)`，每个受保护接口加一行 |
| 越权访问返回什么 | 别人的文档一律 404（不是 403）—— 403 会暴露「这篇文档存在」 |
| 环境怎么隔离 | 本地 SQLite / 测试内存 SQLite / 线上 PostgreSQL，靠 `DATABASE_URL` 切换，代码一套 |
| 怎么确认鉴权是真的 | 用本地默认密钥签一个 token 去访问线上，必须 401 |
| 怎么确认数据真的持久 | 重新部署一次，再登录，账号还在 |
