"""Compatibility entry point. Run the maintained suite with: python -m pytest -v"""

if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main(["-v"]))
