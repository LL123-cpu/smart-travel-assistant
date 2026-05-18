import unittest
from datetime import datetime

import travel_runtime
from travel_runtime import ResilientSQLRunner, WeatherService, should_use_agent_tools


class ToolRoutingTests(unittest.TestCase):
    def test_generic_trip_question_does_not_require_tools(self):
        self.assertFalse(should_use_agent_tools("我想去北京旅行"))

    def test_weather_question_requires_tools(self):
        self.assertTrue(should_use_agent_tools("我想去北京旅行，顺便告诉我天气"))

    def test_guide_question_requires_tools(self):
        self.assertTrue(should_use_agent_tools("给我一份北京旅行攻略"))

    def test_uploaded_guide_question_requires_direct_guide_retrieval(self):
        self.assertTrue(hasattr(travel_runtime, "should_use_guide_retrieval"))
        self.assertTrue(
            travel_runtime.should_use_guide_retrieval(
                "按照上传的南京旅游攻略，帮我生成一份去南京旅行的三天两晚行程规划"
            )
        )

    def test_weather_question_does_not_require_direct_guide_retrieval(self):
        self.assertTrue(hasattr(travel_runtime, "should_use_guide_retrieval"))
        self.assertFalse(
            travel_runtime.should_use_guide_retrieval("我想去南京旅行，顺便告诉我天气")
        )

    def test_relevant_guide_score_accepts_close_matches(self):
        self.assertTrue(hasattr(travel_runtime, "is_relevant_guide_score"))
        self.assertTrue(travel_runtime.is_relevant_guide_score(0.42))

    def test_relevant_guide_score_rejects_loose_matches(self):
        self.assertTrue(hasattr(travel_runtime, "is_relevant_guide_score"))
        self.assertFalse(travel_runtime.is_relevant_guide_score(1.05))


class ResilientSQLRunnerTests(unittest.TestCase):
    def test_reconnects_after_stale_query_failure(self):
        class BrokenDB:
            def run(self, _query):
                raise RuntimeError("stale connection")

        class HealthyDB:
            def run(self, _query):
                return [{"name": "故宫"}]

        databases = [BrokenDB(), HealthyDB()]

        def factory():
            return databases.pop(0)

        runner = ResilientSQLRunner(database_factory=factory)

        result = runner.run("SELECT * FROM spots", validate_sql=lambda sql: sql)

        self.assertIn("故宫", result)

    def test_returns_unavailable_message_when_database_cannot_connect(self):
        def factory():
            raise RuntimeError("mysql down")

        runner = ResilientSQLRunner(database_factory=factory)

        result = runner.run("SELECT * FROM spots", validate_sql=lambda sql: sql)

        self.assertIn("数据库当前暂不可用", result)

    def test_returns_sql_error_when_query_is_rejected(self):
        runner = ResilientSQLRunner(database_factory=lambda: object())

        result = runner.run(
            "DROP TABLE spots",
            validate_sql=lambda _sql: (_ for _ in ()).throw(ValueError("bad sql")),
        )

        self.assertIn("SQL错误", result)


class WeatherServiceTests(unittest.TestCase):
    def test_returns_realtime_weather_when_request_succeeds(self):
        class Response:
            status_code = 200
            text = "Beijing: 晴, +25°C"

        service = WeatherService(request_get=lambda *args, **kwargs: Response())

        result = service.fetch("北京")

        self.assertIn("实时天气", result)
        self.assertIn("晴", result)

    def test_returns_friendly_fallback_when_request_times_out(self):
        def failing_request(*args, **kwargs):
            raise TimeoutError("timed out")

        service = WeatherService(
            request_get=failing_request,
            now_provider=lambda: datetime(2026, 4, 18),
        )

        result = service.fetch("北京")

        self.assertIn("实时天气接口暂不可用", result)
        self.assertIn("春季", result)
        self.assertIn("出发前再确认", result)


if __name__ == "__main__":
    unittest.main()
