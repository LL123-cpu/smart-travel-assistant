from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from typing import Callable, Mapping
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 8000
FRONTEND_PORT = 8501
BACKEND_HEALTH_URL = f"http://{BACKEND_HOST}:{BACKEND_PORT}/health"
FRONTEND_URL = f"http://localhost:{FRONTEND_PORT}"
DEFAULT_WAIT_ATTEMPTS = 30
DEFAULT_WAIT_INTERVAL_SECONDS = 1
WINDOWS_NEW_CONSOLE = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
REQUIRED_MODULES = (
    ("langchain_chroma", "langchain-chroma"),
    ("chromadb", "chromadb"),
)


def validate_project_state(project_root: Path) -> None:
    env_path = project_root / ".env"
    if not env_path.is_file():
        raise FileNotFoundError(f"Missing required file: {env_path}")


def choose_python_executable(
    project_root: Path,
    current_python: str,
    env: Mapping[str, str] | None = None,
) -> str:
    env = dict(env or {})

    candidates = []
    override_python = env.get("RUN_DEMO_PYTHON")
    if override_python:
        candidates.append(Path(override_python))

    candidates.extend(
        [
            project_root / ".venv" / "Scripts" / "python.exe",
            project_root / "venv" / "Scripts" / "python.exe",
        ]
    )

    virtual_env = env.get("VIRTUAL_ENV")
    if virtual_env:
        candidates.append(Path(virtual_env) / "Scripts" / "python.exe")

    candidates.append(Path(current_python))

    for candidate in candidates:
        candidate_path = Path(candidate)
        if candidate_path.exists():
            return str(candidate_path)

    return current_python

def validate_python_environment(
    project_root: Path,
    python_executable: str,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> None:
    module_probe = f"""
import importlib.util
missing = []
required = {REQUIRED_MODULES!r}
for module_name, package_name in required:
    if importlib.util.find_spec(module_name) is None:
        missing.append(package_name)
if missing:
    raise SystemExit('MISSING_DEPS:' + ','.join(missing))
try:
    import travel_backend
except Exception as exc:
    raise SystemExit('BACKEND_IMPORT_ERROR:' + type(exc).__name__ + ': ' + str(exc))
print('OK')
"""
    result = runner(
        [python_executable, "-c", module_probe],
        cwd=str(project_root),
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return

    stderr_text = (result.stderr or result.stdout or "").strip()
    if stderr_text.startswith("MISSING_DEPS:"):
        missing_packages = stderr_text.split(":", 1)[1]
        raise ModuleNotFoundError(
            "Missing required demo dependencies: "
            f"{missing_packages}. "
            f"Run: pip install {missing_packages.replace(',', ' ')}"
        )

    if "MISSING_DEPS:" in stderr_text:
        missing_packages = stderr_text.split("MISSING_DEPS:", 1)[1].strip()
        raise ModuleNotFoundError(
            "Missing required demo dependencies: "
            f"{missing_packages}. "
            f"Run: pip install {missing_packages.replace(',', ' ')}"
        )

    if "BACKEND_IMPORT_ERROR:" in stderr_text:
        error_text = stderr_text.split("BACKEND_IMPORT_ERROR:", 1)[1].strip()
        raise RuntimeError(
            f"Backend import failed under {python_executable}: {error_text}"
        )

    raise RuntimeError(
        f"Backend import failed under {python_executable}: {stderr_text}"
    )


def wait_for_backend(
    health_url: str,
    attempts: int = DEFAULT_WAIT_ATTEMPTS,
    interval_seconds: int = DEFAULT_WAIT_INTERVAL_SECONDS,
    urlopen: Callable[..., object] = urlopen,
    sleep: Callable[[float], None] = time.sleep,
) -> bool:
    for _ in range(attempts):
        try:
            response = urlopen(health_url, timeout=5)
            close = getattr(response, "close", None)
            if callable(close):
                close()
            return True
        except (OSError, URLError, HTTPError):
            sleep(interval_seconds)
    return False


def build_backend_command(python_executable: str) -> list[str]:
    return [
        python_executable,
        "-m",
        "uvicorn",
        "travel_backend:app",
        "--host",
        BACKEND_HOST,
        "--port",
        str(BACKEND_PORT),
    ]


def build_frontend_command(python_executable: str) -> list[str]:
    return [
        python_executable,
        "-m",
        "streamlit",
        "run",
        "travel_frontend.py",
        "--server.port",
        str(FRONTEND_PORT),
        "--server.headless",
        "true",
    ]


def launch_demo(
    project_root: Path,
    python_executable: str,
    popen: Callable[..., object] = subprocess.Popen,
    wait_for_backend: Callable[..., bool] = wait_for_backend,
    open_browser: Callable[[str], None] = webbrowser.open,
    validate_state: Callable[[Path], None] = validate_project_state,
) -> None:
    validate_state(project_root)

    popen(
        build_backend_command(python_executable),
        cwd=str(project_root),
        creationflags=WINDOWS_NEW_CONSOLE,
    )

    if not wait_for_backend(BACKEND_HEALTH_URL):
        raise RuntimeError(f"Backend did not become ready: {BACKEND_HEALTH_URL}")

    popen(
        build_frontend_command(python_executable),
        cwd=str(project_root),
        creationflags=WINDOWS_NEW_CONSOLE,
    )
    open_browser(FRONTEND_URL)


def main() -> int:
    project_root = Path(__file__).resolve().parent
    python_executable = choose_python_executable(
        project_root=project_root,
        current_python=sys.executable,
        env=dict(os.environ),
    )

    try:
        validate_project_state(project_root)
        validate_python_environment(project_root, python_executable)
        launch_demo(project_root=project_root, python_executable=python_executable)
    except FileNotFoundError as exc:
        print(f"[run_demo] {exc}", file=sys.stderr)
        return 1
    except ModuleNotFoundError as exc:
        print(f"[run_demo] {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"[run_demo] {exc}", file=sys.stderr)
        return 1

    print(f"[run_demo] Backend: {BACKEND_HEALTH_URL}")
    print(f"[run_demo] Frontend: {FRONTEND_URL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
