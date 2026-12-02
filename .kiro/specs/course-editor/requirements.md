# Requirements Document

## Introduction

The course editor adds an interactive curriculum builder to app-one (Course Prerequisite Explorer). It lets users assemble their own course list directly in the browser — adding courses one at a time, deleting them, downloading the result — without ever writing JSON by hand. All graph analysis tabs continue to operate on the user-assembled curriculum. No changes are made to the skeleton package; all logic stays in app-one.

## Glossary

- **App**: the app-one Streamlit application (`app-one/app.py`).
- **Editor**: the module that contains course-editor logic (`app-one/editor.py`).
- **Course**: an Item whose `weight` is `1`, whose `meta` contains a `"credits"` key holding a positive integer, and whose `needs` contains ids of prerequisite courses.
- **Curriculum**: the ordered list of Courses held in `st.session_state` for the current browser session.
- **Course_Id**: a unique string identifier derived deterministically from a Course name and used as the Item `id`.
- **Prerequisite**: a Course whose id appears in the `needs` list of another Course.
- **Dependent**: a Course that lists a given Course as a Prerequisite.
- **Graph**: a `skeleton.Graph` built from the current Curriculum.
- **Starting_Point**: one of "Sample curriculum", "Empty curriculum", or "Upload JSON file".

---

## Requirements

### Requirement 1: Session-State Curriculum Persistence

**User Story:** As a student, I want my course list to survive Streamlit reruns, so that my work is not lost when I interact with the UI.

#### Acceptance Criteria

1. WHEN the App initialises AND the Curriculum key is not present in `st.session_state`, THE App SHALL load the Curriculum from the active Starting_Point's course data into `st.session_state`.
2. WHILE the App is running, THE App SHALL read and write the Curriculum exclusively through `st.session_state` so that reruns do not reset the course list.
3. WHEN a user selects a valid Starting_Point that differs from the currently active Starting_Point, THE App SHALL display a confirmation prompt before replacing the existing Curriculum.
4. IF the user confirms the Starting_Point change, THEN THE App SHALL replace the Curriculum in `st.session_state` with the full course list corresponding to the new Starting_Point.
5. IF the new Starting_Point has no associated course data, THEN THE App SHALL retain the existing Curriculum in `st.session_state` unchanged and display an error message indicating that no courses are available for the selected Starting_Point.
6. IF the user declines or dismisses the confirmation prompt, THEN THE App SHALL keep the existing Curriculum in `st.session_state` unchanged.

---

### Requirement 2: Starting-Point Selection

**User Story:** As a student, I want to choose whether to start from a sample, a blank slate, or my own JSON file, so that I can work from whatever baseline suits me.

#### Acceptance Criteria

1. THE App SHALL offer exactly three Starting_Point options in the sidebar: "Sample curriculum", "Empty curriculum", and "Upload JSON file".
2. WHEN the user selects "Sample curriculum", THE App SHALL replace the current Curriculum with the courses loaded from the built-in sample dataset (`app-one/courses.json`).
3. WHEN the user selects "Empty curriculum", THE App SHALL replace the current Curriculum with an empty list.
4. WHEN the user selects "Upload JSON file" and has not yet provided a file, THE App SHALL display a prompt message in the main area and suspend rendering of all curriculum tabs until a file is provided.
5. WHEN the user selects "Upload JSON file" and provides a file whose content is a valid JSON array where every item passes field validation, contains no duplicate IDs, and contains no unknown dependency references, THE App SHALL parse the file and replace the current Curriculum with the parsed courses.
6. IF the user selects "Upload JSON file" and the provided file contains a circular dependency, THEN THE App SHALL display the cycle as an ordered list of course IDs connected by arrow separators where the first and last ID are identical, and retain the Curriculum in its state prior to the upload attempt (empty if no curriculum was previously loaded).
7. IF the user selects "Upload JSON file" and the provided file is malformed JSON, contains duplicate course IDs, or references a course ID that does not exist in the file, THEN THE App SHALL display an error message indicating the specific type of structural violation and retain the Curriculum in its state prior to the upload attempt (empty if no curriculum was previously loaded).

---

### Requirement 3: Add Course Form

**User Story:** As a student, I want to fill in a simple form to add a course, so that I can build my curriculum without touching JSON.

#### Acceptance Criteria

1. WHEN the user navigates to the "My courses" tab, THE App SHALL display a course-entry form containing a text input for name (maximum 100 characters), a number input for credits, and a multiselect for prerequisites.
2. THE App SHALL list only courses already in the Curriculum as selectable prerequisites in the multiselect.
3. WHEN the user submits the form with a non-empty unique name, credits between 0.5 and 999 inclusive, and zero or more selected prerequisites, THE App SHALL add the new Course to the Curriculum with the selected prerequisites stored as its prerequisite list, then clear all form fields.
4. THE Editor SHALL generate the Course_Id by converting the course name to lower-case, replacing every sequence of non-alphanumeric characters with a single underscore, stripping leading and trailing underscores from both ends, and appending a suffix in the form `_2`, `_3`, … (incrementing from 2 until unique) if the resulting base slug already exists as a Course_Id in the Curriculum.
5. THE App SHALL set the new Course's `weight` to `1.0` and store the credits value under the key `"credits"` in the Course's `meta` dict.
6. IF the user submits the form with an empty name, THEN THE App SHALL display the message "Course name is required." and not add the Course.
7. IF the user submits the form with a name that matches an existing Course name case-insensitively, THEN THE App SHALL display the message "A course with that name already exists." and not add the Course.
8. IF the user submits the form with credits that are zero or negative, THEN THE App SHALL display the message "Credits must be greater than zero." and not add the Course.

---

### Requirement 4: Course Table and Delete

**User Story:** As a student, I want to see all my courses at a glance and remove one if I made a mistake, so that I can maintain an accurate curriculum.

#### Acceptance Criteria

1. THE App SHALL display the Curriculum as a table in the "My courses" tab with columns: name, credits, and prerequisites (shown as a comma-separated list of prerequisite names, or an empty cell if the Course has no prerequisites).
2. THE App SHALL provide a delete button for each row in the table.
3. WHEN the user clicks the delete button for a Course that no other Course lists as a Prerequisite, THE App SHALL remove that Course from the Curriculum and remove its row from the table immediately without requiring a page reload.
4. IF the user clicks the delete button for a Course that one or more other Courses list as a Prerequisite, THEN THE App SHALL display a visible message on the page listing the names of the Dependent courses, and not delete the Course.
5. WHEN the Curriculum is empty, THE App SHALL display a text message in the table area stating that no courses have been added yet.

---

### Requirement 5: Download Curriculum

**User Story:** As a student, I want to export my course list as a JSON file, so that I can reload it in a future session using the upload option.

#### Acceptance Criteria

1. THE App SHALL provide a download button labelled "Download my courses" in the "My courses" tab.
2. WHEN the user clicks the download button, THE App SHALL export the Curriculum as a JSON file named `my_courses.json` whose structure is a JSON array where each element has `id`, `name`, `weight`, `needs`, and `meta` keys, matching the structure of the built-in sample file.
3. THE App SHALL display a note near the download button stating that the Curriculum exists only for the current browser session and must be downloaded to be preserved across sessions.
4. WHEN the Curriculum is empty, THE App SHALL keep the download button enabled and export an empty JSON array.

---

### Requirement 6: Graph Analysis on User Curriculum

**User Story:** As a student, I want all analysis tabs to reflect the courses I entered, so that I can explore my custom curriculum just like the sample one.

#### Acceptance Criteria

1. THE App SHALL build the Graph from the current Curriculum before rendering any analysis tab.
2. WHEN the Curriculum contains at least one Course, THE App SHALL pass the Graph to the "Path to a course", "Semester plan", "Bottlenecks", and "Graph" tabs so that each tab computes its output from the same Course and dependency data present in the Curriculum.
3. WHEN the Curriculum is empty, THE App SHALL display a message in each analysis tab indicating that no courses have been added, instead of rendering the analysis widgets.
4. IF an uploaded JSON file contains a cycle, THEN THE App SHALL display the cycle path using the existing "curse detected" error handling, discard the uploaded file, and preserve the Curriculum that was active before the upload attempt.

---

### Requirement 7: Course-Id Generation (Testable Pure Function)

**User Story:** As a developer, I want a deterministic function that converts a course name to a unique id, so that the id-generation logic can be tested in isolation.

#### Acceptance Criteria

1. THE Editor SHALL expose a pure function `generate_id(name: str, existing_ids: set[str]) -> str` that returns a Course_Id by: converting `name` to lower-case, replacing every contiguous sequence of non-alphanumeric characters with a single underscore, stripping leading and trailing underscores from the result to form a base slug, then appending `_2`, `_3`, `_4`, ... (incrementing from 2) until the candidate is not present in `existing_ids`.
2. FOR ALL non-empty name strings, `generate_id(name, set())` SHALL return a non-empty string containing only lower-case alphanumeric characters and underscores.
3. FOR ALL non-empty name strings and id sets, `generate_id(name, existing_ids)` SHALL return a string not present in `existing_ids`.
4. FOR ALL non-empty name strings, calling `generate_id(name, set())` twice with the same name SHALL return the same string (deterministic base case).
5. IF the base slug derived from `name` is empty after lower-casing, non-alphanumeric replacement, and stripping (i.e., `name` contains no alphanumeric characters), THEN THE Editor's `generate_id` function SHALL raise a `ValueError` indicating the name produces no valid id.

---

### Requirement 8: Course Validation (Testable Pure Function)

**User Story:** As a developer, I want a pure validation function that checks a proposed course entry, so that validation rules can be tested without a running Streamlit session.

#### Acceptance Criteria

1. THE Editor SHALL expose a pure function `validate_course(name: str, credits: float, existing_names: set[str]) -> str | None` that returns `None` when the input is valid or an error message string when it is not.
2. WHEN `name` is empty or whitespace-only, THE Editor's `validate_course` function SHALL return `"Course name is required."` without evaluating the remaining validation rules.
3. WHEN `name` is non-empty and non-whitespace-only and matches any value in `existing_names` case-insensitively, THE Editor's `validate_course` function SHALL return `"A course with that name already exists."` without evaluating the credits rule.
4. WHEN `credits` is zero or negative, THE Editor's `validate_course` function SHALL return `"Credits must be greater than zero."`.
5. WHEN `name` is non-empty, non-whitespace-only, not a case-insensitive match for any value in `existing_names`, and `credits` is positive, THE Editor's `validate_course` function SHALL return `None`.

---

### Requirement 9: Delete Guard (Testable Pure Function)

**User Story:** As a developer, I want a pure function that determines whether a course can be deleted, so that the dependency-guard logic can be tested without a running Streamlit session.

#### Acceptance Criteria

1. THE Editor SHALL expose a pure function `dependents_of(course_id: str, courses: list[dict]) -> list[str]` that returns the names of all Courses in `courses` whose `needs` list contains `course_id`; any dict in `courses` that lacks a `needs` key SHALL be treated as having an empty `needs` list.
2. WHEN no Course in `courses` lists `course_id` in its `needs`, THE Editor's `dependents_of` function SHALL return an empty list.
3. WHEN one or more Courses in `courses` list `course_id` in their `needs`, THE Editor's `dependents_of` function SHALL return a list containing the `name` of each such Course in the same order those Courses appear in `courses`.
4. FOR ALL inputs, `dependents_of` SHALL NOT modify the `courses` list.
