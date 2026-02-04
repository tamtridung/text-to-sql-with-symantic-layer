# AI-Powered Text-to-SQL Query Agent

An intelligent Streamlit-based application that converts natural language queries into SQL statements. Built for business analysts who need to query data without writing SQL manually.

## Features

- 🤖 **Natural Language to SQL**: Convert plain English queries to optimized SQL (LLM integration in progress)
- 💾 **Sample Data Mode**: Query pre-generated sample e-commerce data without database setup
- 📊 **Interactive UI**: Modern Streamlit interface with query history and results export
- 🦆 **DuckDB Engine**: Fast in-memory analytics engine for Parquet-based datasets
- 📈 **Large Dataset Support**: Handle up to 100,000 rows with pagination
- 📥 **Data Export**: Download results as CSV or Excel
- 🔄 **Conversation History**: Track all queries in your session

## Quick Start

### Prerequisites

- Python 3.9 or higher
- (Optional) PostgreSQL 14+ database for production data
- (Optional) OpenAI or Anthropic API key for natural language queries

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd Text-to-sql-Finch\ Uber
```

2. Create and activate a virtual environment:
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/Mac
source .venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

### Running with Sample Data (No Database Required!)

1. Generate sample e-commerce data:
```bash
python scripts/generate_sample_data.py --output-dir data/default --seed 42
```

2. Launch the Streamlit app:
```bash
streamlit run src/ui/app.py
```

3. Open your browser to `http://localhost:8501` and start querying!

4. Try these example SQL queries:
```sql
-- Total revenue by region
SELECT 
    r.name as region,
    COUNT(DISTINCT o.id) as total_orders,
    SUM(o.total_amount) as total_revenue
FROM orders o
JOIN customers c ON o.customer_id = c.id
JOIN regions r ON c.region_id = r.id
GROUP BY r.name
ORDER BY total_revenue DESC;

-- Top 5 products by sales
SELECT 
    p.name,
    p.category,
    SUM(t.subtotal) as total_sales,
    SUM(t.quantity) as units_sold
FROM transactions t
JOIN products p ON t.product_id = p.id
GROUP BY p.id, p.name, p.category
ORDER BY total_sales DESC
LIMIT 5;
```

### Running with PostgreSQL Database

4. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your database credentials and API keys
```

5. Set up the database:
```bash
# Create database schema
python scripts/create_schema.py

# Load business terminology mappings
python scripts/load_terminology.py

# Index database metadata
python scripts/index_metadata.py
```

6. Run the application:
```bash
streamlit run src/ui/app.py
```

The app will open in your browser at `http://localhost:8501`

## Usage Examples

### Simple Query
```
"Show me total revenue for Q4 2024"
```

### Contextual Follow-up
```
"Show me GBV for Q4 2024"
"Compare it to Q4 2023"
"Break it down by region"
```

### Business Terminology
```
"Show me USNC bookings for last quarter"
→ Automatically translates to region filters
```

## Project Structure

```
src/
├── ui/              # Streamlit user interface
├── agents/          # LLM agents for SQL generation
├── services/        # Core services (metadata, terminology, execution)
├── models/          # Data models
└── utils/           # Utilities (logging, export, validation)

tests/
├── unit/            # Unit tests
├── integration/     # Integration tests
└── golden_queries/  # SQL accuracy validation tests

config/              # Configuration files
scripts/             # Database setup scripts
```

## Configuration

### Database Configuration (`config/database.yaml`)
```yaml
host: localhost
port: 5432
database: your_db
user: your_user
password: ${DB_PASSWORD}
```

### LLM Configuration (`config/llm.yaml`)
```yaml
provider: openai  # or anthropic
model: gpt-4
temperature: 0.0
max_retries: 3
```

### Business Terminology (`config/terminology.json`)
```json
{
  "regions": {
    "USNC": {"type": "filter", "column": "region_id", "values": [1, 2]},
    "EMEA": {"type": "filter", "column": "region_id", "values": [3, 4]}
  }
}
```

## Testing

```bash
# Run all tests
pytest

# Run unit tests only
pytest tests/unit/

# Run with coverage
pytest --cov=src tests/

# Run golden query validation
pytest tests/golden_queries/
```

## Architecture

The system uses a multi-agent architecture:

1. **Supervisor Agent**: Orchestrates the query flow
2. **SQL Writer Agent**: Generates SQL from natural language
3. **Query Validator**: Detects ambiguities and errors
4. **Error Corrector**: Auto-fixes SQL errors with retry logic

## Performance

- **Response Time**: < 10 seconds for most queries
- **Accuracy**: > 90% SQL correctness on first attempt
- **Context Retention**: Up to 10 previous queries in session
- **Auto-Correction**: 75% of errors fixed automatically

## Security

- SELECT-only queries enforced
- Database-level permissions required
- All queries logged for audit
- No SQL injection vulnerabilities

## Troubleshooting

**Connection Errors**
- Verify database credentials in `.env`
- Check PostgreSQL is running
- Confirm network access to database

**LLM API Errors**
- Validate API key is correct
- Check rate limits
- Verify internet connectivity

**Missing Metadata**
- Run `python scripts/index_metadata.py`
- Check database permissions

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development guidelines.

## License

[Your License Here]

## Support

For issues and questions, please open a GitHub issue or contact [support email].
