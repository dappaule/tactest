# Feature: JSONL File Support

## Feature Description
Add support for uploading and processing JSONL (JSON Lines) files in addition to the currently supported CSV and JSON formats. JSONL files contain one JSON object per line, making them efficient for streaming large datasets. The feature will automatically flatten nested JSON structures using a configurable delimiter pattern, handle nested lists by indexing them, and ensure all fields from the JSONL file are captured in the database schema.

## User Story
As a data analyst
I want to upload JSONL files to the Natural Language SQL Interface
So that I can query line-delimited JSON data (commonly used in log files, API exports, and data pipelines) using natural language without manual conversion.

## Problem Statement
Currently, the application only supports CSV and JSON array formats. Many modern data sources (APIs, log aggregators, data pipelines) export data in JSONL format, which is more efficient for large datasets and streaming. Users must manually convert JSONL files to JSON arrays before uploading, creating friction in the workflow. Additionally, the system needs a standardized approach to handle nested JSON objects and arrays, ensuring all fields are discoverable and queryable.

## Solution Statement
Implement JSONL file processing by:
1. Adding a `convert_jsonl_to_sqlite()` function that reads line-by-line JSON objects using Python's standard library
2. Flattening nested objects by concatenating keys with a delimiter (e.g., `address__city`)
3. Handling nested arrays by indexing items (e.g., `tags_0`, `tags_1`)
4. Storing the delimiter configuration in a centralized constants file for easy updates
5. Ensuring complete schema discovery by scanning all JSONL records to capture all possible fields
6. Updating the UI to accept `.jsonl` file extensions and inform users of JSONL support
7. Adding comprehensive test coverage with sample JSONL files

## Relevant Files
Use these files to implement the feature:

- **app/server/core/file_processor.py** - Contains CSV and JSON conversion logic. This is where we'll add the `convert_jsonl_to_sqlite()` function following the same pattern as existing converters. The file already handles sanitization, schema extraction, and sample data generation.

- **app/server/server.py** - FastAPI server with upload endpoint at line 72-109. Need to update the file validation logic to accept `.jsonl` extension and route to the new converter function.

- **app/client/index.html** - Contains the file upload UI at lines 79-83. Need to update the file input's `accept` attribute to include `.jsonl` and update the user-facing text to mention JSONL support.

- **app/client/src/main.ts** - Client-side file upload handling. No major changes needed, but we should verify file type handling works correctly with the new extension.

- **app/server/tests/core/test_file_processor.py** - Contains test cases for CSV and JSON conversion. Need to add comprehensive test cases for JSONL processing, including nested objects, nested arrays, and edge cases.

- **README.md** - Project documentation at lines 8 and 86-87 mentions supported file types. Need to update to include JSONL support.

### New Files

- **app/server/core/constants.py** - New file to store configuration constants including the nested field delimiter (`NESTED_FIELD_DELIMITER = "__"`) and list item delimiter (`LIST_ITEM_DELIMITER = "_"`). This centralizes configuration for easy maintenance.

- **app/server/tests/assets/test_simple.jsonl** - Test file with simple flat JSONL objects to verify basic conversion works correctly.

- **app/server/tests/assets/test_nested.jsonl** - Test file with nested objects and arrays to verify flattening logic handles complex structures (e.g., nested addresses, arrays of tags, mixed nesting levels).

## Implementation Plan

### Phase 1: Foundation
Create the infrastructure and configuration needed for JSONL support:
- Create constants file with delimiter configurations
- Set up test JSONL files with various complexity levels
- Update documentation to reflect new file format support

### Phase 2: Core Implementation
Implement the JSONL processing logic:
- Build the JSONL parsing function with nested object/array flattening
- Implement complete field discovery across all JSONL records
- Add validation and error handling for malformed JSONL
- Integrate with existing SQL security and sanitization systems

### Phase 3: Integration
Connect JSONL support to the existing upload pipeline:
- Update server endpoint to recognize and route `.jsonl` files
- Modify client UI to accept JSONL files
- Update file type validation throughout the stack
- Ensure consistent behavior with existing CSV/JSON upload flows

## Step by Step Tasks

### 1. Create Constants Configuration File
- Create `app/server/core/constants.py`
- Define `NESTED_FIELD_DELIMITER = "__"` for concatenating nested object keys
- Define `LIST_ITEM_DELIMITER = "_"` for appending list indices
- Add docstrings explaining the purpose and usage of each constant
- Consider future configurability needs

### 2. Create Test JSONL Files
- Create `app/server/tests/assets/test_simple.jsonl` with 3-4 flat objects containing basic types (strings, numbers, booleans)
- Create `app/server/tests/assets/test_nested.jsonl` with 3-4 complex objects:
  - Nested objects (e.g., `{"user": {"name": "John", "address": {"city": "NYC"}}}`)
  - Arrays of primitives (e.g., `{"tags": ["python", "data", "sql"]}`)
  - Arrays of objects (e.g., `{"orders": [{"id": 1, "amount": 50}]}`)
  - Mixed nesting levels
  - Varying field presence across records to test complete field discovery

### 3. Implement JSONL Flattening Utility Function
- In `app/server/core/file_processor.py`, create `flatten_json()` helper function
- Parameters: `data: dict, parent_key: str = "", delimiter: str = NESTED_FIELD_DELIMITER`
- Recursively flatten nested dictionaries by concatenating keys with delimiter
- Handle arrays by using `LIST_ITEM_DELIMITER` + index (e.g., `tags_0`, `tags_1`)
- Convert array of objects to flattened fields (e.g., `orders_0__id`, `orders_0__amount`)
- Return flattened dictionary with all leaf values
- Add comprehensive docstring with examples

### 4. Implement Complete Field Discovery Function
- In `app/server/core/file_processor.py`, create `discover_all_fields()` helper function
- Parameters: `records: List[dict]` (list of flattened JSON objects)
- Iterate through all records and collect all unique field names
- Return complete set of column names that should exist in the table
- This ensures sparse JSONL files (where not all objects have all fields) get complete schema

### 5. Implement Core JSONL Conversion Function
- In `app/server/core/file_processor.py`, create `convert_jsonl_to_sqlite()` function
- Follow same signature as existing converters: `(jsonl_content: bytes, table_name: str) -> Dict[str, Any]`
- Sanitize table name using existing `sanitize_table_name()` function
- Parse JSONL line-by-line, handling encoding properly (UTF-8)
- Skip empty lines and handle malformed JSON with clear error messages
- Flatten each JSON object using `flatten_json()` helper
- Use `discover_all_fields()` to get complete column set
- Create pandas DataFrame with all discovered columns, filling missing values with None
- Clean column names (lowercase, replace spaces/dashes with underscores)
- Connect to SQLite and write to table using existing secure patterns
- Extract schema, sample data, and row count using existing safe query methods
- Return same structure as other converters for consistency
- Wrap in try/except with descriptive error messages

### 6. Add Comprehensive JSONL Tests
- In `app/server/tests/core/test_file_processor.py`, add `TestJSONLFileProcessor` class
- Test `test_convert_jsonl_to_sqlite_simple()`: Verify basic flat JSONL conversion
  - Load `test_simple.jsonl`
  - Verify table creation, schema, row count
  - Verify sample data matches expected values
- Test `test_convert_jsonl_to_sqlite_nested_objects()`: Verify nested object flattening
  - Check that nested keys are joined with `__` delimiter
  - Verify `address__city`, `address__zipcode` style fields
- Test `test_convert_jsonl_to_sqlite_nested_arrays()`: Verify array handling
  - Check that arrays are indexed with `_N` suffix
  - Verify `tags_0`, `tags_1` style fields for simple arrays
  - Verify `orders_0__id`, `orders_0__amount` for object arrays
- Test `test_convert_jsonl_to_sqlite_complete_field_discovery()`: Verify all fields captured
  - Use JSONL where different records have different fields
  - Ensure resulting schema includes all fields from all records
  - Verify NULL values for missing fields in individual records
- Test `test_convert_jsonl_to_sqlite_empty_file()`: Verify graceful handling of empty input
- Test `test_convert_jsonl_to_sqlite_invalid_json()`: Verify error on malformed JSONL
- Test `test_convert_jsonl_to_sqlite_mixed_lines()`: Verify partial success handling

### 7. Update Server Upload Endpoint
- In `app/server/server.py`, update `upload_file()` endpoint (lines 72-109)
- Modify line 77 to accept `.jsonl` in addition to `.csv` and `.json`
  - Change: `if not file.filename.endswith(('.csv', '.json')):`
  - To: `if not file.filename.endswith(('.csv', '.json', '.jsonl')):`
- Add JSONL routing logic after line 89:
  - `elif file.filename.endswith('.jsonl'):`
  - `result = convert_jsonl_to_sqlite(content, table_name)`
- Import `convert_jsonl_to_sqlite` at top of file (around line 40)
- Import constants: `from core.constants import NESTED_FIELD_DELIMITER, LIST_ITEM_DELIMITER`
- Ensure error handling works consistently for JSONL files

### 8. Update Client File Upload UI
- In `app/client/index.html`, update line 81 file input
  - Change: `accept=".csv,.json"`
  - To: `accept=".csv,.json,.jsonl"`
- Update line 80 user-facing text
  - Change: `<p>Drag and drop .csv or .json files here</p>`
  - To: `<p>Drag and drop .csv, .json, or .jsonl files here</p>`

### 9. Update Project Documentation
- In `README.md`, update line 8 features list
  - Change: `- 📁 Drag-and-drop file upload (.csv and .json)`
  - To: `- 📁 Drag-and-drop file upload (.csv, .json, and .jsonl)`
- Update line 86 usage section
  - Change: `Or drag and drop your own .csv or .json files`
  - To: `Or drag and drop your own .csv, .json, or .jsonl files`
- Update line 138 API endpoint documentation
  - Change: `POST /api/upload - Upload CSV/JSON file`
  - To: `POST /api/upload - Upload CSV/JSON/JSONL file`

### 10. Run Complete Test Suite and Validation
- Execute validation commands to ensure zero regressions
- Test JSONL upload end-to-end with sample files
- Verify nested field flattening works as expected
- Verify UI accepts JSONL files
- Check that existing CSV and JSON uploads still work correctly

## Testing Strategy

### Unit Tests
- **Flattening Logic Tests**: Verify `flatten_json()` correctly handles:
  - Nested objects at multiple levels
  - Arrays of primitives with proper indexing
  - Arrays of objects with combined field names
  - Empty objects and arrays
  - Mixed nested structures

- **Field Discovery Tests**: Verify `discover_all_fields()`:
  - Collects all unique fields across multiple records
  - Handles records with varying field sets
  - Returns complete field list for schema creation

- **JSONL Conversion Tests**: Verify `convert_jsonl_to_sqlite()`:
  - Parses valid JSONL correctly
  - Flattens nested structures properly
  - Discovers all fields across all records
  - Creates correct SQLite schema
  - Handles malformed JSONL with clear errors
  - Returns correct structure matching other converters

### Integration Tests
- **End-to-End Upload Tests**:
  - Upload simple JSONL file through API endpoint
  - Upload nested JSONL file and verify schema structure
  - Verify generated SQL queries work on JSONL-created tables
  - Test file validation accepts `.jsonl` extension
  - Ensure error messages are user-friendly

- **Client Integration Tests**:
  - Verify file input accepts JSONL files
  - Test drag-and-drop with JSONL files
  - Verify success messages display correctly
  - Check schema display shows flattened field names properly

### Edge Cases
- **Empty JSONL file** - Should return appropriate error message
- **Single line JSONL** - Should process correctly as single record
- **Malformed JSON line** - Should provide clear error indicating line number
- **Mixed valid/invalid lines** - Document behavior (fail fast vs. skip)
- **Very deep nesting** - Verify delimiter concatenation works at any depth
- **Large arrays** - Test with 10+ element arrays to verify indexing
- **Inconsistent schemas** - Different fields in each line (sparse data)
- **Unicode and special characters** - Test with international characters
- **Very long field names** - After flattening with multiple delimiters
- **Null values in nested structures** - Should handle gracefully
- **Empty nested objects/arrays** - Should not create unnecessary fields

## Acceptance Criteria
1. Users can upload `.jsonl` files through drag-and-drop and file browser
2. JSONL files are parsed line-by-line without loading entire file into memory
3. Nested JSON objects are flattened using `__` delimiter (e.g., `user__address__city`)
4. Arrays are indexed using `_N` pattern (e.g., `tags_0`, `tags_1`)
5. All fields from all JSONL records are captured in the database schema
6. Missing fields in individual records are stored as NULL values
7. Flattened field names appear correctly in the UI table schema display
8. Natural language queries work seamlessly on JSONL-created tables
9. Delimiter configuration is stored in `core/constants.py` for easy updates
10. Comprehensive test coverage including unit and integration tests
11. Error messages clearly indicate JSONL-specific issues (e.g., "Line 5: Invalid JSON")
12. Documentation updated to reflect JSONL support
13. Existing CSV and JSON upload functionality continues to work without regression

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

- `cd app/server && uv run pytest` - Run server tests to validate the feature works with zero regressions
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestJSONLFileProcessor -v` - Run JSONL-specific tests with verbose output
- `cd app/server && uv run python -c "from core.constants import NESTED_FIELD_DELIMITER, LIST_ITEM_DELIMITER; print(f'Delimiters: {NESTED_FIELD_DELIMITER}, {LIST_ITEM_DELIMITER}')"` - Verify constants file is importable
- `cd app/server && uv run python -c "from core.file_processor import convert_jsonl_to_sqlite; print('JSONL converter imported successfully')"` - Verify function is importable
- `cd app/client && npm run build` - Build frontend to ensure no TypeScript/build errors
- `./scripts/start.sh` - Start the application and manually test JSONL upload end-to-end with test files

## Notes
- **No External Dependencies**: Implementation uses only Python standard library (`json`, `io`, `sqlite3`), plus existing dependencies (`pandas`). No new packages required.

- **Memory Efficiency**: JSONL files are processed line-by-line, making the implementation memory-efficient for large files. However, pandas DataFrame creation will load all flattened records into memory before writing to SQLite.

- **Field Discovery Performance**: The `discover_all_fields()` function requires scanning all records before creating the DataFrame. For very large JSONL files (millions of records), consider adding a configuration option to limit field discovery to the first N records.

- **Delimiter Configuration**: Using `__` as delimiter follows common conventions in data engineering (BigQuery, Snowflake). The constants file makes it easy to change if needed, but changing after data is loaded would require table migrations.

- **Array Handling Limitation**: Arrays are flattened with fixed indices (e.g., `tags_0`, `tags_1`, `tags_2`). If different records have arrays of different lengths, the schema will include fields for the maximum length seen across all records. This may result in many NULL values for records with shorter arrays.

- **Alternative Approach for Arrays**: Consider storing arrays as JSON strings in a single column instead of flattening. This could be a future enhancement controlled by a configuration flag.

- **SQL Injection Protection**: The implementation reuses existing `sanitize_table_name()` and `validate_identifier()` functions, ensuring JSONL uploads have the same security protections as CSV/JSON uploads.

- **Future Enhancements**:
  - Support for `.ndjson` extension (another common name for JSONL)
  - Configuration UI to toggle flattening behavior
  - Preview of flattened schema before upload
  - Support for streaming very large JSONL files with progress indication
  - Option to store nested structures as JSON columns instead of flattening
