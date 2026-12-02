# Requirements Document

## Introduction

The Course Prerequisite Explorer is a Streamlit web application (`app-one`) that lets students explore a course dependency graph interactively. It loads course data from one of two built-in JSON files or from a user-uploaded file, then visualises prerequisite paths, semester plans, bottleneck analysis, and the full course graph. All graph logic is delegated exclusively to the `skeleton` package's public API; the application contains no reimplementation of graph algorithms.

## Glossary

- **App**: The Streamlit application (`app-one`).
- **Course**: A single node in the dependency graph, represented as a `skeleton.Item` with `weight=1` and credits stored in `item.meta["credits"]`.
- **Graph**: A `skeleton.Graph` instance built from course data.
- **Prerequisite**: A course that must be completed before another course can be taken (expressed via `needs`).
- **CycleError**: The `skeleton.CycleError` exception raised when the loaded data contains a circular dependency; carries the cycle path on its `cycle` attribute.
- **Semester**: One period in the output of `skeleton.plan`, representing a set of courses that can be taken together within a credit limit.
- **Bottleneck Score**: The count returned by `skeleton.bottleneck(graph, item_id)` — how many courses are transitively blocked by a given course.
- **Normal Sample**: The built-in file `app-one/courses.json` containing a valid, cycle-free course graph.
- **Cursed Sample**: The built-in file `app-one/courses_cursed.json` containing a course graph with a dependency cycle.
- **Skeleton**: The `skeleton` package imported as a dependency; its public API is the only permitted source of graph logic.

---

## Requirements

### Requirement 1: Data Source Selection

**User Story:** As a student, I want to choose which course data to explore, so that I can try sample datasets or upload my own.

#### Acceptance Criteria

1. THE `App` SHALL display a sidebar that presents exactly three mutually exclusive data-source options: "Normal sample", "Cursed sample", and "Upload your own JSON file"; selecting a new option clears any previously loaded `Graph` and resets the tab area.
2. WHEN the user selects "Normal sample", THE `App` SHALL load course data from `app-one/courses.json`.
3. WHEN the user selects "Cursed sample", THE `App` SHALL load course data from `app-one/courses_cursed.json`.
4. WHEN the user selects "Upload your own JSON file", THE `App` SHALL present a file-upload control that accepts `.json` files.
5. WHEN a JSON file is uploaded, THE `App` SHALL attempt to build a `Graph` from that file's contents using `skeleton.Graph`.
6. IF no file has been uploaded yet when the upload option is selected, THE `App` SHALL display a prompt instructing the user to upload a file and render no tabs until a file is provided.
7. IF the uploaded file cannot be parsed as JSON or causes `skeleton.Graph` to raise any exception other than `skeleton.CycleError`, THE `App` SHALL display an error message indicating the file is invalid, render no tabs, and preserve the file-upload control so the user can upload a different file.

---

### Requirement 2: Cycle Detection and Error Display

**User Story:** As a student, I want a clear warning when the data is broken, so that I understand why no results are shown.

#### Acceptance Criteria

1. WHEN building a `Graph` raises `skeleton.CycleError`, THE `App` SHALL display an error message using a full-width error-styled component (such as `st.error`) that includes the text "cycle detected" and lists the cycle path from `CycleError.cycle` as course ids joined by " → ", with the first course id repeated at the end to show the cycle closes (e.g. `A → B → C → A`).
2. WHEN a `CycleError` is raised, THE `App` SHALL render no tabs.
3. IF a `CycleError` is raised, THEN THE `App` SHALL catch the exception internally and SHALL NOT propagate it as an unhandled error or crash.
4. IF the loaded data contains no `CycleError`, THEN THE `App` SHALL render all four tabs (Tab 1: Path to a Course, Tab 2: Semester Plan, Tab 3: Bottlenecks, Tab 4: Graph View).

---

### Requirement 3: Tab 1 — Path to a Course

**User Story:** As a student, I want to see which courses I must complete before a chosen course, so that I can plan my studies.

#### Acceptance Criteria

1. WHEN Tab 1 is active, THE `App` SHALL display a dropdown containing every course name in the graph, sorted alphabetically.
2. WHEN Tab 1 is active and no course has been selected from the dropdown, THE `App` SHALL display a prompt instructing the user to select a course, and SHALL display no prerequisite list and no credit count.
3. WHEN the user selects a course from the dropdown, THE `App` SHALL call `skeleton.ancestors(graph, item_id)` to retrieve all prerequisite course ids.
4. WHEN the user selects a course from the dropdown, THE `App` SHALL display the prerequisite courses as an ordered list where courses with no unmet prerequisites appear first and courses that depend on others appear after them, showing each course's name.
5. WHEN the user selects a course from the dropdown, THE `App` SHALL display the total credit count for the prerequisite courses, computed by summing `item.meta.get("credits", 0)` for each prerequisite course.
6. WHEN the selected course has no prerequisites, THE `App` SHALL display a message stating no prerequisites are required and show a total credit count of zero.
7. THE `App` SHALL use plain language in all labels and messages in Tab 1, with no technical terms such as "DAG", "node", "edge", or "topological".

---

### Requirement 4: Tab 2 — Semester Plan

**User Story:** As a student, I want to see my courses grouped into semesters that respect a credit limit, so that I can build a realistic schedule.

#### Acceptance Criteria

1. WHEN Tab 2 is active, THE `App` SHALL display an integer slider with a minimum of 1, a maximum of 30, and a default value of 15, labelled with plain-language text indicating it sets the maximum credits per semester.
2. WHEN Tab 2 is active, THE `App` SHALL call `skeleton.plan(graph, capacity=slider_value, cost=lambda item: item.meta.get("credits", 1))` using the current slider value and render the results immediately, including on first display before the slider is moved.
3. WHEN `skeleton.plan` returns a non-empty list of periods, THE `App` SHALL render each period as a labelled section (e.g. "Semester 1", "Semester 2") listing the course names for that period.
4. WHEN `skeleton.plan` returns an empty list, THE `App` SHALL display a message stating no semesters could be planned.
5. THE `App` SHALL display semesters in the order returned by `skeleton.plan`, without reordering.
6. THE `App` SHALL use plain language in all labels and messages in Tab 2, with no technical terms such as "DAG", "node", "edge", or "topological".

---

### Requirement 5: Tab 3 — Bottlenecks

**User Story:** As a student, I want to see which courses block the most other courses, so that I can prioritise completing them early.

#### Acceptance Criteria

1. WHILE Tab 3 is active, THE `App` SHALL call `skeleton.bottleneck(graph, item_id)` for every course in the graph to retrieve each course's bottleneck score.
2. WHILE Tab 3 is active, THE `App` SHALL display only courses whose bottleneck score is greater than zero.
3. WHILE Tab 3 is active, THE `App` SHALL list the displayed courses in descending order of bottleneck score, with ties broken alphabetically by course name in ascending order.
4. WHILE Tab 3 is active, THE `App` SHALL show each displayed course's name and its bottleneck score expressed as the count of courses it blocks, using plain language (e.g. "blocks N courses").
5. IF no course has a bottleneck score greater than zero, THEN THE `App` SHALL display a message stating no course blocks another.
6. THE `App` SHALL use plain language in all labels and messages in Tab 3, with no technical terms such as "DAG", "node", "edge", or "topological".

---

### Requirement 6: Tab 4 — Graph View

**User Story:** As a student, I want to see a visual diagram of the course relationships, so that I can understand the overall structure at a glance.

#### Acceptance Criteria

1. WHILE Tab 4 is active, THE `App` SHALL call `skeleton.to_dot(graph)` without a highlight argument to obtain a DOT string.
2. WHILE Tab 4 is active, THE `App` SHALL render the DOT string using `st.graphviz_chart`.
3. THE `App` SHALL pass no highlight argument and apply no custom highlighting to the DOT output.
4. IF `skeleton.to_dot(graph)` raises an exception, THEN THE `App` SHALL display an error message indicating the graph could not be rendered and SHALL NOT crash.
5. THE `App` SHALL use plain language in all labels in Tab 4, with no technical terms such as "DAG", "node", "edge", or "topological".

---

### Requirement 7: Skeleton API Usage Constraints

**User Story:** As a maintainer, I want the application to use only the public API of the `skeleton` package, so that the app remains decoupled from internal implementation details.

#### Acceptance Criteria

1. THE `App` SHALL import graph functionality exclusively from the `skeleton` package's public API (`skeleton.Graph`, `skeleton.ancestors`, `skeleton.plan`, `skeleton.bottleneck`, `skeleton.to_dot`, `skeleton.CycleError`).
2. THE `App` SHALL NOT reimplement or duplicate any graph traversal, topological ordering, cycle detection, or planning logic.
3. THE `App` SHALL NOT modify any file within the `skeleton` package directory.
4. THE `App` SHALL use Streamlit as its sole UI framework and SHALL NOT import any other UI framework.
