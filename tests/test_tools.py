import os
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.tools.calculator import calculate
from src.tools import file_tools


def test_calculate_basic():
    assert calculate("2 + 2") == "4"
    assert calculate("10 * 5 - 3") == "47"
    assert calculate("(2 + 3) * 4") == "20"


def test_calculate_division():
    assert calculate("9 / 2") == "4.5"
    assert calculate("9 // 2") == "4"


def test_calculate_rejects_unsafe_input():
    result = calculate("__import__('os').system('echo hi')")
    assert "Error" in result


def test_calculate_invalid_expression():
    result = calculate("2 +")
    assert "Error" in result


def test_file_tools_sandboxing(tmp_path, monkeypatch):
    monkeypatch.setattr(file_tools, "WORKSPACE_DIR", str(tmp_path))
    (tmp_path / "hello.txt").write_text("hello world")

    assert file_tools.read_file("hello.txt") == "hello world"
    assert "not found" in file_tools.read_file("missing.txt")
    assert "not allowed" in file_tools.read_file("../../etc/passwd")


def test_list_files(tmp_path, monkeypatch):
    monkeypatch.setattr(file_tools, "WORKSPACE_DIR", str(tmp_path))
    (tmp_path / "a.txt").write_text("a")
    (tmp_path / "b.txt").write_text("b")

    listing = file_tools.list_files(".")
    assert "a.txt" in listing and "b.txt" in listing


@patch("src.tools.web_search.requests.post")
def test_web_search_handles_network_error(mock_post):
    import requests

    mock_post.side_effect = requests.RequestException("network down")
    from src.tools.web_search import web_search

    result = web_search("python programming")
    assert "Error" in result
