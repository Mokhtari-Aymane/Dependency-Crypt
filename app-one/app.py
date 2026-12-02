"""app-one - Course Prerequisite Explorer."""

from __future__ import annotations

import pathlib
import sys
from datetime import datetime

import streamlit as st
from streamlit_local_storage import LocalStorage

_root = pathlib.Path(__file__).parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

import skeleton
from halloween_ui.theme import decoration_markup, inject_theme

st.set_page_config(page_title="Haunted Library", page_icon="🎃", layout="wide")
st.html(inject_theme("library"))
st.html(decoration_markup("library"))
st.title("🎃 Haunted Library")
st.caption("Where courses become spells in the university spellbook.")

if "courses" not in st.session_state:
    st.session_state["courses"] = []
if "courses_active_start" not in st.session_state:
    st.session_state["courses_active_start"] = "Empty (start from scratch)"
if "courses_restore_attempted" not in st.session_state:
    st.session_state["courses_restore_attempted"] = False
if "courses_saved_status" not in st.session_state:
    st.session_state["courses_saved_status"] = "Not saved yet"

browser_storage = LocalStorage(key="dependency_crypt_courses")
if not st.session_state["courses_restore_attempted"]:
    st.session_state["courses_restore_attempted"] = True
    saved_text = browser_storage.getItem("dependency_crypt_courses")
    if st.session_state["courses"] == [] and saved_text:
        restored = skeleton.deserialize_rows(saved_text)
        if restored:
            st.session_state["courses"] = restored
            st.session_state["courses_saved_status"] = "Saved in this browser"
        else:
            st.sidebar.info("🧙 Saved course data could not be restored.")

st.sidebar.header("💾 Browser spellbook")
if st.sidebar.button("Save in this browser"):
    browser_storage.setItem(
        "dependency_crypt_courses",
        skeleton.serialize_rows(st.session_state["courses"]),
        key="save_courses",
    )
    st.session_state["courses_saved_status"] = (
        f"Saved in this browser at {datetime.now().strftime('%H:%M')}"
    )
    st.sidebar.toast("Course spellbook saved in this browser.", icon="💾")
if st.sidebar.button("Forget saved data"):
    browser_storage.deleteItem(
        "dependency_crypt_courses",
        key="forget_courses",
    )
    st.session_state["courses_saved_status"] = "Not saved yet"
    st.sidebar.toast("Saved course data was forgotten.", icon="👻")
st.sidebar.caption(st.session_state["courses_saved_status"])
st.sidebar.caption(
    "Saved only on this device and browser. "
    "Clearing your browser data deletes it."
)

rows = st.session_state["courses"]
graph: skeleton.Graph | None = None
if rows:
    try:
        graph = skeleton.Graph(rows)
    except skeleton.CycleError as exc:
        st.error(
            f"Circular dependency cycle detected: {' → '.join(exc.cycle)}"
        )
        st.stop()
    except Exception as exc:
        st.error(f"Could not build the course graph: {exc}")
        st.stop()

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📚 Spellbook courses",
    "🧭 Spell path",
    "🕯️ Semester plan",
    "👻 Gatekeepers",
    "🕸️ Graph",
])

with tab1:
    st.subheader("📚 The course spellbook")
    st.caption("Add courses, their credits, and the courses they require.")
    with st.container(border=True):
        with st.form("add_course_form", clear_on_submit=True):
            name = st.text_input("Course name (required)", max_chars=100)
            credits = st.number_input("Credits (required, above 0)", min_value=0.0, value=0.0, step=0.5)
            prerequisite_labels = {
                f"{row['name']} ({row['id']})": row["id"] for row in rows
            }
            selected_labels = st.multiselect(
                "Prerequisites (optional)",
                options=list(prerequisite_labels),
            )
            submitted = st.form_submit_button("🧙 Summon a course")

    if submitted:
        existing_names = {row["name"] for row in rows}
        errors = skeleton.validate_new_item(name, credits, existing_names)
        if errors:
            for error in errors:
                st.error(f"🔮 {error}")
        else:
            needs = [prerequisite_labels[label] for label in selected_labels]
            st.session_state["courses"] = skeleton.add_item(
                rows,
                name.strip(),
                1.0,
                needs,
                credits=float(credits),
            )
            st.toast(f"📚 {name.strip()} has joined the spellbook.", icon="🎃")
            st.rerun()

    st.divider()
    st.subheader("🗂️ Courses in the crypt")
    if not rows:
        st.info(
            "🪦 The crypt is empty. Summon your first course above, "
            "then save the spellbook in the sidebar."
        )
    else:
        header = st.columns([3, 1.2, 4, 1])
        header[0].write("**📖 Course**")
        header[1].write("**🔢 Credits**")
        header[2].write("**🧩 Prerequisites**")
        header[3].write("")
        for row in rows:
            cols = st.columns([3, 1.2, 4, 1])
            with cols[0]:
                st.write(row["name"])
            with cols[1]:
                st.write(row.get("meta", {}).get("credits", 0))
            with cols[2]:
                names = [
                    next((candidate["name"] for candidate in rows if candidate["id"] == dep), dep)
                    for dep in row.get("needs", [])
                ]
                st.write(", ".join(names))
            with cols[3]:
                if st.button("🪄 Banish", key=f"delete_course_{row['id']}"):
                    dependents = skeleton.dependents_of(rows, row["id"])
                    if dependents:
                        dependent_names = [
                            candidate["name"]
                            for candidate in rows
                            if candidate["id"] in dependents
                        ]
                        st.warning(
                            "🧟 This course is guarded: it is required by "
                            + ", ".join(dependent_names)
                            + ". Banish those courses first."
                        )
                    else:
                        st.session_state["courses"] = skeleton.remove_item(rows, row["id"])
                        st.toast(f"🪦 {row['name']} was banished.", icon="👻")
                        st.rerun()

if graph is None:
    for tab in (tab2, tab3, tab4, tab5):
        with tab:
            st.info("Add courses in the 'My courses' tab to use this analysis.")
    st.stop()

def course_name(item_id: str) -> str:
    return graph.items[item_id].name

with tab2:
    st.subheader("🧭 The spell path (prerequisite courses)")
    st.caption("The courses you must complete before this one.")
    sorted_ids = sorted(graph.items.keys(), key=course_name)
    id_to_label = {iid: graph.items[iid].name for iid in sorted_ids}
    label_to_id = {name: iid for iid, name in id_to_label.items()}
    chosen_label = st.selectbox(
        "Choose a course",
        ["— select a course —"] + [id_to_label[iid] for iid in sorted_ids],
    )
    if chosen_label == "— select a course —":
        st.info("Select a course above to see what you need to complete first.")
    else:
        prereq_ids = skeleton.ancestors(graph, label_to_id[chosen_label])
        if not prereq_ids:
            st.success(f"**{chosen_label}** has no prerequisites — you can take it right away!")
            st.write("**Total prerequisite credits:** 0")
        else:
            ordered = [iid for iid in skeleton.topological_order(graph) if iid in prereq_ids]
            for iid in ordered:
                credits = graph.items[iid].meta.get("credits", 0)
                st.write(f"- {graph.items[iid].name} ({credits} credit(s))")
            total = sum(graph.items[iid].meta.get("credits", 0) for iid in ordered)
            st.write(f"**Total prerequisite credits: {total}**")

with tab3:
    st.subheader("🕯️ Semester spellplan")
    st.caption("A semester plan groups courses within a credit limit.")
    credit_limit = st.slider("Maximum credits per semester", 1, 30, 15)
    try:
        periods = skeleton.plan(
            graph,
            capacity=credit_limit,
            cost=lambda item: item.meta.get("credits", 1),
        )
    except skeleton.PlanError as exc:
        st.error(f"The credit limit is too low: {exc}.")
        periods = []
    if not periods:
        st.info("No semesters could be planned with the current credit limit.")
    else:
        for semester, period in enumerate(periods, 1):
            credits = sum(graph.items[iid].meta.get("credits", 1) for iid in period)
            with st.expander(f"Semester {semester} — {credits} credits", expanded=True):
                for iid in period:
                    st.write(f"- **{graph.items[iid].name}**")
        if "app_one_balloons_periods" not in st.session_state:
            st.session_state["app_one_balloons_periods"] = periods
            st.balloons()
        elif st.session_state["app_one_balloons_periods"] != periods:
            st.session_state["app_one_balloons_periods"] = periods
            st.balloons()

with tab4:
    st.subheader("👻 Gatekeepers (bottleneck courses)")
    st.caption("A gatekeeper is a course that blocks many other courses.")
    entries = [
        (skeleton.bottleneck(graph, iid), graph.items[iid].name)
        for iid in graph.items
        if skeleton.bottleneck(graph, iid) > 0
    ]
    entries.sort(key=lambda entry: (-entry[0], entry[1]))
    if not entries:
        st.info("No course blocks any other course.")
    else:
        for score, name in entries:
            st.write(f"**{name}** — blocks {score} course(s)")

with tab5:
    st.subheader("🕸️ The haunted course map")
    st.caption("Purple is spellbound; orange marks highlighted courses.")
    try:
        palette = {
            "background": "#10061A",
            "node_fill": "#24112F",
            "node_border": "#FF8A1F",
            "node_text": "#FFF4E5",
            "highlight_fill": "#FF8A1F",
            "highlight_border": "#FF4D4D",
            "edge": "#B56AFF",
            "loop": "#FF4D4D",
        }
        st.graphviz_chart(
            skeleton.to_dot(graph, palette=palette),
            use_container_width=True,
        )
    except Exception as exc:
        st.error(f"Could not render the course map: {exc}")
