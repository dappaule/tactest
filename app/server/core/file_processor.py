import json
import pandas as pd
import sqlite3
import io
import re
from typing import Dict, Any, List
from .sql_security import (
    execute_query_safely,
    validate_identifier,
    SQLSecurityError
)
from .constants import NESTED_FIELD_DELIMITER, LIST_ITEM_DELIMITER

def sanitize_table_name(table_name: str) -> str:
    """
    Sanitize table name for SQLite by removing/replacing bad characters
    and validating against SQL injection
    """
    # Remove file extension if present
    if '.' in table_name:
        table_name = table_name.rsplit('.', 1)[0]
    
    # Replace bad characters with underscores
    sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', table_name)
    
    # Ensure it starts with a letter or underscore
    if sanitized and not sanitized[0].isalpha() and sanitized[0] != '_':
        sanitized = '_' + sanitized
    
    # Ensure it's not empty
    if not sanitized:
        sanitized = 'table'
    
    # Validate the sanitized name
    try:
        validate_identifier(sanitized, "table")
    except SQLSecurityError:
        # If validation fails, use a safe default
        sanitized = f"table_{hash(table_name) % 100000}"
    
    return sanitized

def convert_csv_to_sqlite(csv_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert CSV file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Read CSV into pandas DataFrame
        df = pd.read_csv(io.BytesIO(csv_content))
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting CSV to SQLite: {str(e)}")

def convert_json_to_sqlite(json_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSON file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Parse JSON
        data = json.loads(json_content.decode('utf-8'))
        
        # Ensure it's a list of objects
        if not isinstance(data, list):
            raise ValueError("JSON must be an array of objects")
        
        if not data:
            raise ValueError("JSON array is empty")
        
        # Convert to pandas DataFrame
        df = pd.DataFrame(data)
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting JSON to SQLite: {str(e)}")

def flatten_json(data: dict, parent_key: str = "", delimiter: str = NESTED_FIELD_DELIMITER) -> dict:
    """
    Recursively flatten nested JSON structures into a single-level dictionary.

    Nested objects are flattened by concatenating keys with a delimiter.
    Arrays are flattened by appending index numbers with LIST_ITEM_DELIMITER.

    Args:
        data: The dictionary to flatten
        parent_key: The prefix key for nested values (used in recursion)
        delimiter: The string to use between nested keys (default: NESTED_FIELD_DELIMITER)

    Returns:
        A flattened dictionary with all leaf values

    Examples:
        >>> flatten_json({"user": {"name": "John", "age": 30}})
        {"user__name": "John", "user__age": 30}

        >>> flatten_json({"tags": ["python", "sql"]})
        {"tags_0": "python", "tags_1": "sql"}

        >>> flatten_json({"orders": [{"id": 1, "amount": 50}]})
        {"orders_0__id": 1, "orders_0__amount": 50}
    """
    items = {}

    for key, value in data.items():
        new_key = f"{parent_key}{delimiter}{key}" if parent_key else key

        if isinstance(value, dict):
            # Recursively flatten nested dictionaries
            items.update(flatten_json(value, new_key, delimiter))
        elif isinstance(value, list):
            # Flatten arrays by indexing each element
            for i, item in enumerate(value):
                array_key = f"{new_key}{LIST_ITEM_DELIMITER}{i}"
                if isinstance(item, dict):
                    # Flatten objects within arrays
                    items.update(flatten_json(item, array_key, delimiter))
                else:
                    # Store primitive values directly
                    items[array_key] = item
        else:
            # Store leaf values (primitives, None, etc.)
            items[new_key] = value

    return items

def discover_all_fields(records: List[dict]) -> List[str]:
    """
    Discover all unique field names across a list of flattened records.

    This ensures that sparse JSONL files (where not all objects have all fields)
    get a complete schema that includes all fields from all records.

    Args:
        records: List of flattened dictionaries

    Returns:
        Sorted list of all unique field names

    Example:
        >>> records = [
        ...     {"id": 1, "name": "Alice", "email": "a@example.com"},
        ...     {"id": 2, "name": "Bob"},
        ...     {"id": 3, "name": "Charlie", "phone": "555-0100"}
        ... ]
        >>> discover_all_fields(records)
        ["email", "id", "name", "phone"]
    """
    all_fields = set()
    for record in records:
        all_fields.update(record.keys())
    return sorted(all_fields)

def convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSONL (JSON Lines) file content to SQLite table.

    JSONL files contain one JSON object per line. This function:
    - Parses each line as a separate JSON object
    - Flattens nested structures using configurable delimiters
    - Discovers all fields across all records for complete schema
    - Creates a SQLite table with all discovered columns

    Args:
        jsonl_content: Raw bytes of the JSONL file
        table_name: Name for the SQLite table (will be sanitized)

    Returns:
        Dictionary containing:
            - table_name: Sanitized table name
            - schema: Column name to data type mapping
            - row_count: Number of rows in the table
            - sample_data: List of up to 5 sample records

    Raises:
        Exception: If file is empty, contains invalid JSON, or database operation fails

    Example JSONL input:
        {"id": 1, "user": {"name": "Alice"}, "tags": ["python", "sql"]}
        {"id": 2, "user": {"name": "Bob"}, "tags": ["javascript"]}

    Resulting flattened columns:
        id, user__name, tags_0, tags_1
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)

        # Parse JSONL line by line
        content_str = jsonl_content.decode('utf-8')
        lines = content_str.strip().split('\n')

        if not lines or (len(lines) == 1 and not lines[0].strip()):
            raise ValueError("JSONL file is empty")

        records = []
        flattened_records = []

        for line_num, line in enumerate(lines, start=1):
            line = line.strip()
            if not line:
                continue

            try:
                record = json.loads(line)
                if not isinstance(record, dict):
                    raise ValueError(f"Line {line_num}: Expected JSON object, got {type(record).__name__}")
                records.append(record)
                flattened_records.append(flatten_json(record))
            except json.JSONDecodeError as e:
                raise ValueError(f"Line {line_num}: Invalid JSON - {str(e)}")

        if not flattened_records:
            raise ValueError("No valid JSON objects found in JSONL file")

        # Discover all fields across all records
        all_columns = discover_all_fields(flattened_records)

        # Create DataFrame with all discovered columns
        # Fill missing values with None (will become NULL in SQLite)
        df = pd.DataFrame(flattened_records, columns=all_columns)

        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]

        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")

        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)

        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()

        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type

        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]

        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]

        conn.close()

        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }

    except Exception as e:
        raise Exception(f"Error converting JSONL to SQLite: {str(e)}")