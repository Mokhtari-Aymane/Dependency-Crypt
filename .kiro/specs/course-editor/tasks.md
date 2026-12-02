# Implementation Plan: Course Editor

## Overview

Build the interactive curriculum editor for app-one. The plan creates `app-one/editor.py` (three pure, testable functions), rewrites `app-one/app.py` to use `st.session_state["courses"]` as the single source of truth, adds a "My courses" tab, wires all analysis tabs to the session-state curriculum, and covers everything with unit and property-based tests in `tests/test_editor.py`. No files in `skeleton/` or the built-in JSON datasets are touched.

## Tasks

- [ ] 1. Create `app-one/editor.py` with the three pure functions
  - [ ] 1.1 Implement `generate_id(name, existing_ids)`
    - Lower-case the name, replace every contiguous run of non-alphanumeric characters with `_`, strip leading/trailing underscores to form a base slug
    - Raise `ValueError` when the base slug is empty (name had no alphanumeric characters)
    - If the base slug is already in `existing_ids`, append `_2`, `_3`, … until the candidate is absent, then return it
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_

  - [ ] 1.2 Implement `validate_course(name, credits, existing_names)`
    - Return `"Course name is required."` for empty or whitespace-only `name`
    - Return `"A course with that name already exists."` when `name` matches any entry in `existing_names` case-insensitively
    - Return `"Credits must be greater than zero."` when `credits <= 0`
    - Return `None` when all rules pass
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5_

  - [ ] 1.3 Implement `dependents_of(course_id, courses)`
    - Iterate `courses`; treat any dict missing the `needs` key as having `needs=[]`
    - Collect the `name` of each course whose `needs` list contains `course_id`, preserving input order
    - Do not modify the input list
    - Return the collected names (empty list when none match)
    - _Requirements: 9.1, 9.2, 9.3, 9.4_

- [ ] 2. Write `tests/test_editor.py` — unit tests and property-based tests
  - [ ] 2.1 Write unit tests for `generate_id`
    - Name with spaces and mixed case → expected slug
    - Name with leading/trailing punctuation → no leading/trailing underscore
    - Base slug already in `existing_ids` → `_2` suffix
    - Collisions `_2` and `_3` already taken → `_4` suffix
    - All-non-alphanumeric name → `ValueError`
    - _Requirements: 7.1, 7.2, 7.4, 7.5_

  - [ ]* 2.2 Write property test for `generate_id` — Property 1 (output charset)
    - **Property 1: generate_id output charset**
    - **Validates: Requirements 7.2**

  - [ ]* 2.3 Write property test for `generate_id` — Property 2 (uniqueness)
    - **Property 2: generate_id uniqueness**
    - **Validates: Requirements 7.3**

  - [ ]* 2.4 Write property test for `generate_id` — Property 3 (determinism)
    - **Property 3: generate_id determinism**
    - **Validates: Requirements 7.4**

  - [ ]* 2.5 Write property test for `generate_id` — Property 4 (ValueError on no-alphanumeric name)
    - **Property 4: generate_id rejects all-non-alphanumeric names**
    - **Validates: Requirements 7.5**

  - [ ] 2.6 Write unit tests for `validate_course`
    - Empty string → `"Course name is required."`
    - Whitespace-only string → `"Course name is required."`
    - Duplicate name, different case → `"A course with that name already exists."`
    - Credits = 0 → `"Credits must be greater than zero."`
    - Credits < 0 → `"Credits must be greater than zero."`
    - Valid inputs → `None`
    - _Requirements: 8.2, 8.3, 8.4, 8.5_

  - [ ]* 2.7 Write property test for `validate_course` — Property 5 (rejects empty/whitespace names)
    - **Property 5: validate_course rejects empty and whitespace-only names**
    - **Validates: Requirements 8.2**

  - [ ]* 2.8 Write property test for `validate_course` — Property 6 (rejects duplicate names)
    - **Property 6: validate_course rejects case-insensitive duplicate names**
    - **Validates: Requirements 8.3**

  - [ ]* 2.9 Write property test for `validate_course` — Property 7 (rejects non-positive credits)
    - **Property 7: validate_course rejects non-positive credits**
    - **Validates: Requirements 8.4**

  - [ ]* 2.10 Write property test for `validate_course` — Property 8 (returns None for valid inputs)
    - **Property 8: validate_course returns None for all valid inputs**
    - **Validates: Requirements 8.5**

  - [ ] 2.11 Write unit tests for `dependents_of`
    - Empty course list → `[]`
    - No course has the target in `needs` → `[]`
    - One course depends on target → `["Name"]`
    - Multiple dependents → names in input list order
    - Course dict missing `needs` key → treated as empty needs
    - _Requirements: 9.1, 9.2, 9.3, 9.4_

  - [ ]* 2.12 Write property test for `dependents_of` — Property 9 (correctness and order)
    - **Property 9: dependents_of returns all and only dependent course names in order**
    - **Validates: Requirements 9.1, 9.3**

  - [ ]* 2.13 Write property test for `dependents_of` — Property 10 (no mutation)
    - **Property 10: dependents_of does not mutate the input list**
    - **Validates: Requirements 9.4**

  - [ ]* 2.14 Write property test for download round-trip — Property 11
    - **Property 11: download serialisation round-trip**
    - Serialise a generated list of valid course dicts with `json.dumps`, parse with `json.loads`, assert all `id`, `name`, `weight`, `needs`, `meta` fields are identical
    - **Validates: Requirements 5.2**

- [ ] 3. Checkpoint — ensure all editor tests pass
  - Run `pytest tests/test_editor.py` and confirm every test passes. Ask the user if any failures are unclear.

- [ ] 4. Rewrite `app-one/app.py` — session state initialisation and sidebar Starting_Point logic
  - [ ] 4.1 Add session state initialisation block
    - On first load (`"courses" not in st.session_state`), populate `st.session_state["courses"]` from `courses.json`
    - Initialise `confirm_replace` and `pending_start` to `None` / `False`
    - _Requirements: 1.1, 1.2_

  - [ ] 4.2 Implement sidebar Starting_Point radio with confirmation state machine
    - Render a radio with options `"Sample curriculum"`, `"Empty curriculum"`, `"Upload JSON file"`
    - When the selection changes, set `confirm_replace = True` and `pending_start` to the new choice; re-render a confirmation prompt with Confirm and Cancel buttons
    - On Confirm: replace `st.session_state["courses"]` with data for `pending_start`, clear `confirm_replace` and `pending_start`
    - On Cancel: clear `confirm_replace` and `pending_start`, keep existing curriculum
    - For `"Upload JSON file"`: display file uploader; on file provided, validate with `skeleton.Graph` before accepting; on error display the targeted message from the Error Handling section and leave curriculum unchanged
    - _Requirements: 1.3, 1.4, 1.6, 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7_

  - [ ] 4.3 Build `skeleton.Graph` from session-state curriculum
    - After sidebar logic, attempt `skeleton.Graph(st.session_state["courses"])` when the curriculum is non-empty
    - Store the resulting `graph` (or `None` for empty curriculum) for use by all tabs
    - Catch and display errors from `skeleton.Graph` construction; stop rendering if an unexpected error occurs
    - _Requirements: 6.1, 6.2, 6.3_

- [ ] 5. Add "My courses" tab (tab 1) to `app-one/app.py`
  - [ ] 5.1 Implement the add-course form
    - Render a `st.form` with a text input (max 100 chars) for name, a number input for credits, and a multiselect for prerequisites populated from the current curriculum
    - On submit, call `validate_course` from `editor.py`; display the error message via `st.error` and abort if validation fails
    - On valid submission, call `generate_id` to produce the Course_Id, build the course dict (`weight=1.0`, `meta={"credits": credits}`, `needs=[selected ids]`), append it to `st.session_state["courses"]`
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7, 3.8_

  - [ ] 5.2 Implement the course table with per-row delete buttons
    - Render each course in `st.session_state["courses"]` as a row showing name, credits, and comma-separated prerequisite names
    - Provide a delete button per row; on click call `dependents_of` from `editor.py`
    - If dependents exist, display a `st.warning` listing their names and skip deletion
    - If no dependents, remove the course from `st.session_state["courses"]` and rerun
    - Display an `st.info` message when the curriculum is empty
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

  - [ ] 5.3 Implement the download button
    - Render an `st.download_button` labelled `"Download my courses"` that serialises `st.session_state["courses"]` to JSON (file name `my_courses.json`)
    - Display a note near the button stating the curriculum exists only for the current session
    - Keep the button enabled when the curriculum is empty (exports `[]`)
    - _Requirements: 5.1, 5.2, 5.3, 5.4_

- [ ] 6. Wire existing analysis tabs to session-state curriculum
  - [ ] 6.1 Update "Path to a course" tab (tab 2)
    - Replace the old `graph` construction with the session-state `graph`
    - When `graph` is `None` (empty curriculum), render `st.info("Add courses in the 'My courses' tab to use this analysis.")` instead of the analysis widgets
    - _Requirements: 6.2, 6.3_

  - [ ] 6.2 Update "Semester plan" tab (tab 3)
    - Apply the same empty-state guard as tab 2
    - _Requirements: 6.2, 6.3_

  - [ ] 6.3 Update "Bottlenecks" tab (tab 4)
    - Apply the same empty-state guard as tab 2
    - _Requirements: 6.2, 6.3_

  - [ ] 6.4 Update "Graph" tab (tab 5)
    - Apply the same empty-state guard as tab 2
    - _Requirements: 6.2, 6.3_

- [ ] 7. Final checkpoint — verify everything integrates
  - Run `pytest tests/` and confirm all tests pass. Ask the user if any failures are unclear before proceeding.

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP; core functionality is fully covered by the non-optional tasks.
- The `skeleton/` package, `app-one/courses.json`, and `app-one/courses_cursed.json` must not be modified.
- Each property-based test must include a comment `# Feature: course-editor, Property N: <title>` matching the design document numbering.
- Hypothesis tests must run a minimum of 100 examples (`@settings(max_examples=100)`).
- The `course_dict_strategy()` composite strategy needed by Properties 9, 10, and 11 should be defined once at the top of `test_editor.py` and reused.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2", "1.3"] },
    { "id": 1, "tasks": ["2.1", "2.6", "2.11"] },
    { "id": 2, "tasks": ["2.2", "2.3", "2.4", "2.5", "2.7", "2.8", "2.9", "2.10", "2.12", "2.13", "2.14"] },
    { "id": 3, "tasks": ["4.1"] },
    { "id": 4, "tasks": ["4.2", "4.3"] },
    { "id": 5, "tasks": ["5.1", "5.2", "5.3"] },
    { "id": 6, "tasks": ["6.1", "6.2", "6.3", "6.4"] }
  ]
}
```
