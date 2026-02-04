# Tasks: AI-Powered Text-to-SQL Query Agent

**Input**: Design documents from `/specs/001-text-to-sql-agent/`  
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/  
**Feature**: Build a Streamlit-based AI agent that converts natural language to PostgreSQL SQL

**Tests**: No specific test requirements mentioned in spec - tests are OPTIONAL but recommended for critical SQL generation logic

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Based on plan.md, using **single project structure**:
- `text-to-sql-agent/src/` - Source code
- `text-to-sql-agent/tests/` - Test files
- `text-to-sql-agent/config/` - Configuration files

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [ ] T001 Create project directory structure per plan.md (src/, tests/, config/, contracts/)
- [ ] T002 Initialize Python 3.11+ project with requirements.txt (Streamlit, LangChain, OpenAI, psycopg2, pandas, pytest)
- [ ] T003 [P] Create .env.example file with environment variable templates (DB_PASSWORD, OPENAI_API_KEY, ANTHROPIC_API_KEY)
- [ ] T004 [P] Create .gitignore file (exclude .env, __pycache__, venv/, *.pyc)
- [ ] T005 [P] Setup logging configuration in src/utils/logger.py with audit trail formatting
- [ ] T006 [P] Create README.md with project overview and setup instructions from quickstart.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T007 Create PostgreSQL database schema for metadata_entries table with pg_trgm extension in scripts/create_schema.sql
- [ ] T008 Create PostgreSQL schema for business_term_mappings table in scripts/create_schema.sql
- [ ] T009 Create PostgreSQL schema for audit_logs table (append-only) in scripts/create_schema.sql
- [ ] T010 [P] Implement database connection management in src/utils/db_connection.py with connection pooling
- [ ] T011 [P] Create config/database.yaml configuration file for PostgreSQL connection settings
- [ ] T012 [P] Create config/llm.yaml configuration file for OpenAI/Anthropic API settings
- [ ] T013 Implement environment variable loader in src/utils/config_loader.py to parse YAML configs
- [ ] T014 [P] Create data models in src/models/query.py (NaturalLanguageQuery, QueryIntent, SQLQuery dataclasses)
- [ ] T015 [P] Create data models in src/models/result.py (QueryResult, QueryStatus dataclasses)
- [ ] T016 [P] Create data models in src/models/metadata.py (MetadataEntry, BusinessTermMapping dataclasses)
- [ ] T017 Create baseline scripts/load_terminology.py to load business term mappings from config/terminology.json into PostgreSQL
- [ ] T018 Create scripts/index_metadata.py to scan PostgreSQL information_schema and populate metadata_entries table with trigram indexes
- [ ] T019 [P] Setup pytest configuration in pytest.ini with test markers (unit, integration, golden_query)
- [ ] T020 [P] Create test fixtures in tests/conftest.py (test database, mock LLM, sample metadata)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Simple Data Query via Natural Language (Priority: P1) 🎯 MVP

**Goal**: Users can type natural language queries in Streamlit UI and receive SQL-generated results in <10 seconds

**Independent Test**: Open Streamlit app, type "Show me gross booking value for Q4 2024", verify correct results returned

### Implementation for User Story 1

- [ ] T021 [P] [US1] Create basic Streamlit app structure in src/ui/app.py with page config and session state initialization
- [ ] T022 [P] [US1] Implement chat interface UI components in src/ui/chat_interface.py with message history display
- [ ] T023 [P] [US1] Implement result display component in src/ui/result_display.py with table formatting and pagination
- [ ] T024 [P] [US1] Implement MetadataSearch service in src/services/metadata_search.py per contracts/metadata_search.py interface
- [ ] T025 [P] [US1] Implement TerminologyMapper service in src/services/terminology_mapper.py to map business terms to database columns
- [ ] T026 [US1] Implement LLMAgent for SQL generation in src/agents/sql_writer.py using LangChain with few-shot prompting
- [ ] T027 [US1] Create few-shot example configuration file in config/few_shot_examples.json with 5 NL→SQL example pairs
- [ ] T028 [US1] Implement SQLExecutor service in src/services/sql_executor.py per contracts/sql_executor.py interface
- [ ] T029 [US1] Add SQL syntax validation in src/services/sql_executor.py to ensure SELECT-only queries
- [ ] T030 [US1] Implement query execution with 30-second timeout in src/services/sql_executor.py
- [ ] T031 [US1] Add audit logging in src/services/sql_executor.py to log all queries, SQL, execution times
- [ ] T032 [US1] Wire Streamlit UI to backend services in src/ui/app.py (chat input → agents → SQL execution → result display)
- [ ] T033 [US1] Implement basic error handling in src/ui/app.py to display user-friendly error messages
- [ ] T034 [US1] Add result formatting logic in src/ui/result_display.py to display first 1000 rows with pagination

**Checkpoint**: At this point, User Story 1 should be fully functional - users can query with natural language and get results

---

## Phase 4: User Story 2 - Contextual Follow-up Queries (Priority: P1)

**Goal**: Users can ask follow-up questions without repeating context (e.g., "Compare with Q4 2023" after asking about Q4 2024)

**Independent Test**: Ask "Show me GBV for Q4 2024", then follow with "Compare it to Q4 2023" - verify system uses previous context

### Implementation for User Story 2

- [ ] T035 [P] [US2] Create ConversationContext data model in src/models/context.py with QuerySummary dataclass
- [ ] T036 [US2] Implement ContextManager service in src/services/context_manager.py to maintain session state (max 10 queries)
- [ ] T037 [US2] Add context extraction logic in src/services/context_manager.py to parse filters, metrics, time periods from queries
- [ ] T038 [US2] Update LLMAgent in src/agents/sql_writer.py to accept conversation context as input parameter
- [ ] T039 [US2] Modify few-shot prompting in src/agents/sql_writer.py to include conversation history in LLM context
- [ ] T040 [US2] Integrate ContextManager with Streamlit session state in src/ui/app.py using st.session_state
- [ ] T041 [US2] Update chat interface in src/ui/chat_interface.py to display conversation history with query summaries
- [ ] T042 [US2] Add session lifecycle management in src/ui/app.py to auto-clear context on browser close (Streamlit default behavior)
- [ ] T043 [US2] Test context retention logic to ensure max 10 query limit with oldest queries removed

**Checkpoint**: At this point, User Stories 1 AND 2 should both work - basic queries + contextual follow-ups

---

## Phase 5: User Story 3 - Business Terminology Translation (Priority: P2)

**Goal**: System correctly maps business terms like "USNC", "GBV", "Q4 2024" to database schema elements

**Independent Test**: Create terminology mappings, query with "USNC", verify SQL uses "region_id IN (1, 2)"

### Implementation for User Story 3

- [ ] T044 [P] [US3] Create comprehensive config/terminology.json with sample business term mappings (regions, metrics, time periods)
- [ ] T045 [US3] Implement fuzzy matching in src/services/metadata_search.py using PostgreSQL pg_trgm for similarity > 0.6
- [ ] T046 [US3] Implement exact term lookup in src/services/terminology_mapper.py using business_term_mappings table
- [ ] T047 [US3] Add value mapping logic in src/services/terminology_mapper.py to handle complex mappings (e.g., USNC → [1, 2])
- [ ] T048 [US3] Implement time period parsing in src/services/terminology_mapper.py for Q1-Q4, fiscal years, date ranges
- [ ] T049 [US3] Update metadata search in src/services/metadata_search.py to combine fuzzy matching + full-text search
- [ ] T050 [US3] Add ambiguity detection in src/agents/query_validator.py to identify terms with multiple interpretations
- [ ] T051 [US3] Implement clarification request UI in src/ui/chat_interface.py when ambiguous terms detected
- [ ] T052 [US3] Add terminology mapping validation in scripts/load_terminology.py to verify all tables/columns exist

**Checkpoint**: System now understands business terminology and maps to correct database schema

---

## Phase 6: User Story 4 - Error Recovery and Self-Correction (Priority: P2)

**Goal**: System automatically detects SQL errors and retries with corrections (up to 3 attempts)

**Independent Test**: Force SQL error (invalid column), verify system auto-corrects and succeeds on retry

### Implementation for User Story 4

- [ ] T053 [P] [US4] Create ErrorCorrector service in src/services/error_corrector.py per contracts/sql_executor.py ErrorCorrector protocol
- [ ] T054 [US4] Implement error type classification in src/services/error_corrector.py (syntax, column not found, type mismatch, etc.)
- [ ] T055 [US4] Add column similarity search in src/services/error_corrector.py for "column not found" errors using fuzzy matching
- [ ] T056 [US4] Implement SQL retry logic in src/services/sql_executor.py with progressive metadata enrichment (3 attempts max)
- [ ] T057 [US4] Update LLMAgent in src/agents/sql_writer.py to accept error context for self-correction prompting
- [ ] T058 [US4] Add error-aware prompt engineering in src/agents/sql_writer.py to include error message in LLM context
- [ ] T059 [US4] Implement user-friendly error formatting in src/services/error_corrector.py to explain issues in plain language
- [ ] T060 [US4] Update UI in src/ui/app.py to hide retry attempts from users when successful (transparent auto-correction)
- [ ] T061 [US4] Add fallback to user notification in src/ui/app.py after 3 failed retry attempts with suggested fixes

**Checkpoint**: System now handles SQL errors gracefully with automatic retry and correction

---

## Phase 7: User Story 5 - Query Verification and Audit Trail (Priority: P3)

**Goal**: Users can request verification of query results, with complete audit trail sent to analysts

**Independent Test**: Execute query, click "Request Verification", verify analyst receives complete query details

### Implementation for User Story 5

- [ ] T062 [P] [US5] Create VerificationRequest data model in src/models/verification.py with request workflow states
- [ ] T063 [P] [US5] Create PostgreSQL schema for verification_requests table in scripts/create_schema.sql
- [ ] T064 [US5] Implement verification request creation in src/services/verification_service.py to capture query details
- [ ] T065 [US5] Add "Request Verification" button UI in src/ui/result_display.py prominently displayed with results
- [ ] T066 [US5] Implement verification request handler in src/ui/app.py to create verification record with all metadata
- [ ] T067 [US5] Add email/Slack notification integration in src/services/notification_service.py to alert analyst team
- [ ] T068 [US5] Create verification review UI component in src/ui/verification_review.py for analysts (separate page)
- [ ] T069 [US5] Implement verification approval workflow in src/services/verification_service.py (pending → reviewed → approved/flagged)
- [ ] T070 [US5] Add verification status display in src/ui/chat_interface.py to show when verification complete

**Checkpoint**: Verification mechanism operational - users can request review, analysts can validate

---

## Phase 8: User Story 6 - Status Transparency During Query Execution (Priority: P3)

**Goal**: Users see real-time status updates during query processing instead of generic loading spinner

**Independent Test**: Submit query, verify status messages appear: "Analyzing...", "Looking up terms...", "Building query...", "Retrieving data..."

### Implementation for User Story 6

- [ ] T071 [P] [US6] Add status update mechanism in src/ui/app.py using Streamlit st.status() context manager
- [ ] T072 [US6] Update metadata search in src/services/metadata_search.py to emit "Looking up business terms..." status
- [ ] T073 [US6] Update SQL generation in src/agents/sql_writer.py to emit "Building your query..." status
- [ ] T074 [US6] Update SQL execution in src/services/sql_executor.py to emit "Retrieving data from [database]..." status
- [ ] T075 [US6] Add completion status in src/ui/result_display.py showing "Complete - [X] records retrieved"
- [ ] T076 [US6] Implement status UI component in src/ui/chat_interface.py to display step-by-step progress
- [ ] T077 [US6] Add execution time tracking in src/services/sql_executor.py to display performance metrics with status

**Checkpoint**: All user stories now complete - full feature functionality delivered

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories and production readiness

- [ ] T078 [P] Implement CSV export in src/utils/exporters.py using pandas to_csv for results >1000 rows
- [ ] T079 [P] Implement Excel export in src/utils/exporters.py using pandas to_excel for results >1000 rows
- [ ] T080 Add export triggers in src/ui/result_display.py to auto-generate download links when row_count > 100,000
- [ ] T081 Implement Streamlit download button in src/ui/result_display.py for CSV/Excel file downloads
- [ ] T082 [P] Add input validation in src/utils/validators.py for query length (<1000 chars), SQL safety checks
- [ ] T083 [P] Implement rate limiting in src/services/rate_limiter.py to prevent abuse (max queries per session)
- [ ] T084 Add comprehensive error handling across all services to catch and log exceptions gracefully
- [ ] T085 [P] Create unit tests in tests/unit/test_terminology_mapper.py for business term translation logic
- [ ] T086 [P] Create unit tests in tests/unit/test_sql_writer.py for SQL generation with mocked LLM responses
- [ ] T087 [P] Create unit tests in tests/unit/test_error_corrector.py for error detection and correction logic
- [ ] T088 [P] Create integration tests in tests/integration/test_end_to_end_query.py for complete query flow
- [ ] T089 [P] Create integration tests in tests/integration/test_context_flow.py for conversation context management
- [ ] T090 [P] Create golden query tests in tests/golden_queries/test_sql_accuracy.py with 10 reference queries
- [ ] T091 Setup test database with sample data in tests/fixtures/sample_data.sql for integration testing
- [ ] T092 [P] Add performance monitoring in src/utils/logger.py to track query execution times and LLM latency
- [ ] T093 [P] Create deployment documentation in docs/deployment.md for Heroku/Cloud Run/Docker
- [ ] T094 Validate quickstart.md instructions by running through setup from scratch
- [ ] T095 [P] Add SQL query visualization in src/ui/result_display.py to show generated SQL in collapsible section
- [ ] T096 [P] Implement basic data visualizations in src/ui/result_display.py using Streamlit charts for numeric results
- [ ] T097 Add configuration for Streamlit themes in .streamlit/config.toml for professional appearance
- [ ] T098 Code review and refactoring pass across all modules for consistency and best practices
- [ ] T099 Security audit of SQL execution to ensure no injection vulnerabilities
- [ ] T100 Final integration testing with production-like data volumes and concurrent users

---

## Dependencies & Execution Order

### Phase Dependencies

1. **Setup (Phase 1)**: No dependencies - can start immediately
2. **Foundational (Phase 2)**: Depends on Setup completion - **BLOCKS all user stories**
3. **User Story 1 (Phase 3)**: Depends on Foundational phase - Core MVP
4. **User Story 2 (Phase 4)**: Depends on Foundational phase + US1 completion (uses same SQL agent)
5. **User Story 3 (Phase 5)**: Depends on Foundational phase - Can start after US1 (independent)
6. **User Story 4 (Phase 6)**: Depends on Foundational phase + US1 completion (extends SQL executor)
7. **User Story 5 (Phase 7)**: Depends on US1 completion (adds verification to existing queries)
8. **User Story 6 (Phase 8)**: Depends on US1 completion (adds status to existing flow)
9. **Polish (Phase 9)**: Depends on all desired user stories being complete

### Critical Path (for MVP - P1 stories only)

```
Setup → Foundational → US1 (Simple Queries) → US2 (Context) → Polish (minimal)
```

**MVP Delivery**: Phases 1, 2, 3, 4 + T078-T084 from Phase 9 = ~4 weeks

### User Story Dependencies

- **US1 (P1)**: Foundation only - **Start here for MVP**
- **US2 (P1)**: Foundation + US1 (extends query flow) - **Required for MVP**
- **US3 (P2)**: Foundation only - Can run parallel to US2 if team capacity allows
- **US4 (P2)**: Foundation + US1 (extends SQL executor) - Can run parallel to US3
- **US5 (P3)**: Foundation + US1 (adds verification feature) - Enhancement
- **US6 (P3)**: Foundation + US1 (adds status updates) - Enhancement

### Parallel Opportunities

**Phase 1 (Setup)**: All [P] tasks (T003, T004, T005, T006) can run in parallel

**Phase 2 (Foundational)**: 
- Database schemas (T007-T009) can run together
- Config files (T011-T012, T017-T018) can run parallel
- Data models (T014-T016) can run in parallel
- Test setup (T019-T020) can run parallel

**Phase 3 (US1)**: 
- UI components (T021-T023) can run parallel
- Services (T024-T025) can run parallel
- Few-shot config (T027) independent

**Phase 4 (US2)**:
- Data model (T035) and context extraction (T037) can run parallel initially

**Phase 5 (US3)**:
- Terminology config (T044), fuzzy matching (T045), exact lookup (T046) can run parallel initially

**Phase 6 (US4)**:
- Error classification (T054) and similarity search (T055) can run parallel

**Phase 7 (US5)**:
- Data model (T062), schema (T063), service (T064) can run parallel initially

**Phase 8 (US6)**:
- All status update tasks (T071-T077) can potentially run parallel if coordinated

**Phase 9 (Polish)**:
- Export (T078-T079), validation (T082), rate limiting (T083) can run parallel
- All unit tests (T085-T090) can run in parallel
- Documentation (T093), deployment (T097) can run parallel

---

## Parallel Example: User Story 1 (Core MVP)

If working with a team of 3 developers:

**Developer 1: UI Track**
```bash
T021 → T022 → T023 → T032 → T033 → T034
(Streamlit UI components and wiring)
```

**Developer 2: Services Track**
```bash
T024 → T025 → T027 (in parallel)
(Metadata search + Terminology mapping + Examples)
```

**Developer 3: SQL Execution Track**
```bash
T026 → T028 → T029 → T030 → T031
(LLM Agent → SQL Executor → Validation → Timeout → Logging)
```

All tracks converge at T032 (UI wiring) for integration.

**Timeline**: ~1 week for US1 with 3 developers vs 2-3 weeks solo

---

## Testing Strategy

### Golden Query Tests (Critical for SQL Accuracy)

Create reference SQL queries with known correct results, then compare AI-generated SQL output:

```python
# tests/golden_queries/test_sql_accuracy.py
def test_q4_booking_total(agent, test_db):
    reference_sql = "SELECT SUM(booking_amount) FROM bookings WHERE booking_date BETWEEN '2024-10-01' AND '2024-12-31'"
    reference_result = test_db.execute(reference_sql)
    
    nl_query = "Show me total bookings for Q4 2024"
    generated_sql = agent.generate_sql(nl_query)
    generated_result = test_db.execute(generated_sql)
    
    assert results_match(reference_result, generated_result, tolerance=0.01)
```

### Integration Test Flow

1. Load sample terminology mappings
2. Index sample metadata
3. Submit NL query through Streamlit API
4. Verify SQL generated correctly
5. Verify results returned
6. Verify audit log created

### Unit Test Coverage

- Terminology mapping (exact + fuzzy matching)
- SQL validation (SELECT-only, syntax checking)
- Error classification and correction
- Context extraction and management
- Export generation (CSV/Excel)

---

## Implementation Strategy

### MVP First (Weeks 1-4)

Focus on **P1 user stories only**:
- Phase 1: Setup
- Phase 2: Foundational
- Phase 3: US1 (Simple queries)
- Phase 4: US2 (Contextual queries)
- Phase 9: Minimal polish (T078-T084)

**Deliverable**: Working text-to-SQL agent with context awareness

### Enhancement Phase (Weeks 5-6)

Add **P2 user stories**:
- Phase 5: US3 (Business terminology)
- Phase 6: US4 (Error recovery)

**Deliverable**: Production-ready with terminology support and error handling

### Polish Phase (Weeks 7-8)

Add **P3 user stories** and finalize:
- Phase 7: US5 (Verification)
- Phase 8: US6 (Status updates)
- Phase 9: Complete polish tasks

**Deliverable**: Full-featured system with verification and transparency

---

## Success Metrics

Track these metrics during implementation to validate progress:

- **SQL Accuracy**: >90% of queries generate correct SQL on first attempt (golden query tests)
- **Response Time**: <10 seconds from query to results (95th percentile)
- **Context Retention**: >85% of follow-up queries correctly use previous context
- **Terminology Mapping**: >95% of business terms correctly translated
- **Error Recovery**: >75% of SQL errors auto-corrected without user awareness
- **User Experience**: 95% of users successfully complete first query without training

---

## Task Summary

- **Total Tasks**: 100
- **Setup**: 6 tasks
- **Foundational**: 14 tasks (blocks all stories)
- **US1 (P1)**: 14 tasks (MVP core)
- **US2 (P1)**: 9 tasks (MVP context)
- **US3 (P2)**: 9 tasks (Enhancement)
- **US4 (P2)**: 9 tasks (Enhancement)
- **US5 (P3)**: 9 tasks (Polish)
- **US6 (P3)**: 7 tasks (Polish)
- **Polish**: 23 tasks (Cross-cutting)

**MVP Tasks**: 43 (Setup + Foundational + US1 + US2 + minimal polish)
**Full Feature**: 100 tasks

**Estimated Effort**: 
- MVP (P1 only): 3-4 weeks
- With P2 stories: 5-6 weeks
- Full feature: 7-8 weeks
