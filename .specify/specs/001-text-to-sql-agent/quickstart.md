# Quickstart Guide: AI-Powered Text-to-SQL Query Agent

**Feature**: 001-text-to-sql-agent  
**Date**: February 3, 2026  
**Audience**: Developers setting up the system for the first time

---

## Prerequisites

Before starting, ensure you have:

- **Python 3.11 or higher** installed
- **PostgreSQL 14+** with a sample database containing business data
- **API Key** from OpenAI or Anthropic for LLM access
- **Git** for cloning the repository
- **pip** or **poetry** for dependency management
- **Virtual environment** tool (venv, conda, virtualenv)

**System Requirements**:
- 4GB RAM minimum (8GB recommended)
- 2GB disk space for dependencies
- Internet connection for LLM API calls

---

## Installation

### 1. Clone Repository

```bash
git clone https://github.com/your-org/text-to-sql-agent.git
cd text-to-sql-agent
```

### 2. Create Virtual Environment

```bash
# Using venv
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# OR using conda
conda create -n text-to-sql python=3.11
conda activate text-to-sql
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Key dependencies installed**:
- `streamlit` - Web UI framework
- `langchain` - LLM orchestration
- `openai` - OpenAI API client
- `anthropic` - Anthropic API client (fallback)
- `psycopg2-binary` - PostgreSQL driver
- `pandas` - Data manipulation and export
- `pytest` - Testing framework
- `python-dotenv` - Environment variable management

---

## Configuration

### 1. Database Setup

**Create configuration file**: `config/database.yaml`

```yaml
postgresql:
  host: localhost
  port: 5432
  database: your_database_name
  user: readonly_user          # READ-ONLY user (critical for security)
  password: ${DB_PASSWORD}     # From environment variable
  connect_timeout: 10
  options: -c statement_timeout=30000  # 30 second query timeout
```

**Create read-only database user**:

```sql
-- As PostgreSQL admin
CREATE USER readonly_user WITH PASSWORD 'secure_password';
GRANT CONNECT ON DATABASE your_database TO readonly_user;
GRANT USAGE ON SCHEMA public TO readonly_user;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly_user;

-- Ensure future tables are also read-only
ALTER DEFAULT PRIVILEGES IN SCHEMA public
GRANT SELECT ON TABLES TO readonly_user;
```

### 2. LLM API Configuration

**Create configuration file**: `config/llm.yaml`

```yaml
llm:
  primary_provider: openai     # or anthropic
  fallback_provider: anthropic # or openai
  
  openai:
    model: gpt-4-turbo
    api_key: ${OPENAI_API_KEY}  # From environment
    temperature: 0.1             # Low for consistency
    max_tokens: 1000
    timeout: 30
  
  anthropic:
    model: claude-3-5-sonnet-20241022
    api_key: ${ANTHROPIC_API_KEY}
    temperature: 0.1
    max_tokens: 1000
    timeout: 30
```

### 3. Environment Variables

**Create `.env` file** (copy from `.env.example`):

```bash
# Database
DB_PASSWORD=your_secure_password

# LLM API Keys
OPENAI_API_KEY=sk-...your-key-here
ANTHROPIC_API_KEY=sk-ant-...your-key-here

# Application
APP_ENV=development
LOG_LEVEL=INFO
MAX_QUERY_HISTORY=10
RESULT_ROW_LIMIT=100000
```

**Security Note**: Never commit `.env` to version control. Add to `.gitignore`.

### 4. Load Business Terminology Mappings

**Create terminology file**: `config/terminology.json`

```json
[
  {
    "term_alias": "USNC",
    "canonical_term": "US and Canada",
    "table_name": "bookings",
    "column_name": "region_id",
    "value_mapping": {"USNC": [1, 2]},
    "category": "region",
    "description": "United States and Canada region"
  },
  {
    "term_alias": "GBV",
    "canonical_term": "Gross Booking Value",
    "table_name": "bookings",
    "column_name": "booking_amount",
    "category": "metric",
    "description": "Total booking amount before discounts"
  },
  {
    "term_alias": "Q4 2024",
    "canonical_term": "Fourth Quarter 2024",
    "table_name": "bookings",
    "column_name": "booking_date",
    "value_mapping": {"start": "2024-10-01", "end": "2024-12-31"},
    "category": "time_period",
    "description": "October 1 - December 31, 2024"
  }
]
```

**Load mappings into database**:

```bash
python scripts/load_terminology.py --file config/terminology.json
```

This creates/populates the `business_term_mappings` table in PostgreSQL.

### 5. Initialize Metadata Index

**Build searchable metadata index**:

```bash
python scripts/index_metadata.py --database your_database
```

This script:
1. Scans PostgreSQL `information_schema`
2. Extracts table and column definitions
3. Loads business terminology mappings
4. Creates full-text search indexes
5. Populates `metadata_entries` table

**Verify indexing**:

```bash
python scripts/index_metadata.py --verify
```

Expected output:
```
✓ Found 50 tables
✓ Indexed 500 columns
✓ Loaded 25 business term mappings
✓ Created trigram indexes for fuzzy search
✓ Full-text search indexes ready
```

---

## Running the Application

### Start Streamlit App

```bash
streamlit run src/ui/app.py
```

**Expected output**:
```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.1.10:8501
```

### Access the UI

1. Open browser to `http://localhost:8501`
2. You should see the chat interface
3. Text input box at bottom for queries

---

## First Query Example

### Example 1: Simple Metric Query

**User Input**:
```
Show me total revenue for Q4 2024
```

**Expected Behavior**:
1. Status updates appear:
   - "Analyzing your question..."
   - "Looking up business terms..."
   - "Building your query..."
   - "Retrieving data..."
2. Generated SQL displayed (collapsible section)
3. Results shown in table format
4. Execution time displayed

**Sample Result**:
```
Total Revenue (Q4 2024): $44,234,567.89
Execution Time: 2.3s
```

### Example 2: Regional Filter with Business Term

**User Input**:
```
What's the GPS value for USNC?
```

**Expected Behavior**:
1. System recognizes "GPS" = "Gross Payment Sum"
2. System recognizes "USNC" = region_id IN (1, 2)
3. Query executes automatically
4. Results displayed

**Generated SQL** (visible in UI):
```sql
SELECT SUM(gross_payment_sum) as gps_total
FROM payments
WHERE region_id IN (1, 2);
```

### Example 3: Contextual Follow-up

**First Query**:
```
Show me GBV for Q4 2024
```

**Follow-up Query** (without repeating context):
```
Compare it to Q4 2023
```

**Expected Behavior**:
1. System remembers "GBV" from previous query
2. Maintains time period format (Q4)
3. Generates comparison query automatically

**Generated SQL**:
```sql
SELECT 
  CASE 
    WHEN EXTRACT(YEAR FROM booking_date) = 2024 THEN 'Q4 2024'
    ELSE 'Q4 2023'
  END as period,
  SUM(booking_amount) as total_gbv
FROM bookings
WHERE booking_date BETWEEN '2023-10-01' AND '2024-12-31'
GROUP BY period;
```

---

## Testing the System

### Run Unit Tests

```bash
# All unit tests
pytest tests/unit/ -v

# Specific module
pytest tests/unit/test_terminology_mapper.py -v
```

**Key test files**:
- `test_terminology_mapper.py` - Business term translation
- `test_sql_writer.py` - SQL generation logic
- `test_error_corrector.py` - Error recovery
- `test_metadata_search.py` - Schema search

### Run Integration Tests

**Requires test database with sample data**:

```bash
# Create test database
createdb text_to_sql_test
psql text_to_sql_test < tests/fixtures/sample_data.sql

# Run integration tests
pytest tests/integration/ -v
```

**Integration tests verify**:
- End-to-end query flow
- Conversation context persistence
- Error retry logic
- Result formatting and export

### Run Golden Query Tests

**Golden Query Testing** compares results, not SQL strings:

```bash
pytest tests/golden_queries/ -v
```

**Sample golden query test**:

```python
# tests/golden_queries/test_sql_accuracy.py
def test_q4_booking_query(sql_agent, test_db):
    # Reference SQL (known correct)
    reference_sql = """
        SELECT SUM(booking_amount) 
        FROM bookings 
        WHERE booking_date BETWEEN '2024-10-01' AND '2024-12-31'
    """
    reference_result = test_db.execute(reference_sql)
    
    # AI-generated SQL
    nl_query = "Show me total bookings for Q4 2024"
    generated_sql = sql_agent.generate_sql(nl_query)
    generated_result = test_db.execute(generated_sql)
    
    # Compare results (not SQL strings)
    assert results_match(reference_result, generated_result, tolerance=0.01)
```

---

## Common Issues & Troubleshooting

### Issue: Database Connection Error

**Error Message**:
```
psycopg2.OperationalError: could not connect to server
```

**Solutions**:
1. Verify PostgreSQL is running: `pg_isready`
2. Check `config/database.yaml` settings
3. Verify network access: `psql -h localhost -U readonly_user -d your_database`
4. Check `.env` has correct `DB_PASSWORD`

### Issue: LLM API Timeout

**Error Message**:
```
openai.error.Timeout: Request timed out
```

**Solutions**:
1. Verify API key in `.env`
2. Check internet connection
3. Try fallback provider (if OpenAI fails, tries Claude)
4. Increase timeout in `config/llm.yaml`

### Issue: Metadata Not Found

**Error Message**:
```
No tables found matching query terms
```

**Solutions**:
1. Run metadata indexing: `python scripts/index_metadata.py`
2. Verify terminology loaded: `SELECT COUNT(*) FROM business_term_mappings;`
3. Check PostgreSQL schema has tables with SELECT permissions

### Issue: SQL Generation Errors

**Error Message**:
```
Could not generate valid SQL from query
```

**Solutions**:
1. Check query clarity - try more specific wording
2. Verify business terms exist in `terminology.json`
3. Review logs: `tail -f logs/app.log`
4. Try simpler query first to verify system works

### Issue: Session State Not Persisting

**Problem**: Follow-up queries don't remember context

**Solutions**:
1. Verify browser allows cookies/session storage
2. Don't refresh page mid-conversation (clears session)
3. Check Streamlit session state in debug mode
4. Session is browser tab-specific - each tab is isolated

---

## Development Workflow

### Running with Hot Reload

Streamlit auto-reloads on code changes:

```bash
streamlit run src/ui/app.py --server.runOnSave true
```

### Viewing Logs

```bash
# Application logs
tail -f logs/app.log

# Streamlit logs
tail -f ~/.streamlit/logs/streamlit.log
```

### Debugging Mode

Enable verbose logging in `.env`:

```bash
LOG_LEVEL=DEBUG
```

This logs:
- All LLM prompts and responses
- Generated SQL before execution
- Metadata search results
- Session state updates

---

## Next Steps

1. **Add Your Business Terms**: Edit `config/terminology.json` with your specific acronyms
2. **Connect Your Database**: Update `config/database.yaml` with production DB (read-only user)
3. **Customize Few-Shot Examples**: Add examples in `config/few_shot_examples.json`
4. **Deploy to Production**: See `docs/deployment.md` for Heroku/Cloud Run instructions

---

## Getting Help

- **Documentation**: See `docs/` folder
- **API Reference**: See `contracts/` for interface definitions
- **Examples**: See `examples/` for sample queries
- **Issues**: Check GitHub Issues or create new one

---

## Summary

You should now have:
- ✅ Working Streamlit UI at `localhost:8501`
- ✅ PostgreSQL connected with read-only user
- ✅ LLM API configured (OpenAI/Anthropic)
- ✅ Metadata indexed and searchable
- ✅ Business terminology loaded
- ✅ Tests passing

**Try your first query**: `"Show me total bookings for last quarter"`
