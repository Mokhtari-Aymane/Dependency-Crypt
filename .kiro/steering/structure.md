skeleton/   reusable core package. NO Streamlit or UI code. Pure functions.
            Never mention courses or tasks in it: apps give meaning to the data.
            Current size: ~800 lines across _models.py, _algorithms.py, _export.py, __init__.py.
app-one/    Course Explorer (imports skeleton, never the reverse)
app-two/    Project Planner (imports skeleton, never the reverse)
tests/      pytest + hypothesis
Every app.py must start by adding the repo root to sys.path (using Path(__file__)
and its parent folder) before importing skeleton.
