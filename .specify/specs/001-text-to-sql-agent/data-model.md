# Data Model: AI-Powered Text-to-SQL Query Agent

**Feature**: 001-text-to-sql-agent  
**Date**: February 3, 2026  
**Purpose**: Entity schemas, relationships, and validation rules

---

## Overview

This document defines the core entities for the Text-to-SQL agent system. All entities support the query lifecycle: natural language input → SQL generation → execution → results delivery.

---

## Entity Definitions

### 1. NaturalLanguageQuery

**Purpose**: Captures user's original question in plain language

**Fields**:
```python
@dataclass
class NaturalLanguageQuery:
    query_id: UUID                    # Unique identifier
    session_id: str                   # Browser session ID
    user_input: str                   # Original natural language text
    timestamp: datetime               # When query was submitted
    intent: QueryIntent              # Classified intent (data/non-data/ambiguous)
    confidence: float                # Intent classification confidence (0-1)
```

**Validation Rules**:
- `user_input`: Non-empty, max 1000 characters
- `confidence`: Range 0.0-1.0
- `session_id`: Must match active Streamlit session

**State Transitions**:
```
submitted → classifying_intent → [routing_to_sql | requesting_clarification | error]
```

**Relationships**:
- One Query → Many SQLQuery attempts (1:N)
- One Session → Many Queries (1:N)

---

### 2. BusinessTermMapping

**Purpose**: Maps business acronyms and aliases to database schema elements

**Fields**:
```python
@dataclass
class BusinessTermMapping:
    mapping_id: UUID
    term_alias: str                  # Business term (e.g., "USNC", "GBV")
    canonical_term: str              # Standard name (e.g., "US and Canada", "Gross Booking Value")
    table_name: str                  # PostgreSQL table
    column_name: str | None          # Column (None if table-level mapping)
    value_mapping: dict | None       # Value translation (e.g., {"USNC": [1, 2]})
    description: str                 # Human-readable explanation
    category: str                    # Type: region, metric, time_period, etc.
```

**Validation Rules**:
- `term_alias`: Unique, case-insensitive, 2-50 characters
- `table_name`: Must exist in PostgreSQL information_schema
- `column_name`: If provided, must exist in specified table
- `value_mapping`: Valid JSON dict

**Relationships**:
- Many Aliases → One Column (N:1)
- One Table → Many Mappings (1:N)

**Example Entries**:
```python
[
    BusinessTermMapping(
        term_alias="USNC",
        canonical_term="US and Canada",
        table_name="bookings",
        column_name="region_id",
        value_mapping={"USNC": [1, 2]},
        category="region"
    ),
    BusinessTermMapping(
        term_alias="GBV",
        canonical_term="Gross Booking Value",
        table_name="bookings",
        column_name="booking_amount",
        category="metric"
    ),
    BusinessTermMapping(
        term_alias="Q4 2024",
        canonical_term="Fourth Quarter 2024",
        table_name="bookings",
        column_name="booking_date",
        value_mapping={"start": "2024-10-01", "end": "2024-12-31"},
        category="time_period"
    )
]
```

---

### 3. SQLQuery

**Purpose**: Generated SQL statement and execution metadata

**Fields**:
```python
@dataclass
class SQLQuery:
    sql_id: UUID
    query_id: UUID                   # Links to NaturalLanguageQuery
    generated_sql: str               # The SQL statement
    attempt_number: int              # Retry attempt (1-3)
    status: SQLStatus                # draft, executing, success, error
    error_message: str | None        # If status = error
    metadata_used: list[MetadataEntry]  # Schema info provided to LLM
    execution_time_ms: int | None    # Query duration
    row_count: int | None            # Result row count
    created_at: datetime
```

**Validation Rules**:
- `generated_sql`: Non-empty, must start with SELECT (read-only queries)
- `attempt_number`: Range 1-3
- `status`: One of draft | executing | success | error

**State Transitions**:
```
draft → validating → executing → [success | error] 
error → draft (if retry available)
```

**Relationships**:
- One NaturalLanguageQuery → Many SQLQuery (retries)
- One SQLQuery → One QueryResult (on success)

**SQL Safety Constraints**:
- Only SELECT statements allowed (enforced by parser)
- No DDL operations (CREATE, ALTER, DROP)
- No DML operations (INSERT, UPDATE, DELETE)
- Query timeout: 30 seconds max

---

### 4. QueryResult

**Purpose**: Data returned from SQL execution

**Fields**:
```python
@dataclass
class QueryResult:
    result_id: UUID
    sql_id: UUID                     # Links to SQLQuery
    column_names: list[str]          # Result column headers
    row_count: int                   # Total rows in result
    data_sample: list[dict] | None   # First 1000 rows for display
    execution_time_ms: int           # Query execution duration
    exceeded_limit: bool             # True if row_count > 100,000
    export_available: bool           # True if export generated
    created_at: datetime
```

**Validation Rules**:
- `row_count`: Non-negative integer
- `data_sample`: Max 1000 rows for in-browser display
- `exceeded_limit`: Set to True if `row_count > 100000`

**Relationships**:
- One SQLQuery → One QueryResult
- One QueryResult → Optional VerificationRequest

**Data Handling Logic**:
```python
if row_count <= 1000:
    # Display all rows in UI
    data_sample = all_rows
    export_available = False
elif row_count <= 100000:
    # Display first 1000, offer export
    data_sample = first_1000_rows
    export_available = True
else:
    # Auto-export, minimal display
    data_sample = first_100_rows
    export_available = True
    exceeded_limit = True
```

---

### 5. ConversationContext

**Purpose**: Maintains query history and state within a browser session

**Fields**:
```python
@dataclass
class ConversationContext:
    session_id: str                  # Streamlit session ID
    query_history: list[QuerySummary]  # Last 10 queries
    active_filters: dict             # Current WHERE clauses
    last_metric: str | None          # Last metric queried
    last_table: str | None           # Last table accessed
    last_time_period: dict | None    # Last date range
    created_at: datetime
    last_updated: datetime
```

**Sub-Entity: QuerySummary**:
```python
@dataclass
class QuerySummary:
    query_id: UUID
    nl_query: str                    # User's question
    generated_sql: str               # SQL that executed
    row_count: int                   # Result size
    key_filters: dict                # Extracted filters (region, date, etc.)
```

**Validation Rules**:
- `query_history`: Max 10 entries, oldest auto-removed
- `session_id`: Must be valid Streamlit session
- Auto-cleared when browser session ends

**Lifecycle**:
```
created (on first query) → updated (on each new query) → cleared (on session end)
```

**Usage in Context-Aware Queries**:
```python
# Example: "Compare with Q4 2023"
context = get_context(session_id)
last_query = context.query_history[-1]

# Reuse metric and region from last query
new_filters = last_query.key_filters.copy()
new_filters['time_period'] = 'Q4 2023'
```

---

### 6. MetadataEntry

**Purpose**: Searchable database schema information

**Fields**:
```python
@dataclass
class MetadataEntry:
    metadata_id: UUID
    table_name: str                  # PostgreSQL table
    column_name: str | None          # Column (None for table-level)
    data_type: str                   # PostgreSQL data type
    business_aliases: list[str]      # Alternative names
    description: str                 # Human-readable explanation
    sample_values: list[str] | None  # Example data (first 5 values)
    usage_examples: list[str]        # Sample queries using this column
    is_aggregate_table: bool         # True if pre-aggregated mart
```

**Validation Rules**:
- `table_name`: Must exist in information_schema.tables
- `column_name`: If provided, must exist in information_schema.columns
- `business_aliases`: Max 10 aliases per entry
- `sample_values`: Max 5 examples

**PostgreSQL Storage**:
```sql
CREATE TABLE metadata_entries (
    metadata_id UUID PRIMARY KEY,
    table_name VARCHAR(255) NOT NULL,
    column_name VARCHAR(255),
    data_type VARCHAR(100),
    business_aliases TEXT[],  -- Array of strings
    description TEXT,
    sample_values TEXT[],
    usage_examples TEXT[],
    is_aggregate_table BOOLEAN DEFAULT FALSE,
    search_vector tsvector  -- For full-text search
);

CREATE INDEX idx_metadata_fts ON metadata_entries USING gin(search_vector);
CREATE INDEX idx_metadata_trigram ON metadata_entries USING gin(business_aliases gin_trgm_ops);
```

**Search Queries**:
```sql
-- Fuzzy match on business terms
SELECT * FROM metadata_entries 
WHERE similarity(ANY(business_aliases), 'USNC') > 0.6;

-- Full-text search
SELECT * FROM metadata_entries
WHERE search_vector @@ to_tsquery('english', 'booking & value');
```

---

### 7. VerificationRequest

**Purpose**: Audit trail for human review of AI-generated results

**Fields**:
```python
@dataclass
class VerificationRequest:
    request_id: UUID
    query_id: UUID                   # Links to original query
    result_id: UUID                  # Links to results
    requester_info: str              # Who requested verification
    request_reason: str              # Why verification needed
    status: VerificationStatus       # pending, reviewed, approved, flagged
    analyst_notes: str | None        # Reviewer comments
    issues_found: list[str] | None   # Problems identified
    corrected_sql: str | None        # If SQL needed correction
    created_at: datetime
    reviewed_at: datetime | None
```

**Validation Rules**:
- `request_reason`: Non-empty, max 500 characters
- `status`: pending → reviewed → [approved | flagged]
- `analyst_notes`: Required if status = flagged

**State Transitions**:
```
pending → under_review → [approved | flagged | needs_correction]
```

**Relationships**:
- One QueryResult → Optional VerificationRequest (0:1)
- One VerificationRequest → Many QueryResults (corrections)

**Workflow**:
1. User clicks "Request Verification" button
2. System creates VerificationRequest with all query details
3. Email/Slack notification sent to analyst team
4. Analyst reviews: NL query, generated SQL, results, permissions
5. Analyst approves or flags with notes
6. If flagged, corrections logged for future training

---

### 8. AuditLog

**Purpose**: Immutable record of all system actions

**Fields**:
```python
@dataclass
class AuditLog:
    log_id: UUID
    timestamp: datetime
    action: AuditAction              # query_submitted, sql_generated, sql_executed, error_occurred, etc.
    query_id: UUID | None
    session_id: str
    details: dict                    # Action-specific metadata
    execution_time_ms: int | None
    error_message: str | None
```

**Action Types**:
```python
class AuditAction(Enum):
    QUERY_SUBMITTED = "query_submitted"
    INTENT_CLASSIFIED = "intent_classified"
    SQL_GENERATED = "sql_generated"
    SQL_EXECUTED = "sql_executed"
    ERROR_OCCURRED = "error_occurred"
    RETRY_ATTEMPTED = "retry_attempted"
    RESULT_EXPORTED = "result_exported"
    VERIFICATION_REQUESTED = "verification_requested"
```

**Validation Rules**:
- Append-only (no updates or deletes)
- `timestamp`: Auto-generated, immutable
- `details`: Valid JSON

**PostgreSQL Storage**:
```sql
CREATE TABLE audit_logs (
    log_id UUID PRIMARY KEY,
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    action VARCHAR(100) NOT NULL,
    query_id UUID,
    session_id VARCHAR(255),
    details JSONB,
    execution_time_ms INTEGER,
    error_message TEXT
);

CREATE INDEX idx_audit_timestamp ON audit_logs(timestamp DESC);
CREATE INDEX idx_audit_query ON audit_logs(query_id);
```

**Retention Policy**:
- Minimum 90 days
- Archive to cold storage after 1 year
- Never delete (compliance requirement)

---

## Entity Relationships Diagram

```
┌─────────────────────┐
│ ConversationContext │ 
│  (session_state)    │
└──────────┬──────────┘
           │ 1:N
           ▼
┌─────────────────────┐       ┌──────────────────┐
│ NaturalLanguageQuery│──────▶│  AuditLog        │
│                     │ logs  │  (immutable)     │
└──────────┬──────────┘       └──────────────────┘
           │ 1:N
           ▼
┌─────────────────────┐       ┌──────────────────┐
│     SQLQuery        │──────▶│  MetadataEntry   │
│  (retries/attempts) │ uses  │  (schema info)   │
└──────────┬──────────┘       └────────┬─────────┘
           │ 1:1                       │
           ▼                           │ N:N
┌─────────────────────┐                │
│   QueryResult       │◀───────────────┘
│                     │        references
└──────────┬──────────┘
           │ 0:1
           ▼
┌─────────────────────┐       ┌──────────────────┐
│ VerificationRequest │       │BusinessTermMapping│
│                     │       │   (terminology)   │
└─────────────────────┘       └──────────────────┘
```

---

## Data Validation Summary

| Entity | Key Constraints |
|--------|----------------|
| NaturalLanguageQuery | Max 1000 chars, confidence 0-1 |
| BusinessTermMapping | Unique aliases, valid DB references |
| SQLQuery | SELECT only, max 3 attempts, 30s timeout |
| QueryResult | Max 100K rows in-browser, auto-export beyond |
| ConversationContext | Max 10 query history, session-scoped |
| MetadataEntry | Valid schema references, indexed for search |
| VerificationRequest | Required notes if flagged |
| AuditLog | Append-only, 90-day minimum retention |

---

## Implementation Notes

**Database Schema**:
- Use PostgreSQL 14+ with UUID extension
- Enable pg_trgm extension for fuzzy matching
- Create indexes for full-text search
- Partition audit_logs by month for performance

**Session State**:
- ConversationContext stored in `st.session_state` (not database)
- Serializes to dict for LLM context
- Auto-cleared on browser close per requirement

**Security**:
- All SQL validated as SELECT-only before execution
- Database user has read-only permissions (enforced at DB level)
- No user-supplied SQL allowed - only LLM-generated

**Performance Considerations**:
- Cache frequently accessed MetadataEntries in memory
- Index business_aliases for fast fuzzy search
- Limit query_history to last 10 to prevent context overflow
- Use connection pooling for PostgreSQL

---

**Next**: See `contracts/` for interface definitions using these entities
