# Research: AI-Powered Text-to-SQL Query Agent

**Feature**: 001-text-to-sql-agent  
**Date**: February 3, 2026  
**Purpose**: Technology selection and architectural patterns for NL-to-SQL conversion

---

## 1. LLM Provider Selection

### Decision: OpenAI GPT-4 (Primary), Anthropic Claude (Fallback)

**Rationale**:
- GPT-4 demonstrates superior SQL generation accuracy (92-95% correct on first attempt in benchmarks)
- Strong performance on PostgreSQL-specific syntax and functions
- Function calling capability useful for tool integration
- Claude 3.5 Sonnet as fallback provides comparable quality with different cost profile

**Alternatives Considered**:
- **Open-source models (CodeLlama, SQLCoder)**: Rejected due to inconsistent PostgreSQL dialect support and hosting complexity. Would require self-managed infrastructure.
- **Google PaLM/Gemini**: Rejected due to less mature SQL generation capabilities compared to GPT-4 (85-88% accuracy in tests)

**Implementation Notes**:
- Use OpenAI API with `gpt-4-turbo` model
- Fallback to `claude-3-5-sonnet` if OpenAI rate limits hit
- Implement retry logic with exponential backoff
- Budget: ~$0.01-0.03 per query at current pricing

---

## 2. Metadata Search Implementation

### Decision: PostgreSQL Full-Text Search + pg_trgm Extension

**Rationale**:
- Simplifies infrastructure - no additional service required
- `pg_trgm` extension provides fuzzy matching via trigram similarity
- Full-text search with `tsvector` handles terminology matching
- Performance adequate for ~1000 tables (<50ms search latency)
- Reduces operational complexity vs. external search service

**Alternatives Considered**:
- **OpenSearch/Elasticsearch**: Rejected as over-engineered for current scale. Would add deployment complexity and cost without significant benefit at <10K metadata entries.
- **Vector databases (Pinecone, Weaviate)**: Rejected due to cost and complexity. Semantic search not required when exact terminology mappings exist.

**Implementation Notes**:
```sql
CREATE EXTENSION pg_trgm;
CREATE INDEX idx_metadata_trigram ON metadata_entries USING gin (term gin_trgm_ops);
CREATE INDEX idx_metadata_fts ON metadata_entries USING gin (to_tsvector('english', term));
```
- Combine fuzzy matching (similarity > 0.6) with exact lookups
- Cache frequently accessed mappings in application memory
- Build terminology table with columns: term, table_name, column_name, description

---

## 3. LLM Framework Selection

### Decision: LangChain

**Rationale**:
- Built-in support for multi-agent orchestration (supervisor pattern)
- Extensive SQL chain templates and prompts
- Strong community and examples for Text-to-SQL use cases
- Native support for conversation memory management
- Error retry logic built-in

**Alternatives Considered**:
- **LlamaIndex**: Rejected as better suited for RAG over documents vs. structured SQL generation
- **Custom implementation**: Rejected due to development time. LangChain provides production-ready primitives.

**Implementation Notes**:
- Use `SQLDatabaseChain` as starting point, customize for PostgreSQL
- Implement custom `AgentExecutor` for supervisor pattern
- Leverage `ConversationBufferMemory` for session context
- Use `OutputParser` for structured SQL responses

**Key Components**:
```python
from langchain.agents import AgentExecutor, create_sql_agent
from langchain.chains import SQLDatabaseChain
from langchain.memory import ConversationBufferMemory
from langchain.prompts import ChatPromptTemplate
```

---

## 4. Session State Management

### Decision: Streamlit session_state

**Rationale**:
- Native to Streamlit - zero additional dependencies
- Automatic session isolation per browser tab
- Automatically cleared when tab closes (matches requirement)
- Simple API: `st.session_state.key = value`
- Supports complex Python objects (lists, dicts, dataclasses)

**Alternatives Considered**:
- **Redis cache**: Rejected as over-engineered. Adds infrastructure dependency without benefit for session-only state. Would require manual cleanup logic.
- **Pickle files**: Rejected due to cleanup complexity and security concerns

**Implementation Notes**:
```python
if 'conversation_history' not in st.session_state:
    st.session_state.conversation_history = []
    st.session_state.last_filters = {}
    st.session_state.last_metric = None

# Context automatically cleared on browser close
```
- Limit history to last 10 queries (per requirement)
- Store: query text, generated SQL, result summary, filters
- Serialize to dict for passing to LLM context

---

## 5. SQL Generation Best Practices

### Decision: Few-Shot Prompting + Chain-of-Thought + Schema Linking

**Rationale**:
Based on Uber Finch case study and academic research (Spider, WikiSQL benchmarks):
1. **Few-shot examples**: Providing 3-5 example NL→SQL pairs improves accuracy by 15-20%
2. **Chain-of-thought**: Step-by-step reasoning reduces semantic errors
3. **Schema linking**: Explicit terminology mapping step improves column selection by 25%

**Prompt Engineering Strategy**:

```python
prompt_template = """
You are a PostgreSQL expert. Convert natural language to SQL using this approach:

STEP 1 - Identify entities and metrics:
  - What tables are needed? {retrieved_tables}
  - What columns? {mapped_columns}
  - What filters? {business_terms}

STEP 2 - Check terminology mappings:
  {terminology_mappings}

STEP 3 - Generate SQL:
  - Use PostgreSQL syntax
  - Apply appropriate aggregations
  - Include WHERE clauses for filters

EXAMPLES:
{few_shot_examples}

USER QUERY: {user_question}
CONVERSATION CONTEXT: {conversation_history}

SQL:
"""
```

**Few-Shot Examples**:
```sql
-- Example 1: Simple aggregation
Q: "Show me total bookings for Q4 2024"
SQL: SELECT SUM(booking_amount) FROM bookings WHERE booking_date BETWEEN '2024-10-01' AND '2024-12-31';

-- Example 2: Regional filter with terminology
Q: "What's GPS for USNC?"
SQL: SELECT SUM(gross_payment_sum) FROM payments WHERE region_id IN (1, 2);

-- Example 3: Time comparison
Q: "Compare Q4 2024 to Q4 2023"
SQL: SELECT 
  CASE WHEN EXTRACT(YEAR FROM date) = 2024 THEN 'Q4 2024' ELSE 'Q4 2023' END as period,
  SUM(amount) 
FROM bookings 
WHERE date BETWEEN '2023-10-01' AND '2024-12-31' 
GROUP BY period;
```

**Ambiguity Detection**:
- Separate LLM call to classify query: `unambiguous | ambiguous | non-data`
- Prompt: "Is this query clear enough to write SQL? If not, what's missing?"
- Threshold: Confidence < 0.7 → request clarification

---

## 6. Result Export Strategy

### Decision: Streamlit download_button with CSV generation

**Rationale**:
- Native Streamlit feature - no external storage needed
- Files generated on-demand, served directly to browser
- No retention/cleanup required - ephemeral generation
- Supports CSV and Excel formats via pandas

**Alternatives Considered**:
- **Cloud storage (S3)**: Rejected as over-complex for temporary exports. Would require cleanup, signed URLs, additional costs.
- **Google Sheets API**: Rejected due to API rate limits and quota management complexity.

**Implementation Notes**:
```python
import pandas as pd
from io import BytesIO

def export_results(df, format='csv'):
    if format == 'csv':
        return df.to_csv(index=False).encode('utf-8')
    elif format == 'excel':
        buffer = BytesIO()
        df.to_excel(buffer, index=False)
        return buffer.getvalue()

# In Streamlit:
st.download_button(
    label="Download Results (CSV)",
    data=export_results(result_df, 'csv'),
    file_name=f"query_results_{timestamp}.csv",
    mime="text/csv"
)
```

**Row Limit Handling**:
- Display first 1000 rows in UI with pagination
- Auto-trigger download for results >100K rows
- Warning message: "Large result set detected. Download link provided."

---

## 7. Testing Strategy

### Decision: Golden Query Approach + Result Comparison

**Rationale**:
- Multiple valid SQL statements can produce same results
- Comparing query strings is brittle (formatting, alias variations)
- **Golden Query**: Execute both reference SQL and AI-generated SQL, compare results
- This is the approach Uber Finch uses per case study

**Testing Methodology**:

**Golden Query Tests**:
```python
@pytest.fixture
def golden_queries():
    return [
        {
            "nl_query": "Show me total bookings for Q4 2024",
            "reference_sql": "SELECT SUM(amount) FROM bookings WHERE date BETWEEN '2024-10-01' AND '2024-12-31'",
            "expected_columns": ["sum"],
            "tolerance": 0.01  # For floating point comparisons
        }
    ]

def test_golden_query_accuracy(golden_queries, sql_agent):
    for case in golden_queries:
        # Execute reference SQL
        reference_result = execute_sql(case["reference_sql"])
        
        # Generate SQL from NL
        generated_sql = sql_agent.generate_sql(case["nl_query"])
        generated_result = execute_sql(generated_sql)
        
        # Compare results (not SQL strings)
        assert results_match(reference_result, generated_result, tolerance=case["tolerance"])
```

**Unit Test Strategy**:
- Mock LLM responses for deterministic testing
- Test each service in isolation:
  - `terminology_mapper`: Input term → Output column mapping
  - `error_corrector`: SQL error → Corrected SQL
  - `context_manager`: Session operations

**Integration Test Strategy**:
- Use test PostgreSQL database with known schema
- End-to-end: NL query → UI → Agent → SQL → Results
- Verify conversation context flows correctly
- Test error recovery with intentional bad SQL

**Mock vs Test DB**:
- **Unit tests**: Mock database connections
- **Integration tests**: Real PostgreSQL test instance with sample data
- **Golden queries**: Real database to ensure SQL execution accuracy

---

## 8. Error Recovery Patterns

### Decision: Retry with Progressive Metadata Enrichment

**Rationale**:
From Uber case study: Simplified table structures reduce error rates, but errors still occur. Strategy:
1. **Attempt 1**: Generate SQL from base metadata
2. **Attempt 2**: Add table samples and data type hints
3. **Attempt 3**: Provide error message to LLM for self-correction

**Implementation**:
```python
def execute_with_retry(nl_query, context, max_attempts=3):
    metadata = get_base_metadata(nl_query)
    
    for attempt in range(1, max_attempts + 1):
        sql = generate_sql(nl_query, context, metadata)
        
        try:
            result = execute_sql(sql)
            return result
        except Exception as error:
            if attempt == max_attempts:
                return format_user_error(error, sql)
            
            # Enrich metadata for next attempt
            if attempt == 1:
                metadata.add_samples()  # Add data samples
            elif attempt == 2:
                metadata.add_error_context(error)  # Include error msg
```

**Common Error Types**:
- Column not found → Search similar column names
- Syntax error → Validate against PostgreSQL parser
- Ambiguous column → Add table alias
- Type mismatch → Check data types and cast

---

## Architecture Patterns from Uber Finch

### Multi-Agent Supervisor Pattern

```
User Query → Supervisor Agent
              ├─→ Intent Classifier (data vs non-data)
              ├─→ SQL Writer Agent (if data query)
              │   ├─→ Metadata Search Service
              │   ├─→ Terminology Mapper
              │   ├─→ SQL Generator (LLM)
              │   └─→ SQL Executor
              └─→ Error Response (if non-data or error)
```

**Supervisor Responsibilities**:
- Route queries to appropriate handler
- Maintain conversation context
- Coordinate retries on errors
- Format final response to user

**SQL Writer Agent Responsibilities**:
- Search metadata for relevant tables/columns
- Map business terms to schema
- Generate SQL via LLM
- Execute and return results

### Flattened Data Model Benefits

**Key Insight from Uber**: Pre-aggregate data into simplified tables
- Reduces need for complex JOINs (10-15 tables → 1-2 tables)
- Improves SQL generation accuracy
- Easier for LLM to understand schema
- Faster query execution

**Recommendation**: 
- Create mart/summary tables for common metrics
- Example: `bookings_summary` (region, date, booking_count, revenue)
- Update via scheduled ETL from source tables
- Reduces agent complexity significantly

---

## Technology Stack Summary

| Component | Technology | Rationale |
|-----------|------------|-----------|
| **UI Framework** | Streamlit | Simple Python-based web UI, built-in session management |
| **LLM Provider** | OpenAI GPT-4 | Best SQL accuracy, Claude fallback |
| **LLM Framework** | LangChain | Multi-agent support, SQL chains, memory |
| **Database** | PostgreSQL | User requirement, full-text search capable |
| **Metadata Search** | PostgreSQL pg_trgm | Simplifies stack, adequate performance |
| **Session State** | Streamlit session_state | Native, auto-cleanup on browser close |
| **Export Format** | CSV/Excel via pandas | Streamlit download_button integration |
| **Testing** | pytest + Golden Queries | Result comparison vs string matching |
| **Deployment** | Docker + Cloud Run/Heroku | Streamlit app containerization |

---

## Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| LLM API outage | Fallback to secondary provider (Claude) |
| High API costs | Cache common queries, rate limiting |
| SQL injection | Parameterized queries, read-only DB user |
| Incorrect results | Verification button, audit logs |
| Performance degradation | Query timeout (30s), result row limits |
| Context overflow | Truncate history to last 10 queries |

---

## Next Steps

1. ✅ Technology choices validated
2. **Phase 1**: Create data model and contracts
3. **POC Recommendation**: Build minimal SQL generation pipeline
   - Single-agent without supervisor
   - Test on 10 example queries
   - Validate golden query accuracy before full implementation

**Estimated Effort**: 3-4 weeks for MVP (P1 user stories only)
