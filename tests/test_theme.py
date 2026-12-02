"""Safety and variant tests for the shared Halloween theme module."""

from halloween_ui.theme import inject_theme


def test_library_theme_is_safe_and_complete() -> None:
    theme = inject_theme("library")
    assert theme
    assert "<" + "script" not in theme.lower()
    assert "javascript:" not in theme.lower()
    assert "onclick" not in theme.lower()
    assert "onload" not in theme.lower()
    assert "@media (prefers-reduced-motion: reduce)" in theme


def test_mansion_theme_is_safe_and_complete() -> None:
    theme = inject_theme("mansion")
    assert theme
    assert "<" + "script" not in theme.lower()
    assert "javascript:" not in theme.lower()
    assert "onclick" not in theme.lower()
    assert "onload" not in theme.lower()
    assert "@media (prefers-reduced-motion: reduce)" in theme


def test_variants_differ() -> None:
    assert inject_theme("library") != inject_theme("mansion")
