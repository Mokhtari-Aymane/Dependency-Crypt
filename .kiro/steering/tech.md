Python 3.11+ ONLY. Never write JavaScript, HTML or CSS. Never use unsafe_allow_html.
UI: Streamlit only. Use native Streamlit elements (st.header, st.subheader, st.info,
st.success, st.warning, st.progress, st.metric, st.dataframe, st.graphviz_chart, etc.).
Data files are JSON.
Tests: pytest and hypothesis (property-based tests for the skeleton).
Keep dependencies minimal. Type hints and docstrings on public functions.
Windows-friendly: build file paths with pathlib.Path(__file__), never hand-typed backslashes.
The root requirements.txt contains only what the deployed apps need (streamlit).
Test dependencies go in requirements-dev.txt.
