import os

from dotenv import load_dotenv

load_dotenv()


TRAVEL_BACKEND_URL = os.getenv("TRAVEL_BACKEND_URL", "http://127.0.0.1:8000")

TRAVEL_LLM_BASE_URL = os.getenv(
    "TRAVEL_LLM_BASE_URL",
    "https://dashscope.aliyuncs.com/compatible-mode/v1",
)
TRAVEL_LLM_MODEL = os.getenv("TRAVEL_LLM_MODEL", "qwen-plus")
TRAVEL_EMBEDDING_MODEL = os.getenv("TRAVEL_EMBEDDING_MODEL", "text-embedding-v2")
TRAVEL_CHROMA_DIR = os.getenv("TRAVEL_CHROMA_DIR", "./chroma_travel_db")
TRAVEL_CHROMA_COLLECTION = os.getenv("TRAVEL_CHROMA_COLLECTION", "travel_guides")

DB_CONFIG = {
    "host": os.getenv("TRAVEL_DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("TRAVEL_DB_PORT", "3306")),
    "user": os.getenv("TRAVEL_DB_USER", "root"),
    "password": os.getenv("TRAVEL_DB_PASSWORD", "123456"),
    "database": os.getenv("TRAVEL_DB_NAME", "travel_db"),
    "charset": os.getenv("TRAVEL_DB_CHARSET", "utf8mb4"),
}


def get_mysql_uri() -> str:
    return (
        f"mysql+pymysql://{DB_CONFIG['user']}:{DB_CONFIG['password']}"
        f"@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
        f"?charset={DB_CONFIG['charset']}"
    )
