import mysql.connector
from mysql.connector import Error

from travel_config import DB_CONFIG

SERVER_CONFIG = {
    "host": DB_CONFIG["host"],
    "user": DB_CONFIG["user"],
    "password": DB_CONFIG["password"],
    "port": DB_CONFIG["port"],
}

DATABASE_NAME = DB_CONFIG["database"]

SQL_STATEMENTS = [
    f"CREATE DATABASE IF NOT EXISTS {DATABASE_NAME} DEFAULT CHARSET utf8mb4 COLLATE utf8mb4_unicode_ci",
    f"USE {DATABASE_NAME}",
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
    """,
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
    """,
]

SPOT_SEED_DATA = [
    ("北京故宫博物院", "北京", 60.00, "08:30-17:00", "中国明清两代的皇家宫殿，旧称为紫禁城。", 4.9),
    ("上海迪士尼乐园", "上海", 475.00, "09:00-21:30", "中国内地首座迪士尼主题乐园。", 4.8),
    ("大理古城", "大理", 0.00, "全天", "云南省大理白族自治州大理市的一座古城。", 4.7),
]

GUIDE_SEED_DATA = [
    ("云南大理避坑指南", "避坑指南", "公开", "system", "seed", 1),
]


def seed_data(cursor):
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


def run_sql_script():
    connection = None
    cursor = None
    try:
        connection = mysql.connector.connect(**SERVER_CONFIG)
        if connection.is_connected():
            cursor = connection.cursor()
            print("成功连接到 MySQL 服务器")

            for statement in SQL_STATEMENTS:
                cursor.execute(statement)

            seed_data(cursor)
            connection.commit()
            print(f"数据库 '{DATABASE_NAME}' 初始化成功，演示数据已准备完成。")

    except Error as e:
        print(f"发生错误: {e}")
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()
            print("MySQL 连接已关闭")


if __name__ == "__main__":
    run_sql_script()
