"""app-two — Haunted Project Planner.

A CPM dashboard for project task graphs. All graph logic is delegated
exclusively to the ``skeleton`` public API.
"""

from __future__ import annotations

import pathlib
import sys
from datetime import datetime

import pandas as pd
import streamlit as st
from streamlit_local_storage import LocalStorage

_root = pathlib.Path(__file__).parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

import skeleton
from halloween_ui.theme import decoration_markup, inject_theme

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Haunted Mansion Planner",
    page_icon="🕯️",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.html(inject_theme("mansion"))
st.html(decoration_markup("mansion"))
st.title("🕯️ Haunted Mansion Planner")
st.caption("A candlelit ritual plan for every project step.")

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
st.sidebar.subheader("🕯️ Mansion start chamber")
graph: skeleton.Graph | None = None
if "tasks" not in st.session_state:
    st.session_state["tasks"] = []
if "tasks_restore_attempted" not in st.session_state:
    st.session_state["tasks_restore_attempted"] = False
if "tasks_saved_status" not in st.session_state:
    st.session_state["tasks_saved_status"] = "Not saved yet"

browser_storage = LocalStorage(key="dependency_crypt_project")
if not st.session_state["tasks_restore_attempted"]:
    st.session_state["tasks_restore_attempted"] = True
    saved_text = browser_storage.getItem("dependency_crypt_project")
    if st.session_state["tasks"] == [] and saved_text:
        restored = skeleton.deserialize_rows(saved_text)
        if restored:
            st.session_state["tasks"] = restored
            st.session_state["tasks_saved_status"] = "Saved in this browser"
        else:
            st.sidebar.info("🧙 Saved project data could not be restored.")

st.sidebar.header("💾 Browser ritual")
if st.sidebar.button("Save in this browser"):
    browser_storage.setItem(
        "dependency_crypt_project",
        skeleton.serialize_rows(st.session_state["tasks"]),
        key="save_project",
    )
    st.session_state["tasks_saved_status"] = (
        f"Saved in this browser at {datetime.now().strftime('%H:%M')}"
    )
    st.sidebar.toast("Project ritual saved in this browser.", icon="💾")
if st.sidebar.button("Forget saved data"):
    browser_storage.deleteItem(
        "dependency_crypt_project",
        key="forget_project",
    )
    st.session_state["tasks_saved_status"] = "Not saved yet"
    st.sidebar.toast("Saved project data was forgotten.", icon="👻")
st.sidebar.caption(st.session_state["tasks_saved_status"])
st.sidebar.caption(
    "Saved only on this device and browser. "
    "Clearing your browser data deletes it."
)

if graph is None and st.session_state["tasks"]:
    try:
        graph = skeleton.Graph(st.session_state["tasks"])
    except skeleton.CycleError as exc:
        loop = " → ".join(exc.cycle)
        st.error(f"Cursed plan detected — circular dependency: {loop}")
        st.stop()
    except Exception as exc:
        st.error(f"Could not load task data: {exc}")
        st.stop()

if graph is None:
    st.header("🏚️ My haunted project")
    st.info(
        "Nothing here yet. Add your first project step in the form, "
        "then save the ritual in the sidebar."
    )
    st.divider()
    st.subheader("Project analysis")
    st.info(
        "Nothing here yet. Project length, critical path, schedule, "
        "what-if analysis, and explanation will appear after you add steps."
    )

st.header("🏚️ My haunted project")
st.caption("Summon a project step and choose steps that must come first.")
with st.container(border=True):
    with st.form("add_project_step", clear_on_submit=True):
        step_name = st.text_input("Step name (required)")
        duration = st.number_input(
            "Duration in days (required, above 0)",
            min_value=0.0,
            value=0.0,
            step=0.5,
        )
        dependency_labels = {
            f"{row['name']} ({row['id']})": row["id"]
            for row in st.session_state["tasks"]
        }
        selected_labels = st.multiselect(
            "Dependencies (optional)",
            options=list(dependency_labels),
        )
        submitted = st.form_submit_button("🕯️ Summon a project step")

if submitted:
    errors = skeleton.validate_new_item(
        step_name,
        duration,
        {row["name"] for row in st.session_state["tasks"]},
    )
    if errors:
        for error in errors:
            st.error(f"🩸 {error}")
    else:
        needs = [dependency_labels[label] for label in selected_labels]
        st.session_state["tasks"] = skeleton.add_item(
            st.session_state["tasks"],
            step_name.strip(),
            float(duration),
            needs,
        )
        st.toast(f"🕯️ {step_name.strip()} joined the mansion ritual.", icon="🏚️")
        st.rerun()

st.divider()
st.subheader("⚰️ Project steps in the crypt")
if not st.session_state["tasks"]:
    st.info(
        "🪦 The crypt is empty. Summon your first project step above, "
        "then save the ritual in the sidebar."
    )
else:
    header = st.columns([3, 1, 4, 1])
    header[0].write("**🪦 Step**")
    header[1].write("**🕰️ Days**")
    header[2].write("**🔗 Dependencies**")
    header[3].write("")
    for row in st.session_state["tasks"]:
        cols = st.columns([3, 1, 4, 1])
        with cols[0]:
            st.write(row["name"])
        with cols[1]:
            st.write(row["weight"])
        with cols[2]:
            names = [
                next((candidate["name"] for candidate in st.session_state["tasks"] if candidate["id"] == dep), dep)
                for dep in row.get("needs", [])
            ]
            st.write(", ".join(names))
        with cols[3]:
            if st.button("⚰️ Banish", key=f"delete_task_{row['id']}"):
                dependents = skeleton.dependents_of(st.session_state["tasks"], row["id"])
                if dependents:
                    names = [
                        candidate["name"]
                        for candidate in st.session_state["tasks"]
                        if candidate["id"] in dependents
                    ]
                    st.warning(
                        "🩸 This step is guarded; it is required by "
                        + ", ".join(names)
                        + ". Banish those steps first."
                    )
                else:
                    st.session_state["tasks"] = skeleton.remove_item(
                        st.session_state["tasks"],
                        row["id"],
                    )
                    st.toast(f"⚰️ {row['name']} was banished.", icon="👻")
                    st.rerun()

if graph is None:
    st.stop()

# ---------------------------------------------------------------------------
# Run analysis fresh on every rerun
# ---------------------------------------------------------------------------
report: skeleton.Report = skeleton.analyze(graph)

schedule_key = tuple(
    (
        iid,
        report.earliest_start[iid],
        report.earliest_finish[iid],
        report.slack[iid],
    )
    for iid in skeleton.topological_order(graph)
)
if st.session_state.get("project_schedule_key") != schedule_key:
    st.session_state["project_schedule_key"] = schedule_key
    st.balloons()

# Convenience helpers
def task_name(item_id: str) -> str:
    return graph.items[item_id].name

def fmt_days(d: float) -> str:
    return f"{d:g} d"

# ---------------------------------------------------------------------------
# Header row
# ---------------------------------------------------------------------------
st.header("🕯️ The mansion dashboard")
st.caption("Project length, cursed tasks, and breathing room at a glance.")

col_m1, col_m2, col_m3, col_m4 = st.columns(4)
col_m1.metric("Total project length", fmt_days(report.total_duration))
col_m2.metric("The cursed path (critical tasks)", len(report.critical))
col_m3.metric("Total tasks", len(graph.items))
col_m4.metric(
    "Slack-free tasks (no breathing room)",
    sum(1 for v in report.slack.values() if v == 0.0),
    help="Tasks with zero float — any delay extends the project.",
)

st.divider()

# ---------------------------------------------------------------------------
# Section 1 — Critical path & graph
# ---------------------------------------------------------------------------
left_col, right_col = st.columns([1, 1], gap="large")

with left_col:
    with st.container(border=True):
        st.subheader("🩸 The cursed path (critical path)")
        st.caption(
            "Every task here must finish on time. A single-day slip on any of "
            "them pushes the project end date by one day."
        )
        path_names = " → ".join(task_name(iid) for iid in report.critical)
        st.info(path_names)

    with st.container(border=True):
        st.subheader("👹 Gatekeepers (bottlenecks)")
        bt_scores = [
            (skeleton.bottleneck(graph, iid), task_name(iid))
            for iid in graph.items
        ]
        bt_scores.sort(key=lambda t: (-t[0], t[1]))
        top_bt = [(sc, nm) for sc, nm in bt_scores if sc > 0][:5]
        if not top_bt:
            st.caption("No task blocks another.")
        else:
            for sc, nm in top_bt:
                bar_pct = int(sc / top_bt[0][0] * 100)
                st.write(f"**{nm}** — blocks {sc} task(s)")
                st.progress(bar_pct)

with right_col:
    with st.container(border=True):
        st.subheader("🕸️ The ritual graph")
        st.caption("Critical tasks highlighted; green edges are ritual links.")
        try:
            palette = {
                "background": "#10061A",
                "node_fill": "#171F16",
                "node_border": "#7ABF55",
                "node_text": "#FFF4E5",
                "highlight_fill": "#A41313",
                "highlight_border": "#FF8A1F",
                "edge": "#7ABF55",
                "loop": "#FF4D4D",
            }
            dot_src = skeleton.to_dot(
                graph,
                highlight=set(report.critical),
                palette=palette,
            )
            st.graphviz_chart(dot_src, use_container_width=True)
        except Exception as exc:
            st.error(f"Could not render graph: {exc}")

st.divider()

# ---------------------------------------------------------------------------
# Section 2 — Schedule table
# ---------------------------------------------------------------------------
st.subheader("📜 The full schedule")
st.caption(
    "Start and finish are in days from project start. "
    "Float is the number of days a task can slip without affecting the end date."
)

topo_order = skeleton.topological_order(graph)
table_rows = []
for iid in topo_order:
    is_crit = iid in report.critical
    table_rows.append({
        "Task": task_name(iid),
        "Owner": graph.items[iid].meta.get("owner", "—"),
        "Duration (d)": float(graph.items[iid].weight),
        "Start (d)": report.earliest_start[iid],
        "Finish (d)": report.earliest_finish[iid],
        "Float (d)": report.slack[iid],
        "Critical": "🔴 Yes" if is_crit else "·  No",
    })

df = pd.DataFrame(table_rows)
st.dataframe(
    df.style.format({"Start (d)": "{:g}", "Finish (d)": "{:g}", "Float (d)": "{:g}"}),
    use_container_width=True,
    hide_index=True,
)

st.divider()

# ---------------------------------------------------------------------------
# Section 3 — What-if analysis
# ---------------------------------------------------------------------------
st.subheader("🔮 What-if ritual: delay a step")
st.caption("Pick a task and add extra days to see how it affects the project end date.")

wi_col1, wi_col2 = st.columns([1, 1], gap="large")

with wi_col1:
    all_ids_sorted = sorted(graph.items.keys(), key=task_name)
    name_to_id = {task_name(iid): iid for iid in all_ids_sorted}

    wi_task_name = st.selectbox(
        "Task to delay",
        options=[task_name(iid) for iid in all_ids_sorted],
        index=all_ids_sorted.index(report.critical[0]) if report.critical else 0,
    )
    wi_task_id = name_to_id[wi_task_name]

    wi_extra = st.slider(
        "Extra days of delay",
        min_value=1,
        max_value=30,
        value=5,
    )

with wi_col2:
    old_dur, new_dur = skeleton.delay_effect(graph, wi_task_id, float(wi_extra))
    delta = new_dur - old_dur
    task_slack = report.slack.get(wi_task_id, 0.0)
    absorbed = delta == 0.0

    res_col_a, res_col_b = st.columns(2)
    res_col_a.metric("Project length before", fmt_days(old_dur))
    res_col_b.metric(
        "Project length after",
        fmt_days(new_dur),
        delta=f"+{fmt_days(delta)}" if delta > 0 else "no change",
        delta_color="inverse",
    )

    if absorbed:
        st.success(
            f"The {wi_extra}-day delay on {wi_task_name} is fully absorbed by "
            f"its {task_slack:g}-day float — the project end date does not change."
        )
    else:
        st.warning(
            f"The project end date moves from {fmt_days(old_dur)} to "
            f"{fmt_days(new_dur)} — a slip of {fmt_days(delta)}."
        )

st.divider()

# ---------------------------------------------------------------------------
# Section 4 — Why is this task critical (or not)?
# ---------------------------------------------------------------------------
st.subheader("🕯️ Why is this task cursed (or free)?")

ex_col1, ex_col2 = st.columns([1, 2], gap="large")

with ex_col1:
    ex_all_sorted = sorted(graph.items.keys(), key=task_name)
    ex_task_name = st.selectbox(
        "Choose a task to explain",
        options=[task_name(iid) for iid in ex_all_sorted],
        index=ex_all_sorted.index(report.critical[0]) if report.critical else 0,
        key="explain_select",
    )
    ex_task_id = {task_name(iid): iid for iid in ex_all_sorted}[ex_task_name]

with ex_col2:
    ex_text = skeleton.explain(graph, ex_task_id)
    es = report.earliest_start[ex_task_id]
    ef = report.earliest_finish[ex_task_id]
    sl = report.slack[ex_task_id]
    bt = skeleton.bottleneck(graph, ex_task_id)
    risk = graph.items[ex_task_id].meta.get("risk", "—")
    owner = graph.items[ex_task_id].meta.get("owner", "—")

    st.info(
        f"{ex_task_name}\n\n"
        f"🔍 {ex_text}\n\n"
        f"📅 Scheduled days {es:g} – {ef:g}  |  "
        f"⏳ Float: {sl:g} d  |  "
        f"🔗 Blocks {bt} task(s)\n"
        f"👤 Owner: {owner}  |  ⚠️ Risk: {risk}"
    )
