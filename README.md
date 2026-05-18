# AI 智能旅行助手

一个面向毕业设计演示的智能旅行助手原型，采用 `Streamlit + FastAPI + LangChain Agent + MySQL + ChromaDB` 组合，实现旅行问答、景点百科、行程规划、攻略展示和文档入库。

这个项目的重点不是“单纯接一个大模型聊天接口”，而是把：

- 大模型回答能力
- 结构化业务数据
- 非结构化攻略知识
- 文档上传后的知识沉淀

串成一条完整的演示链路。

## 项目能力

- 支持自然语言旅行问答，后端会根据问题类型决定是否调用数据库、攻略检索或天气工具。
- 同时使用 `MySQL` 和 `ChromaDB`，演示结构化数据与 RAG 的协同。
- 前端具备完整演示路径：登录、顾问对话、景点查询、行程规划、攻略浏览、VIP 上传文档。
- 上传的 PDF / DOCX / TXT 文档会被切片、向量化并写入知识库，同时记录攻略元数据。

## 系统架构

```mermaid
flowchart LR
    A["Streamlit 前端"] --> B["FastAPI 后端"]
    B --> C["LangChain Agent"]
    C --> D["只读 SQL 工具"]
    C --> E["本地攻略检索工具"]
    C --> F["天气工具"]
    D --> G["MySQL"]
    E --> H["ChromaDB"]
    B --> I["文档上传处理"]
    I --> H
    I --> G
```

## 基座模型与数据层

### 聊天模型

- 默认聊天模型：`qwen-plus`
- 调用方式：通过阿里云 DashScope 的 OpenAI 兼容接口访问
- 默认接口地址：`https://dashscope.aliyuncs.com/compatible-mode/v1`

以上默认值来自 [`travel_config.py`](./travel_config.py)。如果在 `.env` 中设置 `TRAVEL_LLM_MODEL` 或 `TRAVEL_LLM_BASE_URL`，会覆盖默认配置。

### Embedding 模型

- 默认向量模型：`text-embedding-v2`
- 用途：为攻略文档切片生成向量，用于 Chroma 相似度检索

### 数据层

- `MySQL`：存放景点表 `spots` 和攻略元数据表 `guides`
- `ChromaDB`：存放攻略文档切片的向量数据

### 说明

- 当前主运行链路直接使用 [`travel_backend.py`](./travel_backend.py) 中的 `ChatOpenAI` 调用 `qwen-plus`
- [`models.py`](./models.py) 中虽然封装了多模型客户端，但当前主流程并未直接接入它，更多是后续扩展的预留抽象层

## 运行链路

### 1. AI 旅行顾问

1. 用户在前端输入自然语言问题。
2. 前端调用 `POST /chat-travel`。
3. 后端根据问题内容判断是否需要调用工具：
   - 查票价、订单、门票等结构化信息时走 SQL 工具
   - 查攻略、游记、避坑建议时走 Chroma 检索
   - 查天气时走天气接口
4. 工具结果交给模型组织成最终回答。

### 2. 景点百科与行程规划

- 景点百科本质上也是通过 `/chat-travel` 发起带约束的 Prompt，让模型按固定结构输出。
- 行程规划根据目的地、天数、预算和主题生成逐日路线。

### 3. 攻略文档上传

1. 用户上传 `PDF / DOCX / TXT` 文档。
2. 后端解析文档并切片。
3. 切片文本写入 `ChromaDB`。
4. 标题、分类、权限、上传者、来源文件和切片数写入 `MySQL.guides`。
5. 前端“攻略游记”页通过 `/guides` 展示最近上传记录。

## 目录说明

### 运行主链路

| 路径 | 作用 |
| --- | --- |
| [`travel_frontend.py`](./travel_frontend.py) | Streamlit 前端入口，负责页面交互、聊天、景点查询、行程规划、攻略展示和文档上传 |
| [`travel_frontend_styles.py`](./travel_frontend_styles.py) | 前端聊天区域样式辅助，主要是滚动条 CSS |
| [`travel_backend.py`](./travel_backend.py) | FastAPI 后端入口，负责 Agent、数据库访问、向量检索、文件处理与接口暴露 |
| [`travel_runtime.py`](./travel_runtime.py) | 运行时工具层，包含问题路由判断、SQL 容错执行器、天气服务 |
| [`travel_config.py`](./travel_config.py) | 统一配置中心，集中管理模型、数据库、向量库与后端地址 |
| [`setup_db.py`](./setup_db.py) | 初始化 MySQL 数据库、表结构和演示数据 |
| [`init_chromadb.py`](./init_chromadb.py) | 初始化 ChromaDB 并写入示例攻略向量数据 |
| [`run_demo.py`](./run_demo.py) | 一键演示启动脚本，负责环境检查、启动后端、等待健康检查、再启动前端 |
| [`run_demo.bat`](./run_demo.bat) | Windows 下调用 `run_demo.py` 的启动包装器 |

### 运行相关资源

| 路径 | 作用 |
| --- | --- |
| [`requirements.txt`](./requirements.txt) | 主依赖清单 |
| [`requirements_demo.txt`](./requirements_demo.txt) | 演示环境补充依赖 |
| [`.env.example`](./.env.example) | 环境变量模板 |
| `chroma_travel_db/` | ChromaDB 持久化目录，保存向量库数据 |
| `logs/` | 后端日志目录 |
| `tests/` | 单元测试目录 |

### 辅助与扩展文件

| 路径 | 作用 |
| --- | --- |
| [`models.py`](./models.py) | 多模型客户端封装，当前主流程未直接使用 |
| `docs/project/` | 项目分析文档 |
| `docs/superpowers/` | 本次整理过程中产生的设计/计划文档，不参与项目运行 |
| `thesis/` | 论文脚本、答辩材料和图片素材，不属于主运行链路 |

### 运行中可能出现的生成物

- `__pycache__/`：Python 编译缓存，可删除
- `travel_backend_*.log`：历史日志文件，属于运行产物，不属于源码

## 关键接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST` | `/chat-travel` | 智能旅行问答与行程规划主入口 |
| `POST` | `/query-spot` | 查询景点表中的结构化数据 |
| `POST` | `/execute-sql` | 调试用途的只读 SQL 接口 |
| `POST` | `/upload-document` | 上传攻略文档并写入知识库 |
| `GET` | `/guides` | 获取最近上传的攻略元数据 |
| `GET` | `/health` | 查看服务状态、当前模型与向量集合 |
| `GET` | `/db-status` | 查看数据库连接与数据量 |
| `GET` | `/vector-status` | 查看向量库状态 |

## 关键实现说明

### `web_search` 不是联网搜索

虽然工具名叫 `web_search`，但当前实现并不是互联网搜索，而是对本地 `ChromaDB` 做相似度检索。这一点在答辩或项目介绍时建议主动说明，避免把本地 RAG 误说成在线 Web Search。

### SQL 接口做了只读约束

后端只允许：

- `SELECT`
- `SHOW`
- `DESCRIBE`
- `EXPLAIN`

并显式拦截 `INSERT`、`UPDATE`、`DELETE`、`DROP`、`ALTER` 等危险语句，避免演示环境误操作。

### 上传文档后会形成双写

上传攻略文档后，数据会进入两个地方：

- `ChromaDB`：保存文本切片向量，供后续检索
- `MySQL.guides`：保存展示用元数据

这让系统既能“问得到”，也能“看得到上传记录”。

## 快速启动

### 1. 准备环境变量

复制 [`.env.example`](./.env.example) 为 `.env`，至少配置：

- `DASHSCOPE_API_KEY`
- `TRAVEL_DB_HOST`
- `TRAVEL_DB_PORT`
- `TRAVEL_DB_USER`
- `TRAVEL_DB_PASSWORD`
- `TRAVEL_DB_NAME`

可选覆盖项：

- `TRAVEL_LLM_MODEL`
- `TRAVEL_LLM_BASE_URL`
- `TRAVEL_EMBEDDING_MODEL`
- `TRAVEL_CHROMA_DIR`
- `TRAVEL_CHROMA_COLLECTION`
- `TRAVEL_BACKEND_URL`

### 2. 安装依赖

如果直接按主依赖安装：

```bash
pip install -r requirements.txt
```

如果想更稳妥地补齐演示所需依赖，建议使用：

```bash
pip install -r requirements_demo.txt
```

### 3. 初始化数据库与向量库

```bash
python setup_db.py
python init_chromadb.py
```

### 4. 启动方式一：手动启动

启动后端：

```bash
uvicorn travel_backend:app --reload
```

启动前端：

```bash
streamlit run travel_frontend.py
```

### 5. 启动方式二：Windows 一键演示

在项目根目录直接执行：

```bat
run_demo.bat
```

该脚本会自动：

- 检查 `.env`
- 选择可用 Python 解释器
- 检查 `langchain-chroma` 和 `chromadb` 等关键依赖
- 启动 FastAPI 后端
- 等待 `/health` 就绪
- 启动 Streamlit 前端
- 自动打开浏览器访问 `http://localhost:8501`

## 测试

当前包含 3 组测试：

- [`tests/test_run_demo.py`](./tests/test_run_demo.py)：验证演示启动脚本行为
- [`tests/test_travel_runtime.py`](./tests/test_travel_runtime.py)：验证工具路由、SQL 容错和天气服务
- [`tests/test_travel_frontend_styles.py`](./tests/test_travel_frontend_styles.py)：验证前端样式工具输出

运行方式：

```bash
python -m unittest discover -s tests -v
```

## 适合答辩时强调的点

- 这不是纯聊天机器人，而是一个带工具调度能力的垂直场景 Agent 原型。
- 系统同时使用结构化数据和非结构化知识，体现了数据库与 RAG 的结合。
- 用户上传文档后可以进入知识库，体现“知识持续增长”的能力。
- 项目具备完整前后端链路，适合毕业设计演示和扩展。

## 当前局限

- 登录和权限控制仍是演示版，不是生产级鉴权体系。
- 天气查询依赖第三方服务，稳定性受网络影响。
- 向量知识库规模还较小，当前重点在验证架构闭环。
- 前端以演示效率为优先，界面工程化程度有限。
