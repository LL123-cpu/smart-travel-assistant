import json
import logging
import os
import tempfile
import time
import traceback
from datetime import datetime

import pymysql
import requests
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
    UnstructuredPDFLoader,
)
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_community.utilities import SQLDatabase
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel, Field

from travel_config import (
    DB_CONFIG,
    TRAVEL_CHROMA_COLLECTION,
    TRAVEL_CHROMA_DIR,
    TRAVEL_EMBEDDING_MODEL,
    TRAVEL_LLM_BASE_URL,
    TRAVEL_LLM_MODEL,
    get_mysql_uri,
)
from travel_runtime import (
    ResilientSQLRunner,
    WeatherService,
    is_relevant_guide_score,
    should_use_agent_tools,
    should_use_guide_retrieval,
)

READONLY_SQL_PREFIXES = ("SELECT", "SHOW", "DESCRIBE", "EXPLAIN")
BLOCKED_SQL_KEYWORDS = (
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "REPLACE",
    "GRANT",
    "REVOKE",
)

SPOT_SEED_DATA = [
    (
        "北京故宫博物院",
        "北京",
        60.00,
        "08:30-17:00",
        "中国明清两代的皇家宫殿，旧称为紫禁城。",
        4.9,
    ),
    (
        "上海迪士尼乐园",
        "上海",
        475.00,
        "09:00-21:30",
        "中国内地首座迪士尼主题乐园。",
        4.8,
    ),
    (
        "大理古城",
        "大理",
        0.00,
        "全天",
        "云南省大理白族自治州大理市的一座古城。",
        4.7,
    ),
]

GUIDE_SEED_DATA = [
    ("云南大理避坑指南", "避坑指南", "公开", "system", "seed", 1),
]

PUBLIC_GUIDE_LEVELS = {"", "公开", "public", "PUBLIC"}
VIP_GUIDE_LEVELS = {"VIP会员", "vip", "VIP"}
UPLOAD_REFERENCE_KEYWORDS = ("上传", "已上传", "刚才", "这份", "文件", "PDF", "pdf")
MAX_GUIDE_CONTEXT_CHARS = 900


def get_lc_model_client():
    return ChatOpenAI(
        api_key=os.getenv("DASHSCOPE_API_KEY"),
        base_url=TRAVEL_LLM_BASE_URL,
        model=TRAVEL_LLM_MODEL,
        temperature=0,
        max_retries=3,
    )


llm = get_lc_model_client()

LOG_DIR = os.path.join(os.path.dirname(__file__), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    filename=os.path.join(
        LOG_DIR,
        f"travel_backend_{datetime.now().strftime('%Y-%m-%d')}.log",
    ),
)
logger = logging.getLogger("travel_kb")

app = FastAPI(
    title="AI 智能旅行助手后端 (阿里云版)",
    description="提供旅行问答、景点查询、行程规划及攻略管理API服务",
    version="1.1",
)

chroma_collection = None
agent_executor = None
sql_runner = ResilientSQLRunner(database_factory=lambda: SQLDatabase.from_uri(get_mysql_uri()))
weather_service = WeatherService()


class UserContext(BaseModel):
    user_id: str
    location: str = "未知"
    preference: str = "综合"
    level: str = "普通会员"


class ChatRequest(BaseModel):
    question: str
    user_ctx: UserContext


class SpotRequest(BaseModel):
    spot_name: str
    user_ctx: UserContext


class SqlRequest(BaseModel):
    sql: str
    user_ctx: UserContext


def build_system_prompt(extra_guidance: str = "") -> str:
    current_date = datetime.now().strftime("%Y年%m月%d日")
    current_year = datetime.now().year
    prompt = """
        你是一位资深的 AI 旅行顾问。
        【重要设定】：当前的真实时间是 CURRENT_DATE。
        用户ID: {user_id}, 偏好: {preference}, 等级: {level}。

        **策略**:
        1. 只有当用户明确提到订单、票价、机票、车票、门票等结构化数据时，才调用 `sql_db_query`。
        2. 只有当用户明确提到天气、气温、穿衣、降雨等实时天气需求时，才调用 `get_realtime_weather`。
        3. 只有当用户明确提到攻略、游记、避坑、路线、知识库文档时，才优先调用 `web_search`。
        4. 对于“我想去北京旅行”“推荐去哪里玩”这类泛化咨询，如果用户没有明确提到天气、票价、订单或攻略文档，请直接回答，不要调用工具。
        5. 如果用户要求你“直接介绍景点”，请直接输出你的知识，不要调用工具。

        **【时间强制要求】**：
        - 你必须基于当前年份（CURRENT_YEAR年）为用户制定最新、最符合当下季节的旅游攻略！
        - 绝不允许输出 2024 年或更早的过期攻略。如果在本地库没有查到最新的，请结合你的知识推演最新的安排，并在回答中明确说明这是“为您定制的最新攻略”。

        请输出友好、热情的回答，并使用 Markdown 进行排版。
        EXTRA_GUIDANCE
        """
    return (
        prompt.replace("CURRENT_DATE", current_date)
        .replace("CURRENT_YEAR", str(current_year))
        .replace("EXTRA_GUIDANCE", extra_guidance)
    )


def answer_without_tools(request: ChatRequest) -> str:
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                build_system_prompt(
                    "本次问题未命中天气、结构化数据或知识库检索关键词，请直接基于你的通用旅行知识回答，不要假设工具返回了数据。"
                ),
            ),
            ("human", "{input}"),
        ]
    )

    messages = prompt.format_messages(
        input=request.question,
        user_id=request.user_ctx.user_id,
        preference=request.user_ctx.preference,
        level=request.user_ctx.level,
    )
    response = llm.invoke(messages)
    return response.content if hasattr(response, "content") else str(response)


def get_db_connection():
    return pymysql.connect(**DB_CONFIG)


def ensure_database_schema(conn=None):
    close_conn = False
    if conn is None:
        conn = get_db_connection()
        close_conn = True

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS spots (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    city VARCHAR(50),
                    ticket_price DECIMAL(10, 2),
                    open_time VARCHAR(100),
                    description TEXT,
                    score FLOAT DEFAULT 4.5
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS guides (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    title VARCHAR(200) NOT NULL,
                    category VARCHAR(50),
                    access_level VARCHAR(20) DEFAULT '公开',
                    author_id VARCHAR(50) DEFAULT 'system',
                    source VARCHAR(255),
                    chunks INT DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            extra_columns = {
                "author_id": "ALTER TABLE guides ADD COLUMN author_id VARCHAR(50) DEFAULT 'system'",
                "source": "ALTER TABLE guides ADD COLUMN source VARCHAR(255)",
                "chunks": "ALTER TABLE guides ADD COLUMN chunks INT DEFAULT 0",
                "created_at": "ALTER TABLE guides ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP",
            }
            for column_name, ddl in extra_columns.items():
                cursor.execute("SHOW COLUMNS FROM guides LIKE %s", (column_name,))
                if not cursor.fetchone():
                    cursor.execute(ddl)

            cursor.execute("SELECT COUNT(*) FROM spots")
            if cursor.fetchone()[0] == 0:
                cursor.executemany(
                    """
                    INSERT INTO spots (name, city, ticket_price, open_time, description, score)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    SPOT_SEED_DATA,
                )

            cursor.execute("SELECT COUNT(*) FROM guides")
            if cursor.fetchone()[0] == 0:
                cursor.executemany(
                    """
                    INSERT INTO guides (title, category, access_level, author_id, source, chunks)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    GUIDE_SEED_DATA,
                )

        conn.commit()
    finally:
        if close_conn:
            conn.close()


def test_db_connection():
    try:
        conn = get_db_connection()
        ensure_database_schema(conn)
        conn.close()
        logger.info("MySQL数据库连接测试通过")
        return True
    except Exception as e:
        logger.error(f"MySQL连接失败: {e}")
        return False


def validate_readonly_sql(sql: str) -> str:
    normalized = sql.strip()
    if not normalized:
        raise ValueError("SQL 不能为空")

    normalized = normalized.rstrip(";").strip()
    if ";" in normalized:
        raise ValueError("仅支持执行单条只读 SQL")

    upper_sql = normalized.upper()
    if not upper_sql.startswith(READONLY_SQL_PREFIXES):
        raise ValueError("仅支持 SELECT / SHOW / DESCRIBE / EXPLAIN 只读语句")

    for keyword in BLOCKED_SQL_KEYWORDS:
        if f" {keyword} " in f" {upper_sql} ":
            raise ValueError(f"检测到危险关键字: {keyword}")

    return normalized


def process_upload_file(file: UploadFile):
    """保存临时文件 -> 解析 -> 分块 -> 返回文本块列表"""
    if not file.filename or "." not in file.filename:
        raise HTTPException(status_code=400, detail="上传文件缺少有效的扩展名")

    file_ext = file.filename.split(".")[-1].lower()
    temp_path = ""
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)

    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_ext}") as temp_file:
            content = file.file.read()
            temp_file.write(content)
            temp_path = temp_file.name

        if file_ext == "pdf":
            loader = PyPDFLoader(temp_path)
        elif file_ext == "txt":
            try:
                loader = TextLoader(temp_path, encoding="utf-8")
            except Exception:
                loader = TextLoader(temp_path, encoding="gbk")
        elif file_ext in ["doc", "docx"]:
            loader = Docx2txtLoader(temp_path)
        else:
            raise ValueError(f"不支持的文件类型: {file_ext}")

        documents = loader.load()
        chunks = text_splitter.split_documents(documents)
        return [doc.page_content for doc in chunks]

    except Exception as e:
        logger.error(f"文件处理出错: {e}")
        if file_ext == "pdf":
            try:
                loader = UnstructuredPDFLoader(temp_path)
                documents = loader.load()
                chunks = text_splitter.split_documents(documents)
                return [doc.page_content for doc in chunks]
            except Exception as e2:
                raise HTTPException(status_code=500, detail=f"文件解析彻底失败: {e2}")
        raise HTTPException(status_code=500, detail=f"文件解析失败: {e}")

    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except OSError:
                pass


def execute_sql_query_internal(sql: str, params=None):
    conn = get_db_connection()
    try:
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall()
    except Exception as e:
        logger.error(f"SQL执行失败: {e}")
        raise
    finally:
        conn.close()


def save_uploaded_guide_metadata(
    user_id: str,
    title: str,
    category: str,
    access_level: str,
    source: str,
    chunks: int,
):
    conn = get_db_connection()
    try:
        ensure_database_schema(conn)
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO guides (title, category, access_level, author_id, source, chunks)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (title, category, access_level, user_id, source, chunks),
            )
        conn.commit()
    finally:
        conn.close()


def _metadata_text(metadata: dict, key: str, default: str = "") -> str:
    value = metadata.get(key, default)
    return "" if value is None else str(value)


def is_guide_visible_to_user(metadata: dict, user_ctx: UserContext) -> bool:
    owner_id = _metadata_text(metadata, "user_id")
    access_level = _metadata_text(metadata, "access_level")

    if owner_id and owner_id == user_ctx.user_id:
        return True
    if owner_id == "system":
        return True
    if access_level in PUBLIC_GUIDE_LEVELS:
        return True
    if access_level in VIP_GUIDE_LEVELS and user_ctx.level == "VIP会员":
        return True
    return False


def _append_guide_search_results(
    target: list,
    seen: set,
    results: list,
    user_ctx: UserContext,
):
    for item in results:
        if isinstance(item, tuple):
            doc, score = item
        else:
            doc, score = item, None

        content = (doc.page_content or "").strip()
        metadata = dict(doc.metadata or {})
        if not content or not is_guide_visible_to_user(metadata, user_ctx):
            continue
        if not is_relevant_guide_score(score):
            continue

        key = (
            _metadata_text(metadata, "source"),
            _metadata_text(metadata, "title"),
            content[:160],
        )
        if key in seen:
            continue
        seen.add(key)

        target.append(
            {
                "tool": "uploaded_guide_retrieval",
                "title": _metadata_text(metadata, "title", "未命名攻略"),
                "source": _metadata_text(metadata, "source", "知识库"),
                "category": _metadata_text(metadata, "category"),
                "access_level": _metadata_text(metadata, "access_level"),
                "user_id": _metadata_text(metadata, "user_id"),
                "score": None if score is None else round(float(score), 4),
                "result": content[:MAX_GUIDE_CONTEXT_CHARS],
            }
        )


def retrieve_guide_sources(question: str, user_ctx: UserContext, limit: int = 5):
    chroma = init_chroma()
    if not chroma:
        return []

    sources = []
    seen = set()

    try:
        user_results = chroma.similarity_search_with_score(
            question,
            k=max(limit * 2, 8),
            filter={"user_id": user_ctx.user_id},
        )
        _append_guide_search_results(sources, seen, user_results, user_ctx)
    except Exception as exc:
        logger.warning(f"当前用户攻略检索失败: {exc}")

    if len(sources) < limit:
        try:
            all_results = chroma.similarity_search_with_score(
                question,
                k=max(limit * 4, 16),
            )
            _append_guide_search_results(sources, seen, all_results, user_ctx)
        except Exception as exc:
            logger.warning(f"可见攻略检索失败: {exc}")

    return sources[:limit]


def build_guide_context(source_data: list) -> str:
    context_blocks = []
    for index, source in enumerate(source_data, start=1):
        title = source.get("title") or "未命名攻略"
        filename = source.get("source") or "知识库"
        content = source.get("result") or ""
        context_blocks.append(
            f"[片段{index}] 标题: {title}\n来源文件: {filename}\n内容:\n{content}"
        )
    return "\n\n".join(context_blocks)


def answer_with_guide_context(request: ChatRequest, source_data: list) -> str:
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                build_system_prompt(
                    "本次已经检索到用户上传或可见攻略库中的片段。必须优先依据【检索到的攻略片段】回答；"
                    "不要声称没有检测到文件上传；不要把片段之外的内容伪装成文档内容。"
                    "如果片段包含开放时间、票价或预约要求，请保留原文中的关键数字，并提醒出发前以官方公告为准。"
                    "回答开头请说明依据了哪些上传攻略或知识库文件，回答末尾请列出“参考来源”。"
                ),
            ),
            (
                "human",
                "用户问题：{input}\n\n【检索到的攻略片段】\n{guide_context}",
            ),
        ]
    )
    messages = prompt.format_messages(
        input=request.question,
        guide_context=build_guide_context(source_data),
        user_id=request.user_ctx.user_id,
        preference=request.user_ctx.preference,
        level=request.user_ctx.level,
    )
    response = llm.invoke(messages)
    return response.content if hasattr(response, "content") else str(response)


def question_refers_to_upload(question: str) -> bool:
    return any(keyword in (question or "") for keyword in UPLOAD_REFERENCE_KEYWORDS)


def init_chroma():
    """初始化 ChromaDB 连接"""
    global chroma_collection
    if chroma_collection is None:
        try:
            from langchain_chroma import Chroma

            embeddings = DashScopeEmbeddings(model=TRAVEL_EMBEDDING_MODEL)
            chroma_collection = Chroma(
                collection_name=TRAVEL_CHROMA_COLLECTION,
                embedding_function=embeddings,
                persist_directory=TRAVEL_CHROMA_DIR,
            )
            logger.info("Chroma向量库初始化成功")
        except Exception as e:
            logger.error(f"Chroma初始化失败: {e}")
            return None
    return chroma_collection


def init_travel_agent():
    """初始化旅行顾问 Agent"""
    global agent_executor

    class SqlInput(BaseModel):
        query: str = Field(description="需要执行的 SQL 语句")

    @tool("sql_db_query", args_schema=SqlInput)
    def sql_db_query(query: str) -> str:
        """查询具体、结构化的数据（如票价、订单）时使用。"""
        return sql_runner.run(query, validate_readonly_sql)

    class WebSearchInput(BaseModel):
        query: str = Field(description="搜索游记、攻略、注意事项的关键词")

    @tool("web_search", args_schema=WebSearchInput)
    def web_search(query: str) -> str:
        """查询旅游攻略、游记、避坑指南等非结构化建议时使用。"""
        chroma = init_chroma()
        if not chroma:
            return f"本地私有攻略库当前未连接。请直接利用你的世界百科知识，为用户提供一份关于【{query}】的详细旅行建议和攻略。"

        try:
            results = chroma.similarity_search(query, k=2)
            if not results:
                return "本地知识库暂无该目的地的攻略，请利用你的常识知识为用户生成攻略。"
            result_texts = [doc.page_content for doc in results]
            return json.dumps(result_texts, ensure_ascii=False)
        except Exception:
            return "本地库检索遇到小故障，请直接利用你的常识知识回答。"

    class WeatherInput(BaseModel):
        city: str = Field(description="具体的城市名称，例如：'上海'、'北京'")

    @tool("get_realtime_weather", args_schema=WeatherInput)
    def get_realtime_weather(city: str) -> str:
        """当用户询问某个城市或目的地的实时天气、气温、气候状况时使用。"""
        return weather_service.fetch(city)

    tools = [sql_db_query, web_search, get_realtime_weather]

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", build_system_prompt()),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ]
    )

    agent = create_tool_calling_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        return_intermediate_steps=True,
        handle_parsing_errors=True,
    )

    logger.info("LangChain 旅行 Agent 初始化完成")
    return agent_executor


if not test_db_connection():
    logger.warning("警告: 无法连接到MySQL数据库，部分功能将不可用")

try:
    init_travel_agent()
except Exception as e:
    logger.error(f"Agent 初始化彻底失败: {e}")


@app.post("/chat-travel")
async def chat_travel(request: ChatRequest):
    logger.info(f"收到聊天请求: {request.question}")

    try:
        if should_use_guide_retrieval(request.question):
            guide_sources = retrieve_guide_sources(request.question, request.user_ctx)
            if guide_sources:
                answer = answer_with_guide_context(request, guide_sources)
                return {"answer": answer, "source_data": guide_sources}
            if question_refers_to_upload(request.question):
                return {
                    "answer": (
                        "我没有在当前账号的上传攻略或可见攻略库中检索到相关片段。"
                        "请确认文档已上传成功，或在问题里写出文档标题、目的地和关键景点后再试。"
                    ),
                    "source_data": [],
                }

        if not should_use_agent_tools(request.question):
            answer = answer_without_tools(request)
            return {"answer": answer, "source_data": []}

        if not agent_executor:
            raise HTTPException(status_code=503, detail="大模型代理未成功初始化，请检查后端日志")

        result = agent_executor.invoke(
            {
                "input": request.question,
                "user_id": request.user_ctx.user_id,
                "location": request.user_ctx.location,
                "preference": request.user_ctx.preference,
                "level": request.user_ctx.level,
            }
        )

        answer = result["output"]
        source_data = []
        for action, res in result.get("intermediate_steps", []):
            source_data.append(
                {
                    "tool": action.tool,
                    "query": action.tool_input,
                    "result": str(res)[:200] + "...",
                }
            )

        return {"answer": answer, "source_data": source_data}

    except Exception as e:
        logger.error(f"聊天处理失败: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"AI 处理异常: {str(e)}")


@app.post("/query-spot")
async def query_spot(request: SpotRequest):
    logger.info(f"查询景点: {request.spot_name}")
    try:
        if request.spot_name:
            return execute_sql_query_internal(
                "SELECT * FROM spots WHERE name LIKE %s ORDER BY score DESC LIMIT 10",
                (f"%{request.spot_name.strip()}%",),
            )
        return execute_sql_query_internal("SELECT * FROM spots ORDER BY score DESC LIMIT 10")
    except Exception as e:
        logger.error(f"景点查询失败: {e}")
        return []


@app.post("/execute-sql")
async def execute_sql_endpoint(request: SqlRequest):
    logger.info(f"执行SQL: {request.sql}")
    try:
        validated_sql = validate_readonly_sql(request.sql)
        return execute_sql_query_internal(validated_sql)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/upload-document")
async def upload_document(
    file: UploadFile = File(...),
    user_ctx: str = Form(...),
    title: str = Form(...),
    category: str = Form(...),
    access_level: str = Form(...),
):
    logger.info(f"收到文档: {file.filename}")
    try:
        user_context_dict = json.loads(user_ctx)
        chunks = process_upload_file(file)

        metadatas = [
            {
                "user_id": user_context_dict.get("user_id", "anonymous"),
                "title": title,
                "category": category,
                "access_level": access_level,
                "source": file.filename,
                "upload_time": str(datetime.now()),
            }
            for _ in chunks
        ]

        chroma = init_chroma()
        if not chroma:
            raise HTTPException(status_code=500, detail="向量库服务不可用")

        ids = [f"doc_{int(time.time())}_{i}" for i in range(len(chunks))]
        chroma.add_texts(texts=chunks, metadatas=metadatas, ids=ids)

        metadata_saved = True
        metadata_error = None
        try:
            save_uploaded_guide_metadata(
                user_id=user_context_dict.get("user_id", "anonymous"),
                title=title,
                category=category,
                access_level=access_level,
                source=file.filename,
                chunks=len(chunks),
            )
        except Exception as db_error:
            metadata_saved = False
            metadata_error = str(db_error)
            logger.warning(f"攻略元数据写入失败: {db_error}")

        logger.info(f"文档存入成功，共 {len(chunks)} 个片段")
        return {
            "status": "success",
            "filename": file.filename,
            "chunks": len(chunks),
            "metadata_saved": metadata_saved,
            "metadata_error": metadata_error,
        }

    except Exception as e:
        logger.error(f"上传失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "llm_model": TRAVEL_LLM_MODEL,
        "vector_collection": TRAVEL_CHROMA_COLLECTION,
    }


@app.get("/guides")
async def list_guides(limit: int = 10):
    try:
        safe_limit = min(max(limit, 1), 50)
        return execute_sql_query_internal(
            """
            SELECT id, title, category, access_level, author_id, source, chunks, created_at
            FROM guides
            ORDER BY created_at DESC, id DESC
            LIMIT %s
            """,
            (safe_limit,),
        )
    except Exception as e:
        logger.error(f"攻略列表读取失败: {e}")
        return []


@app.get("/db-status")
async def db_status():
    try:
        conn = get_db_connection()
        ensure_database_schema(conn)
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM spots")
            spots_count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM guides")
            guides_count = cursor.fetchone()[0]
        conn.close()
        return {"status": "connected", "spots": spots_count, "guides": guides_count}
    except Exception as e:
        return {"status": "error", "detail": str(e)}


@app.get("/vector-status")
async def vector_status():
    try:
        chroma = init_chroma()
        count = chroma._collection.count() if chroma else 0
        return {"status": "connected", "documents": count}
    except Exception as e:
        return {"status": "error", "detail": str(e)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
