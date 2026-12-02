# Feature: course-prerequisite-explorer

import sys
import json
import importlib
from pathlib import Path
from unittest.mock import MagicMock, patch, call
from types import ModuleType

import pytest

# Ensure skeleton is importable
_root = Path(__file__).parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

import skeleton


def test_apps_start_with_empty_session_and_optional_samples() -> None:
    root = Path(__file__).parent.parent
    app_one = (root / "app-one" / "app.py").read_text(encoding="utf-8")
    app_two = (root / "app-two" / "app.py").read_text(encoding="utf-8")

    assert 'st.session_state["courses"] = []' in app_one
    assert "dependency_crypt_courses" in app_one
    assert "Save in this browser" in app_one
    assert "Forget saved data" in app_one
    assert "file_uploader" not in app_one
    assert "download_button" not in app_one

    assert 'st.session_state["tasks"] = []' in app_two
    assert "dependency_crypt_project" in app_two
    assert "Save in this browser" in app_two
    assert "Forget saved data" in app_two
    assert "file_uploader" not in app_two
    assert "download_button" not in app_two

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def make_st_mock():
    """Create a mock streamlit module with the common functions."""
    st = MagicMock()
    # sidebar is a sub-object
    st.sidebar = MagicMock()
    # tabs returns a context manager that yields mock objects
    tab_mocks = [MagicMock() for _ in range(4)]
    for tab in tab_mocks:
        tab.__enter__ = lambda self: self
        tab.__exit__ = MagicMock(return_value=False)
    st.tabs.return_value = tab_mocks
    return st


@pytest.fixture
def mock_st():
    """Patch streamlit for unit tests."""
    st_mock = make_st_mock()
    with patch.dict(sys.modules, {"streamlit": st_mock}):
        yield st_mock
