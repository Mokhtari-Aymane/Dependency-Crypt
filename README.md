# 🕸️ Dependency Crypt

> A lean, reusable Python graph engine for Directed Acyclic Graphs (DAGs), topological sorting, and critical path analysis — built with **Kiro** for the **Kiroween Hackathon**.

---

## What is Dependency Crypt?

Dependency Crypt is a lightweight, pure-Python core engine (`skeleton/`) that solves complex sequencing and dependency problems. Instead of rewriting graph logic for every tool, it provides a robust, tested mathematical core that powers two completely different real-world applications:

- **app-one** — *The Cursed Curriculum*: a course prerequisite explorer that maps the dependencies between university courses and helps students plan a semester schedule.
- **app-two** — *Haunted Project Planner*: a critical-path method (CPM) dashboard for project task lists, with what-if delay analysis.

Both apps are pure Python + Streamlit frontends. All graph logic lives exclusively in `skeleton/`.

---

## 🗂️ Project Structure

```text
Dependency-Crypt/
├── skeleton/              # Reusable core: DAG engine, topological sort, CPM analysis
│   ├── __init__.py        # Public API surface
│   ├── _models.py         # Item, Graph, error hierarchy
│   ├── _algorithms.py     # topological_order, layers, ancestors, descendants,
│   │                      #   bottleneck, analyze, delay_effect, explain, plan
│   └── _export.py         # to_dot (Graphviz DOT output)
├── app-one/               # Course Prerequisite Explorer (Streamlit)
│   ├── app.py
│   ├── courses.json       # Sample curriculum
│   └── courses_cursed.json  # Sample with a cycle (for demo)
├── app-two/               # Haunted Project Planner (Streamlit)
│   ├── app.py
│   └── tasks.json         # Sample project task list
├── tests/                 # pytest + Hypothesis test suite
│   ├── test_models.py
│   ├── test_algorithms.py
│   ├── test_schedule.py
│   ├── test_plan.py
│   ├── test_validation.py
│   └── test_properties.py
├── .kiro/                 # Kiro specs, steering files, and automation hooks
├── requirements.txt       # Production dependencies (streamlit)
├── requirements-dev.txt   # Development dependencies (pytest, hypothesis)
├── pytest.ini             # Test configuration
└── README.md
```

---

## ⚙️ Installation (Windows PowerShell)

```powershell
# 1. Clone and enter the repo
git clone <repo-url>
cd Dependency-Crypt

# 2. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt -r requirements-dev.txt
```

---

## 🧪 Running the Tests

```powershell
python -m pytest
```

This runs all 190+ tests (unit + property-based) from the repo root. Expected output: all tests pass.

---

## 🚀 Running the Apps

Both commands must be run from the **repo root** (`Dependency-Crypt/`) with the virtual environment active.

**Course Prerequisite Explorer:**
```powershell
python -m streamlit run app-one/app.py
```

**Haunted Project Planner:**
```powershell
python -m streamlit run app-two/app.py
```

Streamlit will open the app in your browser automatically (default: http://localhost:8501).

---

## 🧠 Skeleton Public API

The `skeleton` package exposes the following names:

| Name | Kind | Description |
|---|---|---|
| `Item` | dataclass | A single node: `id`, `name`, `weight`, `needs`, `meta` |
| `Graph` | class | Validated DAG; raises `DuplicateIdError`, `UnknownDependencyError`, or `CycleError` on bad input |
| `Report` | dataclass | CPM analysis result (earliest/latest start & finish, slack, critical path) |
| `topological_order` | function | Kahn's algorithm; returns ids in dependency order |
| `layers` | function | Groups items into parallel-executable waves |
| `ancestors` | function | Transitive prerequisites of an item |
| `descendants` | function | Items that transitively depend on an item |
| `bottleneck` | function | Number of items blocked by a given item |
| `analyze` | function | Full CPM forward + backward pass; returns a `Report` |
| `delay_effect` | function | Shows how delaying one item changes total project duration |
| `explain` | function | Plain-language description of an item's schedule status |
| `plan` | function | Greedy capacity-constrained scheduler; returns periods |
| `to_dot` | function | Exports the graph as a Graphviz DOT string |

---

## ➕ Adding a Third App

You can build a new Streamlit app on top of `skeleton` in four steps:

1. **Create the directory** — `mkdir app-three` at the repo root.

2. **Create `app-three/app.py`** — Add the standard `sys.path` bootstrap at the top so Python can find `skeleton`:

```python
import pathlib, sys
_root = pathlib.Path(__file__).parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

import skeleton
```

3. **Build your domain** — `skeleton.Graph` accepts any list of `Item` dicts with `id`, `name`, `weight`, `needs`, and `meta` keys. Give them domain-specific meaning (e.g. recipes, build steps, syllabus modules).

4. **Call the algorithms** — Use `skeleton.topological_order`, `skeleton.analyze`, `skeleton.plan`, etc. Display results with native Streamlit widgets (`st.dataframe`, `st.graphviz_chart`, `st.metric`, `st.info`, etc.). Never use `unsafe_allow_html`.

5. **Run from the repo root:**

```powershell
python -m streamlit run app-three/app.py
```

No changes to `skeleton/` are needed or allowed.

---

## 📄 License

MIT — see [LICENSE](LICENSE).
