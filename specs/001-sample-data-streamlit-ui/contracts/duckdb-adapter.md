# Contract: DuckDB Adapter

**Module**: `src/services/sample_data/duckdb_adapter.py`  
**Purpose**: Query execution engine for Parquet-based sample data using DuckDB  
**Version**: 1.0.0

## Public Interface

### Python API

```python
from src.services.sample_data.duckdb_adapter import DuckDBAdapter
from pathlib import Path

# Initialize with dataset
adapter = DuckDBAdapter(dataset_path=Path("data/default"))

# Execute SQL query
results_df = adapter.execute_query("SELECT * FROM customers LIMIT 10")

# Get schema information
schema = adapter.get_table_schema("customers")
# Returns: {"id": "BIGINT", "name": "VARCHAR", "email": "VARCHAR", ...}

# List available tables
tables = adapter.list_tables()
# Returns: ["regions", "customers", "products", "orders", "transactions"]

# Close connection
adapter.close()
```

## Input Contract

### Initialization

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| dataset_path | Path | Yes | - | Path to directory containing Parquet files |
| read_only | bool | No | True | Whether connection is read-only |
| memory_limit | str | No | "512MB" | DuckDB memory limit |

**Validation**:
- `dataset_path` must exist and be a directory
- `dataset_path` must contain at least one `.parquet` file
- All Parquet files must have valid schema

### execute_query()

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| sql | str | Yes | SQL query to execute |
| params | Dict[str, Any] | No | Query parameters for prepared statements |
| timeout_seconds | int | No | Query timeout (default: 30) |

**Validation**:
- `sql` cannot be empty
- `sql` must be valid SQL (syntax checked by DuckDB)
- `timeout_seconds` must be > 0

## Output Contract

### Initialization Result

**Success**: Returns `DuckDBAdapter` instance with:
- Connection established to in-memory DuckDB database
- All Parquet files loaded as tables
- Schema validated against expected schema (if schema.json exists)

**Failure**: Raises exception

### execute_query() Result

**Returns**: `pandas.DataFrame` with query results

| Attribute | Type | Description |
|-----------|------|-------------|
| columns | List[str] | Column names |
| dtypes | Dict[str, dtype] | Column data types |
| shape | Tuple[int, int] | (num_rows, num_columns) |
| data | Various | Actual data values |

**Empty Result**: DataFrame with 0 rows but correct columns

### get_table_schema() Result

**Returns**: `Dict[str, str]` mapping column names to DuckDB types

```python
{
    "id": "BIGINT",
    "name": "VARCHAR",
    "email": "VARCHAR",
    "region_id": "BIGINT",
    "created_at": "TIMESTAMP"
}
```

### list_tables() Result

**Returns**: `List[str]` of table names (sorted alphabetically)

```python
["customers", "orders", "products", "regions", "transactions"]
```

## Error Handling

### Initialization Errors

| Exception | Condition | User Action |
|-----------|-----------|-------------|
| `FileNotFoundError` | dataset_path does not exist | Verify path, generate sample data |
| `ValueError` | No .parquet files found | Generate sample data first |
| `ValueError` | Schema validation failed | Regenerate sample data with correct schema |
| `duckdb.Error` | DuckDB initialization failed | Check DuckDB installation |

### Query Execution Errors

| Exception | Condition | User Action |
|-----------|-----------|-------------|
| `ValueError` | Empty SQL string | Provide valid SQL query |
| `duckdb.CatalogException` | Table/column not found | Check table/column names with list_tables()/get_table_schema() |
| `duckdb.ParserException` | SQL syntax error | Fix SQL syntax |
| `TimeoutError` | Query exceeded timeout | Simplify query or increase timeout |
| `MemoryError` | Query exceeded memory limit | Reduce result set size (add LIMIT) |

## Performance Contract

### Initialization Time

| Dataset Size | Expected Load Time | Memory Usage |
|--------------|-------------------|--------------|
| 1,000 records | < 100 ms | < 10 MB |
| 10,000 records | < 500 ms | < 50 MB |
| 100,000 records | < 2 seconds | < 200 MB |

**Note**: DuckDB uses lazy loading; actual Parquet scanning happens on first query

### Query Execution Time

| Query Type | Dataset Size | Expected Time |
|------------|--------------|---------------|
| Simple SELECT with LIMIT | Any | < 50 ms |
| Aggregation (GROUP BY) | 10,000 rows | < 200 ms |
| JOIN (2 tables) | 10,000 rows each | < 500 ms |
| JOIN (4 tables) | 10,000 rows each | < 1 second |
| Complex analytics | 100,000 rows | < 3 seconds |

**Timeout Default**: 30 seconds (configurable)

## SQL Compatibility Contract

### Supported SQL Features

DuckDB supports PostgreSQL-compatible SQL. The following are **guaranteed to work**:

1. **SELECT Queries**:
   ```sql
   SELECT * FROM customers WHERE region_id = 1 LIMIT 10
   SELECT name, email FROM customers ORDER BY name
   ```

2. **Aggregations**:
   ```sql
   SELECT region_id, COUNT(*) FROM customers GROUP BY region_id
   SELECT AVG(total_amount) FROM orders WHERE status = 'delivered'
   ```

3. **JOINs** (all types):
   ```sql
   SELECT c.name, o.total_amount
   FROM customers c
   INNER JOIN orders o ON c.id = o.customer_id
   ```

4. **Subqueries**:
   ```sql
   SELECT * FROM customers
   WHERE id IN (SELECT customer_id FROM orders WHERE total_amount > 100)
   ```

5. **Window Functions**:
   ```sql
   SELECT name, total_amount,
          ROW_NUMBER() OVER (ORDER BY total_amount DESC) AS rank
   FROM orders
   ```

6. **CTEs (WITH clauses)**:
   ```sql
   WITH top_customers AS (
     SELECT customer_id, SUM(total_amount) AS total
     FROM orders GROUP BY customer_id
   )
   SELECT c.name, tc.total
   FROM customers c JOIN top_customers tc ON c.id = tc.customer_id
   ```

### Unsupported Features (vs. PostgreSQL)

1. **Write Operations**: INSERT, UPDATE, DELETE (read-only mode)
2. **DDL**: CREATE TABLE, ALTER TABLE (tables loaded from Parquet)
3. **Transactions**: BEGIN, COMMIT, ROLLBACK (not needed for read-only)
4. **Stored Procedures**: CREATE FUNCTION, CREATE PROCEDURE
5. **User Management**: GRANT, REVOKE, CREATE USER

**Mitigation**: These features are not needed for sample data querying. If attempted, DuckDB will raise `duckdb.Error` with clear message.

## Schema Introspection Contract

### Information Schema Support

DuckDB provides `information_schema` views compatible with PostgreSQL:

```python
# List all tables
tables_df = adapter.execute_query("""
    SELECT table_name
    FROM information_schema.tables
    WHERE table_schema = 'main'
""")

# Get column information
columns_df = adapter.execute_query("""
    SELECT table_name, column_name, data_type
    FROM information_schema.columns
    WHERE table_schema = 'main'
    ORDER BY table_name, ordinal_position
""")
```

**Guarantee**: Existing metadata search code that queries `information_schema` will work unchanged.

## Connection Lifecycle Contract

### Singleton Pattern

```python
# Use @st.cache_resource for Streamlit to cache connection
@st.cache_resource
def get_duckdb_adapter(dataset_path: str) -> DuckDBAdapter:
    return DuckDBAdapter(dataset_path=Path(dataset_path))

# Connection reused across Streamlit reruns
adapter = get_duckdb_adapter("data/default")
```

### Manual Lifecycle

```python
# Context manager support
with DuckDBAdapter(dataset_path=Path("data/default")) as adapter:
    results = adapter.execute_query("SELECT * FROM customers")
    # Connection automatically closed on exit

# Manual lifecycle
adapter = DuckDBAdapter(dataset_path=Path("data/default"))
try:
    results = adapter.execute_query("SELECT * FROM customers")
finally:
    adapter.close()
```

### Thread Safety

**Not Thread-Safe**: Each thread should create its own `DuckDBAdapter` instance

```python
# BAD: Sharing adapter across threads
adapter = DuckDBAdapter(...)
thread1 = Thread(target=lambda: adapter.execute_query("..."))
thread2 = Thread(target=lambda: adapter.execute_query("..."))

# GOOD: Each thread has its own adapter
def query_in_thread():
    adapter = DuckDBAdapter(dataset_path=Path("data/default"))
    adapter.execute_query("...")
    adapter.close()

thread1 = Thread(target=query_in_thread)
thread2 = Thread(target=query_in_thread)
```

## Data Type Mapping Contract

### Parquet → DuckDB → Pandas

| Parquet Type | DuckDB Type | Pandas Type | Notes |
|--------------|-------------|-------------|-------|
| INT64 | BIGINT | int64 | |
| STRING | VARCHAR | object | |
| TIMESTAMP(us) | TIMESTAMP | datetime64[ns] | Microsecond precision |
| DATE | DATE | datetime64[ns] | Date only, time=00:00:00 |
| DECIMAL(10,2) | DECIMAL(10,2) | object or float64 | May lose precision |
| BOOL | BOOLEAN | bool | |
| NULL | NULL | None (NaN for numeric) | |

**Important**: DECIMAL values may be returned as `float64` (losing precision) or `object` (string representation). For financial calculations, use DuckDB's DECIMAL type directly in SQL.

## Examples

### Basic Query

```python
adapter = DuckDBAdapter(dataset_path=Path("data/default"))

# Simple query
customers = adapter.execute_query("""
    SELECT id, name, email
    FROM customers
    WHERE region_id = 1
    LIMIT 10
""")

print(customers.head())
```

### Complex Analytics

```python
# Revenue by region with rankings
query = """
WITH regional_revenue AS (
  SELECT
    r.name AS region,
    SUM(o.total_amount) AS total_revenue
  FROM regions r
  JOIN customers c ON r.id = c.region_id
  JOIN orders o ON c.id = o.customer_id
  WHERE o.status = 'delivered'
  GROUP BY r.name
)
SELECT
  region,
  total_revenue,
  RANK() OVER (ORDER BY total_revenue DESC) AS rank
FROM regional_revenue
ORDER BY total_revenue DESC
"""

results = adapter.execute_query(query)
```

### Parameterized Queries

```python
# Using query parameters (prevents SQL injection)
query = """
SELECT name, email
FROM customers
WHERE region_id = $region_id
  AND created_at >= $start_date
"""

results = adapter.execute_query(
    query,
    params={
        "region_id": 1,
        "start_date": "2024-01-01"
    }
)
```

### Error Handling

```python
try:
    results = adapter.execute_query("SELECT * FROM nonexistent_table")
except duckdb.CatalogException as e:
    print(f"Table not found: {e}")
    available_tables = adapter.list_tables()
    print(f"Available tables: {available_tables}")
```

## Testing Requirements

### Unit Tests

1. Test initialization with valid/invalid dataset paths
2. Test query execution with various SQL constructs
3. Test error handling (invalid SQL, missing tables, timeout)
4. Test schema introspection methods
5. Test connection lifecycle (open, close, context manager)

### Integration Tests

1. Load default sample dataset, execute 10+ realistic queries
2. Test joins across all tables
3. Test aggregations and window functions
4. Verify results match expected values (with known sample data)
5. Test information_schema queries

### Performance Tests

1. Benchmark initialization time for different dataset sizes
2. Benchmark query execution time for different query types
3. Measure memory usage during query execution
4. Verify query timeout enforcement

## Version History

- **1.0.0** (2026-02-03): Initial contract
  - DuckDB integration with Parquet files
  - PostgreSQL-compatible SQL support
  - Information schema support
  - Query timeout and error handling
