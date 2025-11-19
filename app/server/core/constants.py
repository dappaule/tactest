"""
Configuration constants for the Natural Language SQL Interface.

This module contains centralized configuration values used across the application,
particularly for processing nested data structures in file uploads.
"""

# Delimiter used to concatenate nested object keys when flattening JSON structures
# Example: {"user": {"address": {"city": "NYC"}}} becomes {"user__address__city": "NYC"}
NESTED_FIELD_DELIMITER = "__"

# Delimiter used to append list indices when flattening arrays
# Example: {"tags": ["python", "sql"]} becomes {"tags_0": "python", "tags_1": "sql"}
LIST_ITEM_DELIMITER = "_"
