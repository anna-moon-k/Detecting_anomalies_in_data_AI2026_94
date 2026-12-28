import subprocess
import sys

import detecting_anomalies
from detecting_anomalies.__main__ import main


def test_package_importable() -> None:
    """Проверяет, что пакет успешно импортируется как модуль."""
    assert detecting_anomalies is not None


def test_main_function_accessible() -> None:
    """Проверяет, что функция main импортируется и доступна для вызова."""
    assert main is not None
    assert callable(main)


def test_isolated_import_like_reviewer() -> None:
    """Симулирует проверку проверяющего в отдельном процессе Python."""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import detecting_anomalies; "
            "from detecting_anomalies.__main__ import main; assert callable(main)",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Ошибка импорта: {result.stderr}"
