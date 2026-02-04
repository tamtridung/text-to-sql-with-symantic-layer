# Implementation Plan: Sample Data Generation and Streamlit UI Redesign

**Branch**: `001-sample-data-streamlit-ui` | **Date**: 2026-02-03 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-sample-data-streamlit-ui/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Replace PostgreSQL database connections with file-based sample data generation modules and implement a modern Streamlit UI. The feature enables users to explore the Text-to-SQL application immediately without database setup by providing pre-generated Parquet-based sample datasets (customers, orders, products, regions, transactions) queryable via DuckDB. The redesigned UI uses a sidebar layout with expandable SQL display, inline follow-up suggestions, and comprehensive result visualization capabilities.

## Technical Context

**Language/Version**: Python 3.11+  
**Primary Dependencies**: Streamlit 1.30+, DuckDB 0.9+, PyArrow/Fastparquet, LangChain, pandas, numpy  
**Storage**: Parquet files for sample data (customers, orders, products, regions, transactions tables), queried via DuckDB embedded engine  
**Testing**: pytest, pytest-cov, pytest-asyncio  
**Target Platform**: Desktop (macOS, Linux, Windows) - Streamlit web UI running locally  
**Project Type**: Single project with web UI component  
**Performance Goals**: 
- Sample data load in <5 seconds
- UI query rendering in <2 seconds for 1,000 row results
- Sample data generation of 10,000 records in <30 seconds
**Constraints**: 
- Sample data max 500MB total
- UI built with Streamlit components only (no custom React/Vue)
- Deterministic sample data generation (same seed = same data)
- All existing SQL generation/terminology/metadata features must work with sample data
**Scale/Scope**: 
- Default dataset: ~1,000 records across 5 tables
- Support up to 100,000 records for performance testing
- UI maintains 20+ queries in conversation history
- Result tables handle up to 10,000 rows with pagination

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Constitution Status**: Template constitution not yet customized for this project. Applying standard Python project best practices:

✅ **Modularity**: Sample data generation will be modular (separate from UI, from query engine)
✅ **Testability**: All components independently testable (data generator, DuckDB adapter, UI components)
✅ **Backward Compatibility**: Existing SQL generation, terminology mapping, and metadata features preserved
✅ **No Breaking Changes**: Optional database connection mode maintained for production users
✅ **Documentation**: README, quickstart guide, API contracts for each module
✅ **Performance Standards**: All success criteria from spec met (<5s load, <2s render, <30s generation)

**No violations detected**. Design follows single-project Python structure with clear separation of concerns.

### Post-Phase 1 Re-evaluation (2026-02-03)

**Reviewed**: Data model, contracts, and quickstart guide completed

✅ **Modularity Confirmed**: 
- 3 distinct modules: generator, duckdb_adapter, ui/components
- Clean separation: data layer → query engine → presentation layer
- Each module has well-defined public API

✅ **Testability Confirmed**:
- Unit test requirements defined in each contract
- Integration test scenarios documented
- Performance benchmarks specified

✅ **Backward Compatibility Confirmed**:
- DuckDB adapter provides same interface as PostgreSQL executor
- information_schema queries work identically
- Existing services (terminology, context, metadata) unchanged

✅ **Documentation Confirmed**:
- 3 API contracts created (generator, adapter, UI components)
- Detailed data model with ERD and validation rules
- Comprehensive quickstart guide for users and developers

**Final Gate Status**: ✅ PASSED - Ready to proceed to Phase 2 (task breakdown)

## Project Structure

### Documentation (this feature)

```text
specs/001-sample-data-streamlit-ui/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
│   ├── sample-data-generator.md
│   ├── duckdb-adapter.md
│   └── streamlit-ui-components.md
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
# Single project structure (existing + new additions)

data/                           # NEW: Sample data storage
├── default/                    # Default ~1,000 record dataset
│   ├── customers.parquet
│   ├── orders.parquet
│   ├── products.parquet
│   ├── regions.parquet
│   └── transactions.parquet
└── schemas/                    # Dataset metadata
    └── default-schema.json

src/
├── models/                     # EXISTING: Data models
│   ├── __init__.py
│   ├── context.py
│   ├── metadata.py
│   ├── query.py
│   └── result.py
├── services/                   # EXISTING + MODIFIED
│   ├── __init__.py
│   ├── context_manager.py      # EXISTING
│   ├── metadata_search.py      # EXISTING
│   ├── sql_executor.py         # MODIFIED: Add DuckDB support
│   ├── terminology_mapper.py   # EXISTING
│   └── sample_data/            # NEW: Sample data services
│       ├── __init__.py
│       ├── generator.py        # Core sample data generation
│       ├── loader.py           # Parquet data loading
│       └── duckdb_adapter.py   # DuckDB query execution
├── agents/                     # EXISTING: LLM agents
│   └── __init__.py
├── ui/                         # REDESIGNED: Streamlit UI
│   ├── __init__.py
│   ├── app.py                  # REDESIGNED: Main Streamlit app
│   ├── components/             # NEW: UI components
│   │   ├── __init__.py
│   │   ├── sidebar.py          # Dataset selector, schema browser, settings
│   │   ├── query_input.py      # Query input with examples
│   │   ├── sql_display.py      # Expandable SQL accordion
│   │   ├── results_table.py    # Paginated results with export
│   │   ├── suggestions.py      # Follow-up question suggestions
│   │   └── history.py          # Conversation history
│   └── utils/                  # NEW: UI utilities
│       ├── __init__.py
│       ├── session_state.py    # Session management
│       └── formatters.py       # Data formatting helpers
└── utils/                      # EXISTING: Utilities
    ├── __init__.py
    ├── config_loader.py        # MODIFIED: Add sample data config
    ├── db_connection.py        # MODIFIED: Optional connection
    ├── exporters.py            # EXISTING
    ├── logger.py               # EXISTING
    └── validators.py           # EXISTING

scripts/                        # NEW: Sample data scripts
├── generate_sample_data.py     # CLI for data generation
└── validate_sample_data.py     # Data integrity validation

tests/
├── fixtures/                   # EXISTING + NEW fixtures
│   └── sample_data/            # NEW: Test sample datasets
├── unit/                       # EXISTING + NEW unit tests
│   ├── test_sample_generator.py
│   ├── test_duckdb_adapter.py
│   └── test_ui_components.py
├── integration/                # EXISTING + NEW integration tests
│   ├── test_sample_data_workflow.py
│   └── test_ui_query_workflow.py
└── golden_queries/             # EXISTING

config/                         # EXISTING + MODIFIED
├── database.yaml               # MODIFIED: Make optional
├── sample_data.yaml            # NEW: Sample data configuration
├── few_shot_examples.json      # EXISTING
├── llm.yaml                    # EXISTING
└── terminology.json            # EXISTING
```

**Structure Decision**: Single project structure maintained. New additions focus on:
1. `data/` directory for Parquet sample datasets
2. `src/services/sample_data/` module for generation/loading/querying
3. `src/ui/` complete redesign with component-based architecture
4. `scripts/` for CLI tools
5. Modified existing services for dual-mode support (sample vs. database)

## Complexity Tracking

No constitution violations detected. No complexity justification required.

---

## Phase Completion Summary

### ✅ Phase 0: Research (Complete)

**Output**: [research.md](research.md)

**Key Decisions**:
- Storage format: Parquet files + DuckDB query engine
- Default dataset: 5-table e-commerce schema (~1,000 records)
- UI layout: Sidebar navigation with main query/results area
- SQL display: Expandable accordion with auto-scroll
- Follow-up suggestions: Inline buttons below results

**Technologies Validated**:
- DuckDB 0.9+ for PostgreSQL-compatible querying
- PyArrow/Fastparquet for Parquet generation
- Streamlit 1.30+ for UI framework
- Faker for realistic data generation

### ✅ Phase 1: Design (Complete)

**Outputs**:
- [data-model.md](data-model.md) - Complete schema with ERD and validation rules
- [contracts/sample-data-generator.md](contracts/sample-data-generator.md) - Generator API contract
- [contracts/duckdb-adapter.md](contracts/duckdb-adapter.md) - Query engine contract
- [contracts/streamlit-ui-components.md](contracts/streamlit-ui-components.md) - UI component APIs
- [quickstart.md](quickstart.md) - User and developer guide
- [.github/agents/copilot-instructions.md](../../.github/agents/copilot-instructions.md) - Updated agent context

**Data Model**:
- 5 tables with referential integrity
- E-commerce domain (regions, customers, products, orders, transactions)
- Realistic distributions (power law, seasonal patterns)
- Comprehensive validation rules

**Contracts**:
- 3 major modules with defined APIs
- Input/output contracts for each function
- Error handling specifications
- Performance benchmarks
- Testing requirements

### 📋 Next Phase: Task Breakdown

**Command**: `/speckit.tasks` (NOT executed by /speckit.plan)

**Expected Output**: `tasks.md` with:
- Granular implementation tasks
- Task dependencies and sequencing
- Effort estimates
- Acceptance criteria per task

---

## Implementation Readiness Checklist

- ✅ Technical context documented
- ✅ Constitution gates passed
- ✅ Research completed (no unknowns)
- ✅ Data model designed and validated
- ✅ API contracts defined
- ✅ User documentation prepared
- ✅ Agent context updated
- ✅ Project structure planned
- ⏳ Task breakdown (Phase 2 - use /speckit.tasks)
- ⏳ Implementation (Phase 3 - execute tasks)
- ⏳ Testing and validation (Phase 4)

**Status**: Ready for Phase 2 (Task Breakdown)
