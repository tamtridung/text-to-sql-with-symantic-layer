# Research: Sample Data Generation and Streamlit UI Redesign

**Feature**: 001-sample-data-streamlit-ui  
**Date**: 2026-02-03  
**Phase**: 0 - Research & Technology Decisions

## Executive Summary

This document consolidates research findings for implementing file-based sample data generation with DuckDB and redesigning the Streamlit UI. All technical decisions have been validated through the clarification process and are ready for implementation.

## Technology Stack Decisions

### 1. Sample Data Storage: Parquet + DuckDB

**Decision**: Use Apache Parquet file format with DuckDB embedded database engine

**Rationale**:
- **Parquet Benefits**:
  - Columnar storage optimized for analytical queries (10-100x faster than CSV for aggregations)
  - Excellent compression (typically 70-90% smaller than CSV)
  - Preserves data types natively (no parsing ambiguity)
  - Industry standard for analytics pipelines
  
- **DuckDB Benefits**:
  - Embedded (no server process required)
  - PostgreSQL-compatible SQL dialect (existing SQL generation logic works unchanged)
  - Zero-copy reads from Parquet files (minimal memory overhead)
  - Excellent performance on analytical workloads
  - Built-in support for reading/writing Parquet
  
- **Performance Metrics** (based on DuckDB benchmarks):
  - Load 1,000 records: <100ms
  - Load 100,000 records: <2 seconds
  - Complex JOIN queries on 10,000 records: <500ms
  - Memory footprint: ~10-50MB for typical datasets

**Alternatives Considered**:
- **CSV + pandas**: Simpler but 5-10x slower, requires full memory load, type inference errors
- **SQLite**: Good SQL support but file locking issues, slower analytical queries, larger file sizes
- **JSON**: Human-readable but extremely inefficient (10x+ larger files, slow parsing)

**Implementation Approach**:
- Use `pyarrow` or `fastparquet` for Parquet file generation
- Use `duckdb` Python package for query execution
- Store each table as separate `.parquet` file in `data/default/` directory
- Schema metadata in JSON for validation and documentation

### 2. Default Dataset Schema: E-commerce Domain

**Decision**: 5-table e-commerce schema (customers, orders, products, regions, transactions)

**Rationale**:
- **Universal Understanding**: E-commerce concepts familiar to all stakeholders
- **Rich Relationships**: Demonstrates 1:N, N:M, and hierarchical relationships
- **Realistic Queries**: Supports common analytical patterns (revenue by region, top customers, product performance)
- **Business Terminology**: Natural fit for terminology mapping feature
- **Scalability**: Easy to expand with more tables (categories, inventory, reviews) if needed

**Schema Design**:
```
regions (id, name, country)
  ↓ 1:N
customers (id, name, email, region_id, created_at)
  ↓ 1:N
orders (id, customer_id, order_date, status, total_amount)
  ↓ 1:N
transactions (id, order_id, product_id, quantity, unit_price, subtotal)
  ↑ N:1
products (id, name, category, price, stock_quantity)
```

**Default Record Distribution** (~1,000 total):
- regions: 10 records (US states, countries)
- customers: 200 records
- products: 100 records
- orders: 400 records (avg 2 per customer)
- transactions: 290 records (avg 0.7 products per order, some multi-item orders)

**Data Characteristics**:
- Temporal: 2-year date range (2024-01-01 to 2025-12-31)
- Realistic distributions: Power law for customers (20% generate 80% of orders), seasonal patterns
- Business terminology: Region codes (USNC, EMEA, APAC), status values (pending, shipped, delivered)
- Data quality: 95% complete (5% NULL values for optional fields)

**Alternatives Considered**:
- **Uber rides schema**: Too domain-specific, less universally understood
- **Generic "users/posts" schema**: Too simplistic, doesn't demonstrate business complexity
- **Healthcare/finance schemas**: Compliance concerns, specialized terminology

### 3. UI Layout: Sidebar Navigation Pattern

**Decision**: Streamlit sidebar for navigation/controls, main area for query/results

**Rationale**:
- **Industry Standard**: Follows patterns from Tableau, Metabase, Looker
- **Streamlit Native**: `st.sidebar` is first-class API, well-optimized
- **Space Efficiency**: Maximizes horizontal space for wide result tables
- **Workflow Separation**: Clear distinction between controls (sidebar) and content (main)
- **Responsive**: Sidebar collapses on mobile, expands on desktop

**Sidebar Components**:
1. Dataset selector (dropdown for multiple sample datasets)
2. Schema browser (expandable tree view of tables/columns)
3. Connection mode toggle (sample data vs. database)
4. Settings (display preferences, export options)
5. Help/documentation links

**Main Area Components**:
1. Query input (text area with example prompts)
2. Loading indicator (spinner with progress message)
3. SQL display (expandable accordion, syntax-highlighted)
4. Results table (paginated, sortable, filterable)
5. Follow-up suggestions (inline buttons below results)
6. Conversation history (collapsible timeline)

**Alternatives Considered**:
- **Single column**: Too much scrolling, poor space utilization
- **Two-column**: Limited horizontal space for tables, awkward on laptop screens
- **Tabbed interface**: Breaks workflow continuity, requires context switching

### 4. SQL Display: Expandable Accordion with Auto-scroll

**Decision**: Show SQL in expandable section (expanded by default), auto-scroll to results

**Rationale**:
- **Transparency**: SQL visible for learning and verification
- **Space Efficiency**: Can be collapsed to focus on results
- **User Control**: Expanded by default for educational value, collapsible for efficiency
- **Smooth UX**: Auto-scroll ensures users see results without manual scrolling
- **Syntax Highlighting**: Streamlit `st.code()` provides built-in highlighting

**Implementation**:
```python
with st.expander("Generated SQL", expanded=True):
    st.code(sql_query, language="sql")

# Auto-scroll implemented via JavaScript injection
st.components.v1.html("<script>window.scrollTo(0, document.body.scrollHeight);</script>")
```

**Alternatives Considered**:
- **Always visible split view**: Wastes vertical space, forces scrolling
- **Modal popup**: Hides SQL by default, extra clicks required
- **Side-by-side**: Limited horizontal space for wide queries

### 5. Follow-up Suggestions: Inline Buttons

**Decision**: Display 3-5 suggested follow-up questions as buttons below each result

**Rationale**:
- **Contextual**: Suggestions appear exactly where users need them (after seeing results)
- **Low Friction**: Single click populates query input
- **Copy-Friendly**: Buttons show full text, can be manually copied/edited
- **Non-Intrusive**: Don't interrupt workflow, easily ignored if not needed

**Suggestion Generation Strategy**:
1. **Template-based** (Phase 1): Predefined patterns based on query type
   - Aggregation → "Show me the breakdown by [dimension]"
   - Comparison → "Compare this to [time period]"
   - Top N → "Show me the bottom N instead"
   
2. **LLM-generated** (Future enhancement): Use conversation context to generate smart suggestions

**Example Implementation**:
```python
suggestions = ["Break down by region", "Compare to last year", "Show top 10 products"]
cols = st.columns(len(suggestions))
for i, suggestion in enumerate(suggestions):
    if cols[i].button(suggestion):
        st.session_state.query_input = suggestion
        st.rerun()
```

**Alternatives Considered**:
- **Sidebar panel**: Separated from context, requires looking away from results
- **Floating chips**: Always visible but can obscure content
- **Modal after query**: Interrupts workflow, requires dismissal

## Sample Data Generation Best Practices

### Deterministic Generation

**Strategy**: Use Faker library with fixed random seeds

```python
from faker import Faker
import random
import numpy as np

# Fixed seed for reproducibility
SEED = 42
fake = Faker()
Faker.seed(SEED)
random.seed(SEED)
np.random.seed(SEED)
```

**Benefits**:
- Same seed always produces same data
- Version control friendly (diffs show actual schema changes, not data changes)
- Reproducible test cases
- Consistent demos and documentation

### Realistic Data Distributions

**Power Law for Customers**: 20% of customers generate 80% of orders
```python
# Assign order counts following power law
customer_weights = np.random.pareto(a=1.5, size=num_customers)
customer_weights = customer_weights / customer_weights.sum()
order_counts = np.random.multinomial(num_orders, customer_weights)
```

**Seasonal Patterns**: Higher order volumes in Q4 (holidays)
```python
# Weight by month (Q4 gets 2x weight)
month_weights = [1, 1, 1, 1, 1, 1, 1, 1, 1.2, 1.5, 2.0, 2.0]
```

**Realistic Relationships**: Enforce referential integrity
```python
# Ensure every order has a valid customer_id
orders_df['customer_id'] = np.random.choice(customers_df['id'], size=num_orders)

# Ensure transactions reference valid orders and products
transactions_df['order_id'] = np.random.choice(orders_df['id'], size=num_transactions)
transactions_df['product_id'] = np.random.choice(products_df['id'], size=num_transactions)
```

### Performance Optimization

**Batch Generation**: Generate all records at once, then write Parquet files
```python
# Generate DataFrame
customers_df = generate_customers(num_customers)

# Write Parquet (PyArrow is fastest)
customers_df.to_parquet('data/default/customers.parquet', engine='pyarrow', compression='snappy')
```

**Compression**: Use Snappy compression (good balance of speed and size)
- Gzip: Better compression, slower read/write
- Snappy: Faster, slightly larger files (recommended)
- LZ4: Fastest, largest files

**Schema Validation**: Use PyArrow schemas for type enforcement
```python
import pyarrow as pa

customers_schema = pa.schema([
    ('id', pa.int64()),
    ('name', pa.string()),
    ('email', pa.string()),
    ('region_id', pa.int64()),
    ('created_at', pa.timestamp('us'))
])

customers_df.to_parquet('...', schema=customers_schema)
```

## Streamlit Best Practices

### Session State Management

**Pattern**: Use `st.session_state` for conversation history and preferences

```python
# Initialize on first run
if 'conversation_history' not in st.session_state:
    st.session_state.conversation_history = []
if 'active_dataset' not in st.session_state:
    st.session_state.active_dataset = 'default'

# Append to history
st.session_state.conversation_history.append({
    'query': user_input,
    'sql': generated_sql,
    'results': results_df,
    'timestamp': datetime.now()
})
```

### Caching Strategies

**Cache DuckDB Connection**: Prevent reconnection overhead
```python
@st.cache_resource
def get_duckdb_connection(dataset_path):
    conn = duckdb.connect(database=':memory:', read_only=False)
    # Load all Parquet files
    for table_file in Path(dataset_path).glob('*.parquet'):
        table_name = table_file.stem
        conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM '{table_file}'")
    return conn
```

**Cache Sample Data**: Load once per session
```python
@st.cache_data
def load_sample_dataset(dataset_name):
    dataset_path = f'data/{dataset_name}'
    return {
        'path': dataset_path,
        'tables': list_parquet_files(dataset_path),
        'schema': load_schema_metadata(dataset_path)
    }
```

### Performance Optimization

**Pagination for Large Results**: Display 50 rows per page
```python
page_size = 50
total_pages = len(results_df) // page_size + 1
page = st.number_input('Page', min_value=1, max_value=total_pages, value=1)
start_idx = (page - 1) * page_size
end_idx = start_idx + page_size
st.dataframe(results_df.iloc[start_idx:end_idx])
```

**Lazy Loading**: Don't render conversation history until expanded
```python
with st.expander("Conversation History", expanded=False):
    for i, entry in enumerate(reversed(st.session_state.conversation_history)):
        st.markdown(f"**Query {len(st.session_state.conversation_history) - i}**: {entry['query']}")
        st.dataframe(entry['results'].head(5))
```

## Integration with Existing Codebase

### SQL Executor Adaptation

**Current**: `sql_executor.py` uses psycopg2 for PostgreSQL

**Modification**: Add DuckDB adapter with same interface

```python
class SQLExecutor:
    def __init__(self, connection_type='database', connection_params=None):
        self.connection_type = connection_type
        if connection_type == 'database':
            self.conn = psycopg2.connect(**connection_params)
        elif connection_type == 'sample':
            self.conn = duckdb.connect(database=':memory:')
            self._load_sample_data(connection_params['dataset_path'])
    
    def execute_query(self, sql: str) -> pd.DataFrame:
        """Execute SQL and return results as DataFrame (works for both)"""
        return pd.read_sql(sql, self.conn)
```

### Metadata Search Adaptation

**Current**: Queries `information_schema` from PostgreSQL

**Modification**: DuckDB supports `information_schema` natively

```python
# This works for both PostgreSQL and DuckDB
schema_query = """
    SELECT table_name, column_name, data_type
    FROM information_schema.columns
    WHERE table_schema = 'main'
"""
```

### Terminology Mapper

**No Changes Required**: Operates on configuration files, agnostic to data source

### Context Manager

**No Changes Required**: Manages conversation state, agnostic to data source

## Risk Mitigation

### Risk 1: DuckDB Performance with Large Results

**Mitigation**:
- Implement LIMIT clauses in generated SQL (default LIMIT 1000)
- Add query timeout (30 seconds max)
- Use streaming cursors for very large results
- Provide warning UI for queries without LIMIT

### Risk 2: Sample Data Schema Drift

**Mitigation**:
- Schema validation on startup (compare Parquet schema to expected schema)
- Version schema definitions in `data/schemas/`
- Automated tests verify all sample datasets match schema
- Clear error messages if schema mismatch detected

### Risk 3: UI Performance Degradation

**Mitigation**:
- Aggressive caching with `@st.cache_data` and `@st.cache_resource`
- Pagination for all result tables (max 100 rows per page)
- Lazy loading for conversation history
- Debounce expensive operations (schema introspection)

### Risk 4: Breaking Existing Features

**Mitigation**:
- Comprehensive integration tests for dual-mode operation
- Test existing features (terminology, context, error recovery) with sample data
- Gradual rollout: sample data as default, database as opt-in
- Maintain backward compatibility with existing config files

## Implementation Priorities

### Phase 1: Core Sample Data (P1 - Week 1)
1. Sample data generator CLI
2. DuckDB adapter service
3. Parquet loader with schema validation
4. Default dataset (1,000 records)

### Phase 2: UI Redesign (P1 - Week 2)
1. Sidebar layout with dataset selector
2. Query input with examples
3. SQL accordion display
4. Results table with pagination
5. Export functionality

### Phase 3: Advanced Features (P2 - Week 3)
1. Follow-up suggestions (template-based)
2. Conversation history viewer
3. Schema browser
4. Custom dataset generation
5. Mode switching (sample ↔ database)

### Phase 4: Polish & Testing (P3 - Week 4)
1. Performance optimization
2. Integration tests
3. Documentation (README, quickstart)
4. Error handling edge cases
5. Cross-browser testing

## Conclusion

All technical decisions are validated and documented. No unknowns remain. Ready to proceed to Phase 1 (data modeling and contracts).
