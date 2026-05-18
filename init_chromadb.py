from langchain_chroma import Chroma
from langchain_community.embeddings import DashScopeEmbeddings

from travel_config import (
    TRAVEL_CHROMA_COLLECTION,
    TRAVEL_CHROMA_DIR,
    TRAVEL_EMBEDDING_MODEL,
)

DOCUMENTS = [
    "云南大理避坑指南：不要在古城门口坐黑车，建议滴滴或正规出租车。购买银饰要小心假货，洱海骑行要注意防晒。",
    "泰国曼谷夜市推荐：Jodd Fairs、Asiatique 摩天轮夜市、唐人街都值得去。打车建议使用 Grab。",
    "欧洲申根签证办理：建议提前3个月申请，需要准备往返机票预订单、酒店预订单、保险及流水证明。",
    "川西自驾注意事项：海拔较高，需预防高反。建议选择 SUV，秋季是最适合出行的季节。",
    "北京故宫游览路线：建议午门进、神武门出。必看太和殿、中和殿、保和殿和御花园。",
]

METADATAS = [
    {"user_id": "system", "city": "大理", "category": "避坑", "type": "指南"},
    {"user_id": "system", "city": "曼谷", "category": "美食", "type": "推荐"},
    {"user_id": "system", "city": "欧洲", "category": "签证", "type": "知识"},
    {"user_id": "system", "city": "川西", "category": "自驾", "type": "路书"},
    {"user_id": "system", "city": "北京", "category": "文化", "type": "攻略"},
]

IDS = [
    "guide_dl_01",
    "guide_th_01",
    "guide_eu_01",
    "guide_cx_01",
    "guide_bj_01",
]


def init_chroma():
    embeddings = DashScopeEmbeddings(model=TRAVEL_EMBEDDING_MODEL)
    chroma_collection = Chroma(
        collection_name=TRAVEL_CHROMA_COLLECTION,
        embedding_function=embeddings,
        persist_directory=TRAVEL_CHROMA_DIR,
    )

    try:
        if chroma_collection._collection.count() == 0:
            print("正在写入初始化数据...")
            chroma_collection.add_texts(
                texts=DOCUMENTS,
                metadatas=METADATAS,
                ids=IDS,
            )
            print("数据写入完成。")
        else:
            print("向量库已存在数据，跳过初始化写入。")
    except Exception as e:
        print(f"写入数据时发生警告（可能是ID重复）：{e}")

    return chroma_collection


if __name__ == "__main__":
    chroma = init_chroma()
    try:
        count = chroma._collection.count()
        print(
            f"Chroma DB 初始化成功，当前集合 '{TRAVEL_CHROMA_COLLECTION}' 中包含文档数: {count}"
        )
        print("-" * 30)
        query = "去日本看樱花有什么建议？"
        results = chroma.similarity_search(query, k=1)
        print(f"测试检索: '{query}'")
        print(f"匹配结果: {results[0].page_content}")
    except Exception as e:
        print(f"检查数据库状态时出错: {e}")
