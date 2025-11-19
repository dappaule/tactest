import pytest
import json
import pandas as pd
import sqlite3
import os
import io
from pathlib import Path
from unittest.mock import patch
from core.file_processor import convert_csv_to_sqlite, convert_json_to_sqlite, convert_jsonl_to_sqlite, flatten_json, discover_all_fields


@pytest.fixture
def test_db():
    """Create an in-memory test database"""
    # Create in-memory database
    conn = sqlite3.connect(':memory:')
    
    # Patch the database connection to use our in-memory database
    with patch('core.file_processor.sqlite3.connect') as mock_connect:
        mock_connect.return_value = conn
        yield conn
    
    conn.close()


@pytest.fixture
def test_assets_dir():
    """Get the path to test assets directory"""
    return Path(__file__).parent.parent / "assets"


class TestFileProcessor:
    
    def test_convert_csv_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real CSV file
        csv_file = test_assets_dir / "test_users.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 4  # 4 users in test file
        assert len(result['sample_data']) <= 5  # Should return up to 5 samples
        
        # Verify schema has expected columns (cleaned names)
        assert 'name' in result['schema']
        assert 'age' in result['schema'] 
        assert 'city' in result['schema']
        assert 'email' in result['schema']
        
        # Verify sample data structure and content
        john_data = next((item for item in result['sample_data'] if item['name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['age'] == 25
        assert john_data['city'] == 'New York'
        assert john_data['email'] == 'john@example.com'
    
    def test_convert_csv_to_sqlite_column_cleaning(self, test_db, test_assets_dir):
        # Test column name cleaning with real file
        csv_file = test_assets_dir / "column_names.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "test_users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify columns were cleaned in the schema
        assert 'full_name' in result['schema']
        assert 'birth_date' in result['schema']
        assert 'email_address' in result['schema']
        assert 'phone_number' in result['schema']
        
        # Verify sample data has cleaned column names and actual content
        sample = result['sample_data'][0]
        assert 'full_name' in sample
        assert 'birth_date' in sample
        assert 'email_address' in sample
        assert sample['full_name'] == 'John Doe'
        assert sample['birth_date'] == '1990-01-15'
    
    def test_convert_csv_to_sqlite_with_inconsistent_data(self, test_db, test_assets_dir):
        # Test with CSV that has inconsistent row lengths - should raise error
        csv_file = test_assets_dir / "invalid.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "inconsistent_table"
        
        # Pandas will fail on inconsistent CSV data
        with pytest.raises(Exception) as exc_info:
            convert_csv_to_sqlite(csv_data, table_name)
        
        assert "Error converting CSV to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real JSON file
        json_file = test_assets_dir / "test_products.json"
        with open(json_file, 'rb') as f:
            json_data = f.read()
        
        table_name = "products"
        result = convert_json_to_sqlite(json_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 3  # 3 products in test file
        assert len(result['sample_data']) == 3
        
        # Verify schema has expected columns
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'price' in result['schema']
        assert 'category' in result['schema']
        assert 'in_stock' in result['schema']
        
        # Verify sample data structure and content
        laptop_data = next((item for item in result['sample_data'] if item['name'] == 'Laptop'), None)
        assert laptop_data is not None
        assert laptop_data['price'] == 999.99
        assert laptop_data['category'] == 'Electronics'
        assert laptop_data['in_stock'] == True
    
    def test_convert_json_to_sqlite_invalid_json(self):
        # Test with invalid JSON
        json_data = b'invalid json'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "Error converting JSON to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_not_array(self):
        # Test with JSON that's not an array
        json_data = b'{"name": "John", "age": 25}'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "JSON must be an array of objects" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_empty_array(self):
        # Test with empty JSON array
        json_data = b'[]'
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)

        assert "JSON array is empty" in str(exc_info.value)


class TestJSONLFileProcessor:

    def test_flatten_json_simple(self):
        # Test flattening a simple nested object
        data = {"user": {"name": "John", "age": 30}}
        result = flatten_json(data)

        assert result == {"user__name": "John", "user__age": 30}

    def test_flatten_json_arrays(self):
        # Test flattening arrays
        data = {"tags": ["python", "sql", "data"]}
        result = flatten_json(data)

        assert result == {"tags_0": "python", "tags_1": "sql", "tags_2": "data"}

    def test_flatten_json_nested_arrays_of_objects(self):
        # Test flattening arrays of objects
        data = {"orders": [{"id": 1, "amount": 50}, {"id": 2, "amount": 75}]}
        result = flatten_json(data)

        assert result == {
            "orders_0__id": 1,
            "orders_0__amount": 50,
            "orders_1__id": 2,
            "orders_1__amount": 75
        }

    def test_flatten_json_deep_nesting(self):
        # Test multiple levels of nesting
        data = {
            "user": {
                "name": "Alice",
                "address": {
                    "city": "NYC",
                    "zipcode": "10001"
                }
            }
        }
        result = flatten_json(data)

        assert result == {
            "user__name": "Alice",
            "user__address__city": "NYC",
            "user__address__zipcode": "10001"
        }

    def test_flatten_json_mixed_types(self):
        # Test with mixed primitive types
        data = {
            "string": "text",
            "number": 42,
            "float": 3.14,
            "boolean": True,
            "null": None
        }
        result = flatten_json(data)

        assert result == data

    def test_discover_all_fields(self):
        # Test field discovery across multiple records
        records = [
            {"id": 1, "name": "Alice", "email": "a@example.com"},
            {"id": 2, "name": "Bob"},
            {"id": 3, "name": "Charlie", "phone": "555-0100", "active": True}
        ]
        result = discover_all_fields(records)

        assert sorted(result) == ["active", "email", "id", "name", "phone"]

    def test_discover_all_fields_empty(self):
        # Test with empty list
        result = discover_all_fields([])
        assert result == []

    def test_convert_jsonl_to_sqlite_simple(self, test_db, test_assets_dir):
        # Test with simple flat JSONL file
        jsonl_file = test_assets_dir / "test_simple.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "simple_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result

        # Test the returned data
        assert result['row_count'] == 4
        assert len(result['sample_data']) == 4

        # Verify schema has expected columns
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'age' in result['schema']
        assert 'active' in result['schema']

        # Verify sample data content
        alice_data = next((item for item in result['sample_data'] if item['name'] == 'Alice'), None)
        assert alice_data is not None
        assert alice_data['age'] == 30
        assert alice_data['active'] == 1  # SQLite stores boolean as integer

    def test_convert_jsonl_to_sqlite_nested_objects(self, test_db, test_assets_dir):
        # Test with nested JSONL file
        jsonl_file = test_assets_dir / "test_nested.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "nested_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify nested object fields are flattened
        assert 'user__name' in result['schema']
        assert 'user__email' in result['schema']
        assert 'user__address__city' in result['schema']
        assert 'user__address__zipcode' in result['schema']

        # Verify a specific record's flattened data
        sample = result['sample_data'][0]
        assert sample['user__name'] == 'Alice'
        assert sample['user__address__city'] == 'NYC'
        assert sample['user__address__zipcode'] == '10001'

    def test_convert_jsonl_to_sqlite_nested_arrays(self, test_db, test_assets_dir):
        # Test array flattening
        jsonl_file = test_assets_dir / "test_nested.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "array_test"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify array fields are indexed
        assert 'tags_0' in result['schema']
        assert 'tags_1' in result['schema']
        assert 'tags_2' in result['schema']

        # Verify array of objects fields
        assert 'orders_0__id' in result['schema']
        assert 'orders_0__amount' in result['schema']
        assert 'orders_1__id' in result['schema']
        assert 'orders_1__amount' in result['schema']

        # Check actual values
        sample = result['sample_data'][0]
        assert sample['tags_0'] == 'python'
        assert sample['tags_1'] == 'data'
        assert sample['tags_2'] == 'sql'
        assert sample['orders_0__id'] == 101
        assert sample['orders_0__amount'] == 50.5

    def test_convert_jsonl_to_sqlite_complete_field_discovery(self, test_db, test_assets_dir):
        # Test that all fields from all records are discovered
        jsonl_file = test_assets_dir / "test_nested.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "field_discovery_test"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # These fields appear in different records
        assert 'user__address__country' in result['schema']  # Only in record 2
        assert 'premium' in result['schema']  # Only in record 2
        assert 'metadata__created' in result['schema']  # Only in record 3
        assert 'metadata__source' in result['schema']  # Only in record 3
        assert 'active' in result['schema']  # Only in record 4

        # Verify that records have NULL for missing fields
        alice_data = next((item for item in result['sample_data'] if item['id'] == 1), None)
        assert alice_data is not None
        assert alice_data.get('premium') is None  # Field doesn't exist for Alice
        assert alice_data.get('metadata__created') is None  # Field doesn't exist for Alice

    def test_convert_jsonl_to_sqlite_empty_file(self, test_db):
        # Test with empty JSONL file
        jsonl_data = b''
        table_name = "empty_test"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "JSONL file is empty" in str(exc_info.value)

    def test_convert_jsonl_to_sqlite_invalid_json(self, test_db):
        # Test with malformed JSON line
        jsonl_data = b'{"id": 1, "name": "Alice"}\n{invalid json}\n{"id": 2, "name": "Bob"}'
        table_name = "invalid_test"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        error_msg = str(exc_info.value)
        assert "Line 2: Invalid JSON" in error_msg

    def test_convert_jsonl_to_sqlite_not_object(self, test_db):
        # Test when a line contains a non-object JSON value
        jsonl_data = b'{"id": 1, "name": "Alice"}\n["array", "not", "object"]\n{"id": 2, "name": "Bob"}'
        table_name = "not_object_test"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        error_msg = str(exc_info.value)
        assert "Line 2" in error_msg
        assert "Expected JSON object" in error_msg

    def test_convert_jsonl_to_sqlite_empty_lines(self, test_db):
        # Test that empty lines are skipped
        jsonl_data = b'{"id": 1, "name": "Alice"}\n\n{"id": 2, "name": "Bob"}\n\n\n{"id": 3, "name": "Charlie"}'
        table_name = "empty_lines_test"

        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Should only have 3 records
        assert result['row_count'] == 3
        assert len(result['sample_data']) == 3