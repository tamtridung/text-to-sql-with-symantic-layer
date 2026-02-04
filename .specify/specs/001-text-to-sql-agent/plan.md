# Implementation Plan: AI-Powered Text-to-SQL Query Agent

**Branch**: `001-text-to-sql-agent` | **Date**: February 3, 2026 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-text-to-sql-agent/spec.md`

## Summary

Build a browser-based AI agent using Streamlit that converts natural language queries into PostgreSQL SQL statements. The system translates business terminology to database schema, maintains conversation context within browser sessions, handles up to 100,000 row results, and provides automatic error correction. Core value: eliminate manual SQL writing for business analysts querying data metrics.

## Technical Context

**Language/Version**: Python 3.11+  
**Primary Dependencies**: Streamlit (UI), LangChain (LLM orchestration), OpenAI/Anthropic API (LLM), psycopg2 (PostgreSQL), OpenSearch (metadata search)  
**Storage**: PostgreSQL database (user data), OpenSearch (metadata repository), session state (conversation context)  
**Testing**: pytest (unit/integration), Golden Query testing (SQL validation)  
**Target Platform**: Web browser (Streamlit deployment on Linux server)  
**Project Type**: Web application (single-page)  
**Performance Goals**: <10s query response time, 99.5% uptime during business hours  
**Constraints**: 100,000 row display limit, 10 query conversation context limit, 3 error retry attempts, session-based state only  
**Scale/Scope**: Internal tool, ~100-500 concurrent users, ~1000 database tables with terminology mappings

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Status**: Constitution template is placeholder-only. No specific project principles defined yet.

**Action**: Since constitution contains only placeholder content, proceeding with industry-standard best practices:
- Modular architecture with clear separation of concerns
- Test-driven development for critical SQL generation logic
- Comprehensive logging for audit trails
- Security-first approach with database-level permissions

**Re-check Required**: After Phase 1 design completion

## Project Structure

### Documentation (this feature)

```text
specs/001-text-to-sql-agent/
├── plan.md              # This file
├── research.md          # Phase 0 - Technology decisions and patterns
├── data-model.md        # Phase 1 - Entity schemas and relationships
├── quickstart.md        # Phase 1 - Setup and usage guide
└── contracts/           # Phase 1 - API/component interfaces
    ├── llm_agent.py     # LLM agent interface
    ├── metadata_search.py  # Metadata repository interface
    └── sql_executor.py  # Database query interface
```

### Source Code (repository root)

```text
text-to-sql-agent/
├── src/
│   ├── ui/
│   │   ├── app.py                    # Streamlit main app
│   │   ├── chat_interface.py         # Chat UI components
│   │   └── result_display.py         # Result rendering and export
│   ├── agents/
│   │   ├── supervisor.py             # Orchestration agent
│   │   ├── sql_writer.py             # SQL generation agent
│   │   └── query_validator.py        # Ambiguity detection
│   ├── services/
│   │   ├── metadata_search.py        # OpenSearch integration
│   │   ├── terminology_mapper.py     # Business term translation
│   │   ├── sql_executor.py           # PostgreSQL execution
│   │   ├── error_corrector.py        # SQL error recovery
│   │   └── context_manager.py        # Session state management
│   ├── models/
│   │   ├── query.py                  # Query entities
│   │   ├── result.py                 # Result entities
│   │   └── metadata.py               # Schema metadata
│   └── utils/
│       ├── logger.py                 # Audit logging
│       ├── exporters.py              # CSV/Excel export
│       └── validators.py             # Input validation
├── tests/
│   ├── unit/
│   │   ├── test_terminology_mapper.py
│   │   ├── test_sql_writer.py
│   │   └── test_error_corrector.py
│   ├── integration/
│   │   ├── test_end_to_end_query.py
│   │   └── test_context_flow.py
│   └── golden_queries/
│       └── test_sql_accuracy.py      # Golden query validation
├── config/
│   ├── database.yaml                 # DB connection config
│   ├── llm.yaml                      # LLM provider config
│   └── terminology.json              # Business term mappings
├── requirements.txt
├── README.md
└── .env.example                      # Environment template
```

**Structure Decision**: Single web application structure selected. The agent is a unified Streamlit app with clear service layer separation (UI → Agents → Services → Database). No need for separate backend/frontend as Streamlit provides full-stack capabilities in Python.

## Complexity Tracking

> No constitution violations - template only contains placeholders. Proceeding with standard best practices.

---

## Phase 0: Research & Technology Selection

### Research Questions

1. **LLM Provider Selection**: Which LLM API provides best SQL generation accuracy?
   - Evaluate: OpenAI GPT-4, Anthropic Claude, open-source models
   - Criteria: SQL syntax accuracy, cost per query, API reliability
   - **Decision needed**: Primary LLM provider

2. **Metadata Search Implementation**: How to efficiently search database metadata and terminology?
   - Evaluate: OpenSearch, Elasticsearch, vector databases (Pinecone, Weaviate), simple PostgreSQL full-text search
   - Criteria: Fuzzy matching capability, setup complexity, query latency
   - **Decision needed**: Metadata search technology

3. **LLM Framework**: Which framework for building multi-agent system?
   - Evaluate: LangChain, LlamaIndex, custom implementation
   - Criteria: Agent orchestration features, context management, error handling
   - **Decision needed**: LLM orchestration framework

4. **Session State Management**: How to maintain conversation context in Streamlit?
   - Evaluate: Streamlit session_state, Redis cache, in-memory with pickle
   - Criteria: Simplicity, session isolation, auto-cleanup on browser close
   - **Decision needed**: Context storage approach

5. **SQL Generation Best Practices**: Proven patterns for NL → SQL conversion?
   - Research: Few-shot prompting, chain-of-thought, schema linking techniques
   - Research: Error recovery patterns, ambiguity detection methods
   - **Decision needed**: SQL generation prompt engineering strategy

6. **Result Export Strategy**: Best approach for large dataset exports?
   - Evaluate: Direct file download, cloud storage (S3), temporary URL generation
   - Criteria: User experience, file size limits, security
   - **Decision needed**: Export mechanism for >100K row results

7. **Testing Strategy**: How to validate SQL generation accuracy?
   - Research: Golden query approach, semantic equivalence testing
   - Research: Mock vs. test database strategies
   - **Decision needed**: Testing methodology for SQL correctness

### Research Output

**Target**: `research.md` containing:
- Technology selection decisions with rationale
- Rejected alternatives and why
- Architecture patterns from Uber Finch case study
- Best practices for each technology choice
- Proof-of-concept findings (if rapid prototypes created)

---

## Phase 1: Design & Contracts

### Data Model Design

**Target**: `data-model.md` containing:

**Entities**:
1. **NaturalLanguageQuery**
   - Fields: query_id, user_input, timestamp, session_id
   - Validation rules: non-empty, max 1000 characters
   - State transitions: submitted → parsing → executing → completed/failed

2. **BusinessTermMapping**
   - Fields: term_alias, database_column, table_name, value_mapping
   - Relationships: Many aliases → One column
   - Validation: Unique aliases, valid database references

3. **SQLQuery**
   - Fields: query_id, generated_sql, attempt_number, status
   - Relationships: One NLQuery → Multiple SQLQuery (retries)
   - State: draft → validating → executing → success/error

4. **QueryResult**
   - Fields: query_id, row_count, execution_time_ms, result_data
   - Relationships: One SQLQuery → One QueryResult
   - Constraints: Max 100,000 rows in-memory, export if exceeded

5. **ConversationContext**
   - Fields: session_id, query_history, active_filters, last_metric
   - Relationships: One Session → Multiple Queries
   - Lifecycle: Created on first query, cleared on session end

6. **MetadataEntry**
   - Fields: table_name, column_name, data_type, business_aliases, description
   - Relationships: One Table → Multiple Columns → Multiple Aliases
   - Searchability: Indexed for fuzzy search

7. **VerificationRequest**
   - Fields: request_id, query_id, requester, analyst_notes, status
   - Relationships: One QueryResult → Optional VerificationRequest
   - Workflow: pending → reviewed → approved/flagged

8. **AuditLog**
   - Fields: log_id, query_id, action, timestamp, metadata
   - Immutability: Append-only log
   - Retention: 90 days minimum

### API Contracts

**Target**: `contracts/` directory with interface definitions:

**1. LLM Agent Interface** (`llm_agent.py`):
```python
class LLMAgent(Protocol):
    def generate_sql(self, nl_query: str, context: dict, metadata: list) -> SQLResponse
    def detect_ambiguity(self, nl_query: str) -> AmbiguityResult
    def explain_error(self, error_msg: str, sql: str) -> str
```

**2. Metadata Search Interface** (`metadata_search.py`):
```python
class MetadataSearch(Protocol):
    def search_terms(self, query_terms: list[str]) -> list[MetadataEntry]
    def fuzzy_match_column(self, term: str, threshold: float) -> list[ColumnMatch]
    def get_table_schema(self, table_name: str) -> TableSchema
```

**3. SQL Executor Interface** (`sql_executor.py`):
```python
class SQLExecutor(Protocol):
    def execute_query(self, sql: str, timeout_seconds: int) -> QueryResult
    def validate_syntax(self, sql: str) -> ValidationResult
    def check_row_count(self, sql: str) -> int
```

**4. Context Manager Interface** (`context_manager.py`):
```python
class ContextManager(Protocol):
    def get_context(self, session_id: str) -> ConversationContext
    def update_context(self, session_id: str, query: Query, result: Result) -> None
    def clear_context(self, session_id: str) -> None
```

### Quickstart Guide

**Target**: `quickstart.md` containing:

**Prerequisites**:
- Python 3.11+
- PostgreSQL 14+ with sample database
- OpenAI/Anthropic API key
- OpenSearch instance (or selected alternative)

**Setup Steps**:
1. Clone repository
2. Install dependencies: `pip install -r requirements.txt`
3. Configure database connection in `config/database.yaml`
4. Set API keys in `.env` file
5. Load initial terminology mappings: `python scripts/load_terminology.py`
6. Initialize metadata index: `python scripts/index_metadata.py`

**Running the Application**:
```bash
streamlit run src/ui/app.py
```

**First Query Example**:
- Navigate to http://localhost:8501
- Type: "Show me total revenue for Q4 2024"
- Observe: Query processing steps, generated SQL, results

**Testing the System**:
```bash
# Unit tests
pytest tests/unit/

# Integration tests (requires test database)
pytest tests/integration/

# Golden query validation
pytest tests/golden_queries/
```

**Common Issues**:
- Database connection errors → Check `config/database.yaml`
- LLM API timeouts → Verify API key and rate limits
- Metadata not found → Run `scripts/index_metadata.py`

---

## Phase 1 Completion: Agent Context Update

**Action Required**: Run agent context update script

```bash
.\.specify\scripts\powershell\update-agent-context.ps1 -AgentType copilot
```

This will update `.github/copilot-instructions.md` with:
- Technology stack: Python, Streamlit, LangChain, PostgreSQL, OpenSearch
- Architecture patterns: Multi-agent supervisor pattern
- Key interfaces from contracts/
- Coding standards for this project

---

## Post-Phase 1: Constitution Re-check

**Re-evaluation**:
- ✅ Modular architecture: Clear separation (UI → Agents → Services → Data)
- ✅ Testability: Unit tests for each service, integration tests for flows
- ✅ Security: Database-level permissions, no app-level auth complexity
- ✅ Observability: Comprehensive audit logging built into design
- ✅ Simplicity: Single Streamlit app, no microservices overhead

**Status**: Design aligns with best practices. No constitution violations.

---

## Next Steps

After `/speckit.plan` completion:

1. **Review Generated Artifacts**:
   - `research.md` - Validate technology choices
   - `data-model.md` - Confirm entity schemas
   - `contracts/` - Review interfaces
   - `quickstart.md` - Verify setup instructions

2. **Run `/speckit.tasks`**: Generate detailed implementation tasks from this plan

3. **Begin Implementation**: Start with Phase 0 research POCs, then Phase 1 contract implementations

---

**Plan Status**: ✅ Complete
**Generated Files**: plan.md (this file), research.md, data-model.md, quickstart.md, contracts/
**Branch**: 001-text-to-sql-agent
**Ready for**: `/speckit.tasks` command
