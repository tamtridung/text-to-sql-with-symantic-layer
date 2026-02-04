# Quickstart Guide: Sample Data & Streamlit UI

**Feature**: Sample Data Generation and Streamlit UI Redesign  
**Audience**: Developers, testers, and end users  
**Version**: 1.0.0  
**Updated**: 2026-02-03

## 🚀 Getting Started in 3 Minutes

### Prerequisites

- Python 3.11 or higher
- 200MB free disk space
- Modern web browser (Chrome, Firefox, Safari, Edge)

### Installation

```bash
# Clone repository
cd "/Users/tamtran/Downloads/Text-to-sql-Finch Uber"

# Install dependencies
pip install -r requirements.txt

# Additional dependencies for this feature
pip install duckdb pyarrow streamlit

# Verify installation
python -c "import duckdb, pyarrow, streamlit; print('✓ All dependencies installed')"
```

### First Run

```bash
# Default sample data is already included in data/default/
# Just launch the app
streamlit run src/ui/app.py
```

The app will automatically:
1. Load the default sample dataset (~1,000 records)
2. Open in your browser at `http://localhost:8501`
3. Display a welcome message confirming sample data mode

### Your First Query

1. In the text input area, type: **"Show me total revenue by region"**
2. Click **"Generate SQL & Run"**
3. View the generated SQL in the expandable section
4. See results in a formatted table
5. Try suggested follow-up questions below the results

**🎉 Congratulations!** You've successfully run your first query without setting up a database.

## 📊 Sample Dataset Overview

The default dataset represents an e-commerce business with **5 related tables**:

| Table | Records | Description |
|-------|---------|-------------|
| **regions** | 10 | Geographic regions (US, Canada, Europe, Asia) |
| **customers** | 200 | Customer accounts with contact info |
| **products** | 100 | Product catalog with prices and inventory |
| **orders** | 400 | Customer purchase orders |
| **transactions** | 290 | Order line items (products per order) |

**Total**: ~1,000 records across all tables

### Sample Schema

```
regions
  ├─ customers (region_id → regions.id)
      └─ orders (customer_id → customers.id)
          └─ transactions (order_id → orders.id)
              └─ products (product_id → products.id)
```

### Browse the Schema

1. Open the **Schema Browser** in the left sidebar
2. Expand any table to see columns and data types
3. Click table names to see sample data

## 🔧 Generating Custom Sample Data

### CLI Usage

```bash
# Generate a small dataset (testing)
python scripts/generate_sample_data.py \
  --output-dir data/small \
  --customers 50 \
  --products 25 \
  --orders 100 \
  --regions 5 \
  --transactions 75

# Generate a large dataset (performance testing)
python scripts/generate_sample_data.py \
  --output-dir data/large \
  --customers 5000 \
  --products 1000 \
  --orders 50000 \
  --regions 50 \
  --transactions 70000 \
  --seed 123

# Use specific date range
python scripts/generate_sample_data.py \
  --output-dir data/q1-2025 \
  --date-start 2025-01-01 \
  --date-end 2025-03-31
```

### Python API

```python
from src.services.sample_data.generator import SampleDataGenerator, GeneratorConfig
from pathlib import Path
from datetime import date

# Configure generation
config = GeneratorConfig(
    num_customers=500,
    num_products=200,
    num_orders=1000,
    num_regions=10,
    num_transactions=700,
    seed=42,
    date_range_start=date(2024, 1, 1),
    date_range_end=date(2025, 12, 31),
    output_path=Path("data/my-dataset")
)

# Generate
generator = SampleDataGenerator(config)
result = generator.generate()

# Check result
if result.validation_errors:
    print(f"Errors: {result.validation_errors}")
else:
    print(f"✓ Generated {sum(result.tables_generated.values())} records")
    print(f"  Time: {result.generation_time_seconds:.1f}s")
```

### Switching Datasets in UI

1. Open the **Dataset Selector** dropdown in the sidebar
2. Select your custom dataset (e.g., "large", "small", "q1-2025")
3. The app will reload with the new dataset
4. All queries will now run against the selected data

**Note**: Dataset names are discovered automatically from the `data/` directory.

## 🎨 UI Features Guide

### Sidebar

**Dataset Selector**
- Switch between multiple sample datasets
- Shows record count for each dataset

**Connection Mode**
- Toggle between "Sample Data" and "Database Connection"
- Sample Data: No setup required (default)
- Database: Connect to your PostgreSQL database (optional)

**Schema Browser**
- Expandable tree view of all tables
- Shows column names and data types
- Click to copy table/column names

**Settings**
- Rows per page: 10-100 (default: 50)
- Show SQL by default: Yes/No
- Export format: CSV or Excel

### Main Area

**Query Input**
- Natural language query text area
- Example queries (clickable buttons)
- Submit button ("Generate SQL & Run")

**SQL Display** (Expandable)
- Generated SQL with syntax highlighting
- Execution time indicator
- Copy button for easy sharing
- Expanded by default (collapsible)

**Results Table**
- Paginated results (50 rows per page by default)
- Sortable columns (click headers)
- Download buttons (CSV, Excel)
- Row/column count summary

**Follow-up Suggestions**
- 3-5 contextual suggestions below results
- Click to populate query input
- Examples:
  - "Break down by category"
  - "Compare to last quarter"
  - "Show top 10 only"

**Conversation History** (Collapsible)
- Timeline of all queries in session
- Rerun any previous query
- Clear history button
- Shows last 20 queries

## 📚 Example Queries

### Basic Queries

```
Show me all customers
List all products under $50
What are the latest 10 orders?
```

### Aggregations

```
Show me total revenue by region
Count orders by status
What's the average order value?
```

### Joins

```
Who are the top 10 customers by total spending?
What products are selling best this quarter?
Show me revenue per product category
```

### Time-based

```
Compare revenue this month vs last month
Show orders placed in December 2024
What's the trend in daily order volume?
```

### Complex Analytics

```
Which regions have the highest average order value?
Show me customers who haven't ordered in 90 days
What's the revenue distribution across product categories?
```

## 🔄 Switching to Database Mode

If you want to connect to a real PostgreSQL database:

1. **Configure connection** in `config/database.yaml`:
   ```yaml
   host: localhost
   port: 5432
   database: mydb
   user: myuser
   password: mypassword
   ```

2. **Toggle in UI**:
   - Open sidebar
   - Select "Database Connection" in Connection Mode
   - App will validate connection and switch modes

3. **Fallback to Sample Data**:
   - If connection fails, app automatically falls back to sample data
   - You'll see a notification in the UI
   - Fix credentials and try again

## 🧪 Testing Your Setup

### Validate Sample Data

```bash
# Check data integrity
python scripts/validate_sample_data.py data/default

# Expected output:
# ✓ All 5 Parquet files found
# ✓ Record counts match: 1000 total
# ✓ Referential integrity valid
# ✓ Business rules validated
# ✓ Schema version: 1.0.0
```

### Run Integration Tests

```bash
# Test end-to-end query workflow
pytest tests/integration/test_sample_data_workflow.py -v

# Test UI components
pytest tests/integration/test_ui_query_workflow.py -v
```

### Performance Benchmark

```bash
# Generate large dataset
python scripts/generate_sample_data.py --output-dir data/large --orders 50000

# Measure query performance
python -m timeit -s "
from src.services.sample_data.duckdb_adapter import DuckDBAdapter
from pathlib import Path
adapter = DuckDBAdapter(Path('data/large'))
" "adapter.execute_query('SELECT * FROM orders LIMIT 1000')"

# Expected: < 100ms per query
```

## 🐛 Troubleshooting

### Issue: "No sample data found"

**Solution**:
```bash
# Regenerate default dataset
python scripts/generate_sample_data.py --output-dir data/default
```

### Issue: "DuckDB import error"

**Solution**:
```bash
# Install DuckDB
pip install duckdb pyarrow
```

### Issue: "Streamlit not found"

**Solution**:
```bash
# Install Streamlit
pip install streamlit
```

### Issue: "Query timeout"

**Solution**:
- Add `LIMIT` clause to your query
- Simplify complex joins
- Or increase timeout in settings

### Issue: "Memory error with large dataset"

**Solution**:
- Use smaller `rows_per_page` setting
- Add `LIMIT` to queries
- Generate smaller dataset for testing

## 📖 Additional Resources

### Documentation

- [Data Model](data-model.md) - Detailed schema documentation
- [Sample Data Generator Contract](contracts/sample-data-generator.md) - API reference
- [DuckDB Adapter Contract](contracts/duckdb-adapter.md) - Query engine reference
- [UI Components Contract](contracts/streamlit-ui-components.md) - Component API

### Code Examples

```python
# Example: Programmatic query execution
from src.services.sample_data.duckdb_adapter import DuckDBAdapter
from pathlib import Path

adapter = DuckDBAdapter(dataset_path=Path("data/default"))

# Run query
results = adapter.execute_query("""
    SELECT r.name, COUNT(o.id) AS order_count, SUM(o.total_amount) AS revenue
    FROM regions r
    JOIN customers c ON r.id = c.region_id
    JOIN orders o ON c.id = o.customer_id
    WHERE o.status = 'delivered'
    GROUP BY r.name
    ORDER BY revenue DESC
""")

print(results)
```

### Community

- GitHub Issues: Report bugs or request features
- Discussions: Ask questions and share tips
- Wiki: Community-contributed guides and examples

## 🎯 Next Steps

1. **Explore**: Try the example queries above
2. **Customize**: Generate your own sample dataset
3. **Integrate**: Connect your own database (optional)
4. **Extend**: Add new tables to sample data schema
5. **Share**: Export queries and results to share with team

## ✨ Tips & Best Practices

### Query Performance

- Always use `LIMIT` for exploratory queries
- Filter early (use `WHERE` before `JOIN` when possible)
- Avoid `SELECT *` on large tables

### UI Productivity

- Use example queries as templates
- Save common queries in conversation history
- Export results for offline analysis

### Sample Data Quality

- Use the same `seed` for reproducible datasets
- Validate data after generation
- Document your custom schema in DATA_DICTIONARY.md

### Error Recovery

- Check Schema Browser for available tables/columns
- Review generated SQL for syntax errors
- Use conversation history to track what worked

---

**Need Help?**  
Check the [troubleshooting section](#-troubleshooting) or open an issue on GitHub.

**Ready to code?**  
See [Implementation Plan](plan.md) and [Contracts](contracts/) for technical details.
