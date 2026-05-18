import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import Mock

import run_demo


class WaitForBackendTests(unittest.TestCase):
    def test_wait_for_backend_returns_true_after_retry(self):
        responses = [OSError("down"), object()]

        def fake_open(_url, timeout):
            result = responses.pop(0)
            if isinstance(result, Exception):
                raise result
            return result

        self.assertTrue(
            run_demo.wait_for_backend(
                "http://127.0.0.1:8000/health",
                attempts=2,
                interval_seconds=0,
                urlopen=fake_open,
                sleep=lambda _: None,
            )
        )

    def test_wait_for_backend_returns_false_after_timeout(self):
        def always_fail(_url, timeout):
            raise OSError("down")

        self.assertFalse(
            run_demo.wait_for_backend(
                "http://127.0.0.1:8000/health",
                attempts=2,
                interval_seconds=0,
                urlopen=always_fail,
                sleep=lambda _: None,
            )
        )


class LaunchDemoTests(unittest.TestCase):
    def test_launch_demo_starts_backend_then_frontend_and_browser(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("DASHSCOPE_API_KEY=test\n", encoding="utf-8")

            popen = Mock()
            open_browser = Mock()

            run_demo.launch_demo(
                project_root=root,
                python_executable="python",
                popen=popen,
                wait_for_backend=lambda *_args, **_kwargs: True,
                open_browser=open_browser,
                validate_state=lambda _root: None,
            )

            self.assertEqual(popen.call_count, 2)
            backend_command = popen.call_args_list[0].args[0]
            frontend_command = popen.call_args_list[1].args[0]
            self.assertIn("uvicorn", backend_command)
            self.assertIn("streamlit", frontend_command)
            self.assertIn("--server.headless", frontend_command)
            self.assertIn("true", frontend_command)
            open_browser.assert_called_once_with("http://localhost:8501")

    def test_validate_project_state_requires_env_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaisesRegex(FileNotFoundError, r"\.env"):
                run_demo.validate_project_state(root)

    def test_choose_python_executable_prefers_local_dotvenv(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            python_path = root / ".venv" / "Scripts" / "python.exe"
            python_path.parent.mkdir(parents=True)
            python_path.write_text("", encoding="utf-8")

            selected = run_demo.choose_python_executable(
                project_root=root,
                current_python="python",
                env={},
            )

            self.assertEqual(selected, str(python_path))

    def test_choose_python_executable_prefers_local_dotvenv_over_virtual_env(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            local_python = root / ".venv" / "Scripts" / "python.exe"
            local_python.parent.mkdir(parents=True)
            local_python.write_text("", encoding="utf-8")

            external_venv = root / "external-venv"
            external_python = external_venv / "Scripts" / "python.exe"
            external_python.parent.mkdir(parents=True)
            external_python.write_text("", encoding="utf-8")

            selected = run_demo.choose_python_executable(
                project_root=root,
                current_python="python",
                env={"VIRTUAL_ENV": str(external_venv)},
            )

            self.assertEqual(selected, str(local_python))

    def test_validate_python_environment_requires_langchain_chroma_and_chromadb(self):
        def fake_runner(*_args, **_kwargs):
            return CompletedProcess(
                args=["python"],
                returncode=1,
                stdout="",
                stderr="MISSING_DEPS:langchain-chroma,chromadb",
            )

        with self.assertRaisesRegex(
            ModuleNotFoundError,
            r"langchain-chroma.*chromadb",
        ):
            run_demo.validate_python_environment(
                project_root=Path("."),
                python_executable="python",
                runner=fake_runner,
            )

    def test_validate_python_environment_reports_backend_import_failure(self):
        def fake_runner(*_args, **_kwargs):
            return CompletedProcess(
                args=["python"],
                returncode=1,
                stdout="",
                stderr="BACKEND_IMPORT_ERROR:TypeError: Router.__init__() got an unexpected keyword argument 'on_startup'",
            )

        with self.assertRaisesRegex(RuntimeError, r"Router\.__init__"):
            run_demo.validate_python_environment(
                project_root=Path("."),
                python_executable="python",
                runner=fake_runner,
            )


if __name__ == "__main__":
    unittest.main()
