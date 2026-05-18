from __future__ import annotations

from datetime import datetime
from typing import Callable

import requests


WEATHER_KEYWORDS = (
    "天气",
    "气温",
    "温度",
    "下雨",
    "降雨",
    "穿什么",
    "冷不冷",
    "热不热",
    "气候",
    "体感",
    "湿度",
    "风力",
)

STRUCTURED_DATA_KEYWORDS = (
    "票价",
    "门票",
    "订单",
    "机票",
    "航班",
    "火车",
    "高铁",
    "车票",
    "酒店订单",
    "价格",
    "多少钱",
)

GUIDE_KEYWORDS = (
    "攻略",
    "游记",
    "避坑",
    "路线",
    "行程",
    "知识库",
    "文档",
)

GUIDE_RETRIEVAL_KEYWORDS = GUIDE_KEYWORDS + (
    "上传",
    "已上传",
    "刚才",
    "以上",
    "上面",
    "这份",
    "文件",
    "PDF",
    "pdf",
    "按照",
    "根据",
    "参考",
)

GUIDE_RELEVANCE_MAX_DISTANCE = 0.95


def should_use_agent_tools(question: str) -> bool:
    normalized = (question or "").strip()
    if not normalized:
        return False

    return any(
        keyword in normalized
        for keyword in WEATHER_KEYWORDS + STRUCTURED_DATA_KEYWORDS + GUIDE_KEYWORDS
    )


def should_use_guide_retrieval(question: str) -> bool:
    normalized = (question or "").strip()
    if not normalized:
        return False

    return any(keyword in normalized for keyword in GUIDE_RETRIEVAL_KEYWORDS)


def is_relevant_guide_score(score: float | None, max_distance: float = GUIDE_RELEVANCE_MAX_DISTANCE) -> bool:
    if score is None:
        return True
    return float(score) <= max_distance


class ResilientSQLRunner:
    def __init__(
        self,
        database_factory: Callable[[], object],
        unavailable_message: str = "数据库当前暂不可用，请稍后重试或检查 MySQL 是否已启动。",
    ) -> None:
        self._database_factory = database_factory
        self._database = None
        self._unavailable_message = unavailable_message

    def _get_database(self, force_refresh: bool = False):
        if self._database is None or force_refresh:
            self._database = self._database_factory()
        return self._database

    def run(self, query: str, validate_sql: Callable[[str], str]) -> str:
        try:
            clean_query = validate_sql(query.replace("`", "").replace("sql", "").strip())
        except Exception as exc:
            return f"SQL错误: {exc}"

        try:
            database = self._get_database()
        except Exception:
            self._database = None
            return self._unavailable_message

        try:
            result = database.run(clean_query)
            return str(result) if result else "查询结果为空"
        except Exception:
            self._database = None

        try:
            database = self._get_database(force_refresh=True)
            result = database.run(clean_query)
            return str(result) if result else "查询结果为空"
        except Exception as exc:
            self._database = None
            return f"SQL错误: {exc}"


class WeatherService:
    def __init__(
        self,
        request_get: Callable[..., object] = requests.get,
        now_provider: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._request_get = request_get
        self._now_provider = now_provider

    def fetch(self, city: str) -> str:
        city_clean = city.replace("市", "").strip()
        url = (
            f"https://wttr.in/{city_clean}"
            "?format=%l:+%C,+%t+(体感+%M),+风速+%w,+湿度+%h&lang=zh-cn"
        )
        headers = {"User-Agent": "curl/7.68.0"}

        last_error = None
        for _ in range(2):
            try:
                response = self._request_get(url, headers=headers, timeout=5)
                if getattr(response, "status_code", None) == 200 and getattr(response, "text", "").strip():
                    return f"【{city}】实时天气：{response.text}"
                last_error = RuntimeError(
                    f"天气接口状态异常: {getattr(response, 'status_code', 'unknown')}"
                )
            except Exception as exc:
                last_error = exc

        season_hint = self._build_season_hint()
        return (
            f"【{city}】实时天气接口暂不可用。{season_hint}"
            f"建议出发前再确认实时天气。"
            if last_error
            else f"【{city}】实时天气接口暂不可用。{season_hint}建议出发前再确认实时天气。"
        )

    def _build_season_hint(self) -> str:
        month = self._now_provider().month
        if 3 <= month <= 5:
            return "当前属于春季，建议按春季分层穿搭准备。"
        if 6 <= month <= 8:
            return "当前属于夏季，建议优先准备轻薄透气和防晒用品。"
        if 9 <= month <= 11:
            return "当前属于秋季，建议准备早晚保暖外套。"
        return "当前属于冬季，建议准备御寒衣物并关注温差。"
