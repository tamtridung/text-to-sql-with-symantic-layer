# Tasks: Sample Data Generation and Streamlit UI Redesign

**Input**: Design documents from `/specs/001-sample-data-streamlit-ui/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Feature**: Replace PostgreSQL database connections with Parquet-based sample data and implement modern Streamlit UI

**Tests**: Not explicitly requested in specification - focusing on implementation tasks

**Organization**: Tasks grouped by user story to enable independent implementation and testing

## Format: `- [ ] [ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3, US4)
- All tasks include exact file paths

---

## Phase 1: Setup (Project Initialization)

**Purpose**: Initialize project structure and install dependencies for sample data + UI redesign

- [X] T001 Create data storage directory structure: `data/default/`, `data/schemas/`
- [X] T002 [P] Update requirements.txt with new dependencies: duckdb>=0.9.0, pyarrow>=14.0.0, streamlit>=1.30.0
- [X] T003 [P] Create sample data module structure: `src/services/sample_data/` with `__init__.py`
- [X] T004 [P] Create UI components directory structure: `src/ui/components/`, `src/ui/utils/` with `__init__.py` files
- [X] T005 [P] Create scripts directory if not exists and add `scripts/generate_sample_data.py`, `scripts/validate_sample_data.py` placeholders
- [X] T006 Install and verify new dependencies: `pip install duckdb pyarrow streamlit && python -c "import duckdb, pyarrow, streamlit"`

**Checkpoint**: Project structure and dependencies ready ✅

---

## Phase 2: Foundational (Core Infrastructure - BLOCKS All User Stories)

**Purpose**: Build core infrastructure that ALL user stories depend on

**⚠️ CRITICAL**: No user story implementation can begin until this phase is complete

- [X] T007 [P] Create schema definition file `data/schemas/v1.0.0.json` with complete table schemas (regions, customers, products, orders, transactions)
- [X] T008 [P] Update `src/utils/config_loader.py` to support sample data configuration including dataset paths and DuckDB settings
- [X] T009 Create configuration file `config/sample_data.yaml` with default dataset path and settings
- [X] T010 Update `config/database.yaml` to make database connection optional (add enabled: true/false flag)
- [X] T011 Create base data models in `src/models/sample_data.py`: SampleDatasetConfig, GeneratorConfig, GenerationResult dataclasses
- [X] T012 Modify `src/utils/db_connection.py` to support connection mode detection (sample vs database) and graceful fallback

**Checkpoint**: Foundation ready - sample data infrastructure can be built, UI redesign can begin ✅

---

## Phase 3: User Story 1 - Explore Application Without Database Setup (Priority: P1) 🎯 MVP

**Goal**: Users can launch app and query pre-generated sample data without any database configuration

**Independent Test**: Launch `streamlit run src/ui/app.py`, verify sample data loads, submit query "Show me total revenue by region", see SQL + results

### Implementation for User Story 1

#### Sample Data Generation Module

- [X] T013 [P] [US1] Implement sample data generator core in `src/services/sample_data/generator.py`:
  - SampleDataGenerator class
  - generate_regions() method (10 records)
  - Faker integration with fixed seed support
- [X] T014 [P] [US1] Implement customer generation in `src/services/sample_data/generator.py`:
  - generate_customers() method (200 records with region_id FK)
  - Realistic name/email generation
- [X] T015 [P] [US1] Implement product generation in `src/services/sample_data/generator.py`:
  - generate_products() method (100 records)
  - Product categories: Electronics, Clothing, Home & Garden, Sports, Books
- [X] T016 [US1] Implement order generation in `src/services/sample_data/generator.py`:
  - generate_orders() method (400 records with customer_id FK)
  - Realistic date distribution with seasonal patterns (Q4 boost)
  - Order status distribution: 65% delivered, 15% shipped, 10% confirmed, 5% pending, 5% cancelled
- [X] T017 [US1] Implement transaction generation in `src/services/sample_data/generator.py`:
  - generate_transactions() method (290 records with order_id and product_id FKs)
  - Power law distribution for order sizes
  - Calculate subtotals and update order totals
- [X] T018 [US1] Implement Parquet file writing in `src/services/sample_data/generator.py`:
  - write_to_parquet() method using PyArrow
  - Schema validation before writing
  - Return GenerationResult with file sizes and timing
- [X] T019 [US1] Implement post-generation validation in `src/services/sample_data/generator.py`:
  - validate_referential_integrity() method
  - validate_business_rules() method (totals, subtotals, date consistency)
  - Collect and return validation errors

#### DuckDB Query Engine

- [X] T020 [P] [US1] Implement DuckDB adapter in `src/services/sample_data/duckdb_adapter.py`:
  - DuckDBAdapter class with __init__(dataset_path)
  - load_parquet_tables() method to CREATE TABLE from Parquet files
  - Connection lifecycle management (open, close, context manager)
- [X] T021 [P] [US1] Implement query execution in `src/services/sample_data/duckdb_adapter.py`:
  - execute_query(sql, timeout=30) method returning pandas DataFrame
  - Query timeout enforcement
  - Error handling for invalid SQL, missing tables, etc.
- [X] T022 [P] [US1] Implement schema introspection in `src/services/sample_data/duckdb_adapter.py`:
  - get_table_schema(table_name) method
  - list_tables() method
  - validate_schema() method against expected schema

#### Sample Data Loader

- [X] T023 [US1] Implement sample data loader in `src/services/sample_data/loader.py`:
  - load_dataset_config(dataset_path) method to read schema.json and metadata
  - detect_available_datasets(data_dir) method to list all datasets in data/ directory
  - get_dataset_info(dataset_name) method for dataset metadata

#### SQL Executor Integration

- [ ] T024 [US1] Modify `src/services/sql_executor.py` to support dual-mode operation:
  - Add connection_type parameter ("sample" or "database")
  - Integrate DuckDBAdapter for sample mode
  - Keep psycopg2 connection for database mode
  - Unified execute_query() interface that delegates to appropriate engine

#### Generate Default Sample Dataset

- [X] T025 [US1] Create CLI script `scripts/generate_sample_data.py`:
  - Argument parsing for all GeneratorConfig parameters
  - Progress indicators during generation
  - Success/failure reporting with validation errors
- [X] T026 [US1] Run sample data generation to create default dataset:
  - Execute: `python scripts/generate_sample_data.py --output-dir data/default --seed 42`
  - Verify all 5 Parquet files created
  - Commit generated data to repository

#### Basic Streamlit UI (Minimal for MVP)

- [X] T027 [US1] Create main Streamlit app entry point `src/ui/app.py`:
  - Initialize session state
  - Detect and load default sample dataset
  - Display welcome message indicating sample mode
  - Basic page layout structure
- [X] T028 [P] [US1] Create session state manager `src/ui/utils/session_state.py`:
  - init_session_state() function
  - Default values for all session state keys
- [X] T029 [P] [US1] Implement query input component `src/ui/components/query_input.py`:
  - render_query_input(placeholder, examples) function
  - Text area for natural language input
  - Example query buttons (3-5 examples)
  - Submit button
- [X] T030 [US1] Implement SQL display component `src/ui/components/sql_display.py`:
  - render_sql_display(sql, execution_time_ms, show_by_default=True) function
  - Expandable st.expander with SQL code
  - Syntax highlighting with st.code(language="sql")
  - Execution time display
- [X] T031 [US1] Implement results table component `src/ui/components/results_table.py`:
  - render_results_table(data, query_id, rows_per_page=50) function
  - Paginated st.dataframe display
  - Pagination controls (Previous/Next buttons, page counter)
  - Row/column count summary
- [X] T032 [US1] Integrate components in `src/ui/app.py`:
  - Connect DuckDBAdapter with sample dataset
  - Wire up query input → SQL generation → DuckDB execution → results display
  - Add basic error handling with st.error()
  - Auto-scroll to results after query execution

#### Export Functionality

- [X] T033 [P] [US1] Add CSV export to results table component `src/ui/components/results_table.py`:
  - st.download_button for CSV export
  - Use pandas to_csv() for formatting
- [X] T034 [P] [US1] Add Excel export to results table component `src/ui/components/results_table.py`:
  - st.download_button for Excel export
  - Use pandas to_excel() with openpyxl

**Checkpoint**: MVP complete - users can launch app, submit SQL queries against sample data, view results, export data (US1 functional for direct SQL queries) ✅

---

## Phase 4: User Story 2 - Generate Custom Sample Datasets (Priority: P2)

**Goal**: Developers can generate custom sample datasets with configurable parameters

**Independent Test**: Run `python scripts/generate_sample_data.py --customers 500 --orders 1000 --output-dir data/custom`, verify dataset created, switch to it in UI

### Implementation for User Story 2

- [ ] T035 [P] [US2] Enhance CLI script `scripts/generate_sample_data.py`:
  - Add comprehensive argument parsing (all GeneratorConfig fields)
  - Add --help documentation for all parameters
  - Validate argument combinations (e.g., num_orders >= num_customers)
- [ ] T036 [P] [US2] Add date range parameterization in `scripts/generate_sample_data.py`:
  - --date-start and --date-end arguments
  - Date validation (end > start, end <= today)
- [ ] T037 [P] [US2] Add data pattern configuration in `src/services/sample_data/generator.py`:
  - Configurable seasonal pattern weights (default Q4 boost, make configurable)
  - Configurable customer distribution (power law exponent parameter)
  - Regional distribution weights
- [ ] T038 [US2] Create dataset metadata file generator in `src/services/sample_data/generator.py`:
  - generate_metadata() method to create schema.json
  - Include generation timestamp, seed, record counts, schema version
  - Write metadata alongside Parquet files
- [ ] T039 [US2] Create validation script `scripts/validate_sample_data.py`:
  - Load dataset and verify referential integrity
  - Check business rules (order totals, transaction subtotals)
  - Validate schema compliance
  - Report validation results with pass/fail status
- [ ] T040 [US2] Implement automatic dataset detection in `src/services/sample_data/loader.py`:
  - Scan data/ directory for subdirectories containing .parquet files
  - Load metadata from each dataset
  - Return list of available datasets with info
- [ ] T041 [US2] Add dataset selector to UI sidebar `src/ui/components/sidebar.py`:
  - render_sidebar() function (new component)
  - st.sidebar.selectbox for dataset selection
  - Display current dataset info (record counts)
  - Reload DuckDB connection when dataset changes
- [ ] T042 [US2] Integrate sidebar into `src/ui/app.py`:
  - Render sidebar with dataset selector
  - Update session state when dataset changes
  - Reinitialize DuckDB adapter with new dataset
  - Display notification when dataset switches

**Checkpoint**: Custom dataset generation works, UI can switch between datasets (US2 fully functional)

---

## Phase 5: User Story 3 - Interactive Data Exploration Through Modern UI (Priority: P1) 🎯 MVP-Critical

**Goal**: Business users enjoy intuitive UI with schema browser, suggestions, history, and rich interactions

**Independent Test**: Navigate UI without documentation - browse schema, run queries, use suggestions, review history, export results

### Implementation for User Story 3

#### Schema Browser

- [ ] T043 [P] [US3] Implement schema browser component `src/ui/components/sidebar.py`:
  - Add schema browser section to render_sidebar()
  - st.expander("Schema Browser") with table/column tree view
  - Display column names and data types from DuckDB information_schema
  - Show row counts per table

#### Follow-up Suggestions

- [ ] T044 [P] [US3] Implement suggestions component `src/ui/components/suggestions.py`:
  - render_suggestions(query, results, suggestions) function
  - Display 3-5 suggestion buttons inline below results
  - Template-based suggestion generation (initial implementation)
- [ ] T045 [US3] Create suggestion generator utility `src/ui/utils/suggestion_generator.py`:
  - generate_suggestions(query, results_df) function
  - Template patterns: "Break down by [column]", "Compare to [timeframe]", "Show top N"
  - Analyze query type (aggregation, comparison, etc.) and suggest relevant follow-ups
- [ ] T046 [US3] Integrate suggestions into `src/ui/app.py`:
  - Generate suggestions after query execution
  - Render suggestions below results table
  - Clicking suggestion populates query input and reruns

#### Conversation History

- [ ] T047 [P] [US3] Create ConversationEntry dataclass in `src/models/sample_data.py`:
  - Fields: query_id, user_input, generated_sql, results (DataFrame), timestamp, error, execution_time_ms
- [ ] T048 [P] [US3] Implement history component `src/ui/components/history.py`:
  - render_history(conversation_history, max_display=20) function
  - Collapsible st.expander("Conversation History")
  - Display last 20 queries in reverse chronological order
  - Each entry shows: query text, timestamp, rerun button
  - Clear history button
- [ ] T049 [US3] Integrate conversation history into `src/ui/app.py`:
  - Append ConversationEntry to session_state.conversation_history after each query
  - Render history component in main area (below suggestions)
  - Clicking "Rerun" loads that query into input and executes

#### Display Settings

- [ ] T050 [P] [US3] Create DisplayPreferences dataclass in `src/models/sample_data.py`:
  - Fields: rows_per_page, show_sql_by_default, theme, export_format
- [ ] T051 [P] [US3] Add settings section to sidebar `src/ui/components/sidebar.py`:
  - st.expander("Settings") in sidebar
  - st.slider for rows_per_page (10-100, default 50)
  - st.checkbox for show_sql_by_default
  - st.selectbox for export_format (CSV, Excel)
- [ ] T052 [US3] Apply display preferences throughout UI in `src/ui/app.py`:
  - Pass rows_per_page to results table component
  - Pass show_sql_by_default to SQL display component
  - Persist preferences in session state

#### Enhanced Results Display

- [ ] T053 [P] [US3] Add sorting and filtering to results table `src/ui/components/results_table.py`:
  - Note: Streamlit st.dataframe has built-in sorting (no code needed, just document)
  - Add search/filter input box above table (optional, simple text filter)
- [ ] T054 [P] [US3] Implement data formatting helpers `src/ui/utils/formatters.py`:
  - format_number(value) - add thousand separators
  - format_currency(value) - format as currency
  - format_datetime(value) - human-readable dates
- [ ] T055 [US3] Apply formatters to results display in `src/ui/components/results_table.py`:
  - Detect numeric columns and apply formatting
  - Detect date/timestamp columns and format
  - Detect currency columns (amount, price, etc.) and format

#### Loading Indicators

- [ ] T056 [US3] Add loading indicators to `src/ui/app.py`:
  - st.spinner("Generating SQL...") during SQL generation
  - st.spinner("Executing query...") during DuckDB execution
  - Display execution time after completion

**Checkpoint**: Full UI experience complete - schema browsing, suggestions, history, settings, rich formatting (US3 fully functional)

---

## Phase 6: User Story 4 - Seamless Database Connection Option (Priority: P3)

**Goal**: Advanced users can optionally connect to real PostgreSQL database with graceful fallback to sample data

**Independent Test**: Add database credentials to config, verify app switches to database mode, remove credentials, verify fallback to sample data

### Implementation for User Story 4

- [ ] T057 [US4] Implement connection mode selector in sidebar `src/ui/components/sidebar.py`:
  - st.radio("Data Source", ["Sample Data", "Database Connection"])
  - Show selected mode prominently
- [ ] T058 [US4] Implement database connection validation in `src/utils/db_connection.py`:
  - test_connection() method to validate PostgreSQL credentials
  - Return success/failure with error details
- [ ] T059 [US4] Add mode switching logic to `src/ui/app.py`:
  - When "Database Connection" selected, attempt to connect using config/database.yaml
  - On success: reinitialize SQLExecutor with database mode
  - On failure: show error notification, fall back to sample mode, keep running
  - When "Sample Data" selected: reinitialize SQLExecutor with sample mode
- [ ] T060 [US4] Add mode indicator to UI in `src/ui/app.py`:
  - Display badge/banner showing current mode (sample vs database)
  - Show dataset name if sample mode
  - Show database name if database mode
- [ ] T061 [US4] Implement graceful degradation in `src/services/sql_executor.py`:
  - Wrap database connection attempts in try/except
  - On connection failure during query: attempt fallback to sample mode
  - Log mode switches for debugging
- [ ] T062 [US4] Update existing services to work with both modes `src/services/metadata_search.py`:
  - Verify metadata search works identically with DuckDB information_schema
  - Test terminology mapper works with both connection types
  - Ensure context manager is connection-agnostic

**Checkpoint**: Database connection mode works, graceful fallback implemented (US4 fully functional)

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, optimization, and final touches across all user stories

- [ ] T063 [P] Update main README.md with quickstart instructions using sample data
- [ ] T064 [P] Create DATA_DICTIONARY.md in data/default/ documenting sample schema
- [ ] T065 [P] Add error handling improvements across all UI components:
  - Corrupted Parquet file detection with recovery instructions
  - Missing table/column suggestions from schema browser
  - Zero records validation in data generator
  - Large result set warnings (>1000 rows)
- [ ] T066 [P] Performance optimization:
  - Add @st.cache_resource decorator to DuckDB connection initialization
  - Add @st.cache_data decorator to dataset loading
  - Implement lazy loading for conversation history (only render when expanded)
- [ ] T067 [P] Add data quality checks to sample data generator `src/services/sample_data/generator.py`:
  - Verify realistic distributions (power law, seasonal patterns)
  - Ensure referential integrity is 100%
  - Validate no NULL values in NOT NULL columns
- [ ] T068 [P] Create comprehensive example queries list in `src/ui/components/query_input.py`:
  - Update example queries to cover: basic SELECT, aggregations, JOINs, time-based, complex analytics
  - Categorize examples by difficulty/complexity
- [ ] T069 Add reconnection logic for Streamlit UI in `src/ui/app.py`:
  - Detect connection loss (Streamlit built-in)
  - Preserve session state during reconnection
  - Display reconnection status to user
- [ ] T070 [P] Update config/sample_data.yaml with production-ready defaults:
  - Default dataset path
  - Memory limits for DuckDB
  - Query timeout settings
- [ ] T071 Validate quickstart.md instructions end-to-end:
  - Fresh Python environment
  - Follow all steps in quickstart.md
  - Verify 3-minute getting started works
  - Update any outdated instructions
- [ ] T072 [P] Add inline help text throughout UI:
  - Tooltips for settings
  - Help icons with explanations
  - Links to documentation from UI

**Checkpoint**: Production-ready polish complete, documentation accurate, optimizations applied

---

## Dependencies & Execution Order

### Phase Dependencies

1. **Setup (Phase 1)**: No dependencies - start immediately
2. **Foundational (Phase 2)**: Depends on Setup - **BLOCKS all user stories**
3. **User Story 1 (Phase 3 - P1)**: Depends on Foundational - Independent MVP
4. **User Story 2 (Phase 4 - P2)**: Depends on Foundational - Can run parallel with US1/US3
5. **User Story 3 (Phase 5 - P1)**: Depends on Foundational + US1 basic UI - Enhances US1
6. **User Story 4 (Phase 6 - P3)**: Depends on Foundational + US1 - Can run after US1
7. **Polish (Phase 7)**: Depends on all desired user stories

### Critical Path (MVP)

**Minimum viable product requires only:**
1. Phase 1: Setup (T001-T006)
2. Phase 2: Foundational (T007-T012)
3. Phase 3: User Story 1 (T013-T034)

**This delivers**: Queryable sample data with basic Streamlit UI

### Recommended Implementation Order

**Sprint 1 (Week 1)**: MVP
- Complete Phases 1, 2, 3 (Setup + Foundational + US1)
- Result: Working app with sample data and basic UI

**Sprint 2 (Week 2)**: Enhanced UX
- Complete Phase 5 (US3 - Interactive UI features)
- Result: Production-quality UI with suggestions, history, schema browser

**Sprint 3 (Week 3)**: Customization
- Complete Phase 4 (US2 - Custom dataset generation)
- Complete Phase 6 (US4 - Database connection option)
- Result: Full flexibility for users

**Sprint 4 (Week 4)**: Production Ready
- Complete Phase 7 (Polish)
- Result: Documented, optimized, production-ready feature

### Within Each User Story

**General pattern:**
1. Data models/entities first
2. Core logic/services next
3. Integration/wiring last
4. UI components can often run in parallel with backend

**Example for US1:**
1. Generator + DuckDB adapter can run in parallel (T013-T022)
2. Then integration (T023-T024)
3. Then UI components in parallel (T027-T031)
4. Finally wire together (T032)

### Parallel Opportunities

**Foundational Phase (Phase 2):**
- T007 (schema), T008 (config), T009 (config file) can run in parallel
- T011 (models) can run in parallel with config tasks

**User Story 1 (Phase 3):**
- Generator methods (T013-T017) can run in parallel with different developers
- DuckDB methods (T020-T022) can run in parallel
- UI components (T027-T031, T033-T034) can run in parallel once app.py exists
- CLI script (T025) independent of UI work

**User Story 2 (Phase 4):**
- CLI enhancements (T035-T037), validation script (T039), loader (T040) can run in parallel

**User Story 3 (Phase 5):**
- Schema browser (T043), suggestions (T044-T045), history (T047-T048), settings (T050-T051) can all run in parallel
- Formatters (T054), sorting (T053) can run in parallel

**User Story 4 (Phase 6):**
- Mode selector (T057), validation (T058), indicator (T060) can run in parallel

**Polish (Phase 7):**
- Documentation tasks (T063-T064), error handling (T065), optimization (T066), examples (T068) can all run in parallel

---

## Parallel Execution Example: User Story 1

```bash
# Backend team (sample data infrastructure)
Developer A: T013-T017 (Sample data generator methods)
Developer B: T020-T022 (DuckDB adapter methods)  
Developer C: T023-T024 (Loader + SQL executor integration)

# Frontend team (UI components)
Developer D: T027-T028 (App structure + session state)
Developer E: T029-T030 (Query input + SQL display components)
Developer F: T031, T033-T034 (Results table + export)

# All converge at T032 (integration in app.py)
```

---

## Implementation Strategy

### Approach 1: MVP First (Recommended for Solo Developer)

**Goal**: Working demo ASAP

1. ✅ Phase 1: Setup (1 day)
2. ✅ Phase 2: Foundational (2 days)  
3. ✅ Phase 3: User Story 1 (5 days) - **STOP HERE FOR MVP DEMO**
4. ➡️ Phase 5: User Story 3 (4 days) - Polish UI
5. ➡️ Phase 4: User Story 2 (2 days) - Custom datasets
6. ➡️ Phase 6: User Story 4 (1 day) - Database option
7. ➡️ Phase 7: Polish (2 days)

**Total MVP**: ~8 days  
**Full feature**: ~17 days

### Approach 2: Incremental Delivery (Recommended for Teams)

**Goal**: Continuous user value

1. ✅ Phases 1+2 (Foundation) - Deploy base infrastructure
2. ✅ Phase 3 (US1 - P1) - **Deploy MVP**: Sample data queries work
3. ✅ Phase 5 (US3 - P1) - **Deploy v2**: Enhanced UX
4. ✅ Phase 4 (US2 - P2) - **Deploy v3**: Custom datasets
5. ✅ Phase 6 (US4 - P3) - **Deploy v4**: Database option
6. ✅ Phase 7 (Polish) - **Deploy v5**: Production-ready

Each deployment adds value without breaking previous functionality.

### Approach 3: Parallel Team (3+ Developers)

**Goal**: Fast completion with parallel work

**Week 1:**
- All: Phases 1+2 together (Foundation)
- Then split:
  - Dev A: Phase 3 (US1 backend - generator + DuckDB)
  - Dev B: Phase 3 (US1 frontend - UI components)
  - Dev C: Phase 4 (US2 - dataset generation enhancements)

**Week 2:**
- Dev A: Phase 5 (US3 - suggestions + history)
- Dev B: Phase 5 (US3 - schema browser + settings)
- Dev C: Phase 6 (US4 - database connection)

**Week 3:**
- All: Phase 7 (Polish) + integration testing

---

## Task Summary

**Total Tasks**: 72
- **Setup**: 6 tasks
- **Foundational**: 6 tasks (CRITICAL - blocks all stories)
- **User Story 1 (P1)**: 22 tasks - MVP core
- **User Story 2 (P2)**: 8 tasks - Customization
- **User Story 3 (P1)**: 14 tasks - UX enhancement  
- **User Story 4 (P3)**: 6 tasks - Database option
- **Polish**: 10 tasks - Production readiness

**Parallel Tasks**: 38 tasks marked [P] (53% can run in parallel)

**Independent Stories**:
- ✅ User Story 1: Fully independent (requires only Foundational)
- ✅ User Story 2: Fully independent (requires only Foundational)
- ⚠️ User Story 3: Depends on US1 basic UI (T027-T032) but otherwise independent
- ✅ User Story 4: Fully independent (requires only Foundational + US1)

**MVP Scope**: 34 tasks (Phases 1, 2, 3)
**Suggested MVP v2**: +14 tasks (add Phase 5 for better UX)

---

## Notes

- All tasks include specific file paths for clarity
- [P] indicates tasks that can run in parallel (different files, no conflicts)
- [Story] labels (US1, US2, US3, US4) map tasks to user stories for traceability
- Each user story phase is independently testable and valuable
- Tests not included per specification (not explicitly requested)
- Foundational phase is critical path - nothing else can start until complete
- US1 + US3 together form the recommended MVP (queryable sample data + good UX)
- US2 and US4 are enhancements that can be added incrementally
