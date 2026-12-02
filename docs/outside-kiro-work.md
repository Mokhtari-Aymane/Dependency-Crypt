skeleton/editing.py - Added pure item ID, validation, add/remove, dependent, and JSON export helpers.
skeleton/__init__.py - Exported the new editing helpers through the public skeleton API.
tests/test_editing.py - Added Hypothesis coverage for editing IDs, validation, removal guards, and cycle-free sequences.
app-one/app.py - Added the session-state course editor, dependency form, delete guard, download, and analysis empty states.
app-two/app.py - Added the session-state project editor, decimal duration form, delete guard, download, and existing dashboard integration.
app-one/app.py - Changed startup and session state to begin empty; made normal/cursed samples optional and confirmed before replacement.
app-two/app.py - Changed startup and session state to begin empty; made tasks.json sample data optional and confirmed before replacement.
tests/test_app_units.py - Added source-level regression coverage for empty startup session state and optional sample choices.
.streamlit/config.toml - Added the shared dark Halloween theme for both Streamlit apps.
skeleton/_export.py - Added optional graph palettes while preserving the existing default DOT output.
tests/test_export.py - Added regression coverage confirming default DOT export remains unchanged.
app-one/app.py - Applied the Haunted Library Halloween interface and spellbook-themed native Streamlit elements.
app-two/app.py - Applied the Haunted Mansion Halloween interface and ritual-themed native Streamlit elements.
requirements.txt - Added streamlit-local-storage for private browser-only saving.
skeleton/editing.py - Replaced rows_to_json with generic serialize_rows and safe deserialize_rows helpers.
skeleton/__init__.py - Exported serialize_rows and deserialize_rows through the public skeleton API.
app-one/app.py - Removed uploads, sample-data reads, and JSON downloads; added browser save/restore/forget controls.
app-two/app.py - Removed uploads, sample-data reads, and JSON downloads; added browser save/restore/forget controls.
tests/test_editing.py - Added serialization, round-trip, accent, empty, corrupted, and unknown-dependency validation tests.
tests/test_app_units.py - Updated app regression coverage for browser-only storage and removed upload/download UI.
halloween_ui/theme.py - Added the single shared Halloween CSS/decoration engine with library and mansion variants.
halloween_ui/__init__.py - Exported the Halloween theme helper functions.
app-one/app.py - Installed the library-variant immersive theme and hero decorations.
app-two/app.py - Installed the mansion-variant immersive theme and hero decorations.
tests/test_theme.py - Added safety, reduced-motion, and variant-difference tests for the Halloween theme.
README.md - Added live-demo placeholders, one-minute app examples, browser-saving guidance, and a design note.
docs/devpost-notes.md - Added ready-to-paste Devpost testing instructions with live-link placeholders and examples.
