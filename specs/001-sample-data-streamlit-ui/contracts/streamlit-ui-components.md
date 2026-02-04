# Contract: Streamlit UI Components

**Module**: `src/ui/components/`  
**Purpose**: Reusable Streamlit components for the Text-to-SQL application  
**Version**: 1.0.0

## Component Architecture

```
src/ui/
├── app.py                    # Main application entry point
├── components/
│   ├── sidebar.py           # Dataset selector, schema browser, settings
│   ├── query_input.py       # Query input with examples
│   ├── sql_display.py       # Expandable SQL accordion
│   ├── results_table.py     # Paginated results with export
│   ├── suggestions.py       # Follow-up question suggestions
│   └── history.py           # Conversation history
└── utils/
    ├── session_state.py     # Session management
    └── formatters.py        # Data formatting helpers
```

## 1. Sidebar Component

**Module**: `src/ui/components/sidebar.py`

### API

```python
from src.ui.components.sidebar import render_sidebar

# Render sidebar (returns user selections)
config = render_sidebar(
    available_datasets=["default", "large", "demo"],
    current_dataset="default",
    connection_mode="sample"  # "sample" or "database"
)

# Returns SidebarConfig
# config.selected_dataset: str
# config.connection_mode: str
# config.show_schema: bool
# config.display_preferences: DisplayPreferences
```

### UI Elements

1. **Dataset Selector**
   ```python
   st.sidebar.selectbox(
       "Sample Dataset",
       options=available_datasets,
       index=current_index
   )
   ```

2. **Connection Mode Toggle**
   ```python
   st.sidebar.radio(
       "Data Source",
       options=["Sample Data", "Database Connection"],
       index=0 if mode == "sample" else 1
   )
   ```

3. **Schema Browser** (Expandable)
   ```python
   with st.sidebar.expander("Schema Browser"):
       for table in tables:
           st.markdown(f"**{table.name}** ({table.row_count} rows)")
           for column in table.columns:
               st.text(f"  • {column.name}: {column.type}")
   ```

4. **Display Settings**
   ```python
   with st.sidebar.expander("Settings"):
       rows_per_page = st.slider("Rows per page", 10, 100, 50)
       show_sql = st.checkbox("Show SQL by default", value=True)
       export_format = st.selectbox("Export format", ["CSV", "Excel"])
   ```

### Contract

**Input**:
- `available_datasets`: List[str] - Available dataset names
- `current_dataset`: str - Currently selected dataset
- `connection_mode`: str - "sample" or "database"

**Output**: `SidebarConfig` dataclass with user selections

**Side Effects**: Updates `st.session_state` with user selections

## 2. Query Input Component

**Module**: `src/ui/components/query_input.py`

### API

```python
from src/ui/components.query_input import render_query_input

# Render query input area
user_query = render_query_input(
    placeholder="Ask a question about your data...",
    examples=[
        "Show me total revenue by region",
        "Who are the top 10 customers by order volume?",
        "What products are selling best this quarter?"
    ]
)

# Returns Optional[str] (None if no query submitted)
```

### UI Elements

1. **Text Area**
   ```python
   query = st.text_area(
       "Your Question",
       placeholder=placeholder,
       height=100,
       key="query_input"
   )
   ```

2. **Example Queries** (Clickable buttons)
   ```python
   st.caption("Try these examples:")
   cols = st.columns(3)
   for i, example in enumerate(examples):
       if cols[i % 3].button(example, use_container_width=True):
           st.session_state.query_input = example
           st.rerun()
   ```

3. **Submit Button**
   ```python
   submitted = st.button("Generate SQL & Run", type="primary")
   ```

### Contract

**Input**:
- `placeholder`: str - Placeholder text
- `examples`: List[str] - Example queries to display

**Output**: `Optional[str]` - User query if submitted, None otherwise

**Side Effects**: Updates `st.session_state.query_input` when example clicked

## 3. SQL Display Component

**Module**: `src/ui/components/sql_display.py`

### API

```python
from src.ui/components.sql_display import render_sql_display

render_sql_display(
    sql="SELECT * FROM customers LIMIT 10",
    execution_time_ms=245,
    show_by_default=True
)
```

### UI Elements

1. **Expandable Accordion**
   ```python
   with st.expander("Generated SQL ✓ (245ms)", expanded=show_by_default):
       st.code(sql, language="sql", line_numbers=True)
   ```

2. **Copy Button**
   ```python
   if st.button("📋 Copy SQL"):
       st.write(f"```\n{sql}\n```")  # Triggers browser copy
   ```

3. **Execution Info**
   ```python
   st.caption(f"Executed in {execution_time_ms}ms")
   ```

### Contract

**Input**:
- `sql`: str - SQL query to display
- `execution_time_ms`: Optional[int] - Query execution time
- `show_by_default`: bool - Whether expanded by default

**Output**: None (pure UI rendering)

**Side Effects**: None

## 4. Results Table Component

**Module**: `src/ui/components/results_table.py`

### API

```python
from src.ui.components.results_table import render_results_table
import pandas as pd

render_results_table(
    data=results_df,
    query_id=uuid4(),
    rows_per_page=50
)
```

### UI Elements

1. **Data Table** (Paginated)
   ```python
   # Streamlit native dataframe with pagination
   st.dataframe(
       data.iloc[start:end],
       use_container_width=True,
       height=600
   )
   ```

2. **Pagination Controls**
   ```python
   col1, col2, col3 = st.columns([1, 2, 1])
   with col1:
       if st.button("◀ Previous", disabled=page == 1):
           st.session_state.current_page -= 1
   with col2:
       st.write(f"Page {page} of {total_pages} ({total_rows} rows)")
   with col3:
       if st.button("Next ▶", disabled=page == total_pages):
           st.session_state.current_page += 1
   ```

3. **Export Buttons**
   ```python
   col1, col2 = st.columns(2)
   with col1:
       csv = data.to_csv(index=False)
       st.download_button("📥 Download CSV", csv, "results.csv")
   with col2:
       # Excel export (requires openpyxl)
       buffer = io.BytesIO()
       data.to_excel(buffer, index=False)
       st.download_button("📥 Download Excel", buffer.getvalue(), "results.xlsx")
   ```

4. **Data Summary**
   ```python
   st.caption(f"Showing {len(data)} rows × {len(data.columns)} columns")
   if data.empty:
       st.info("No results found")
   ```

### Contract

**Input**:
- `data`: pd.DataFrame - Query results
- `query_id`: UUID - Unique query identifier
- `rows_per_page`: int - Number of rows per page (default: 50)

**Output**: None (pure UI rendering)

**Side Effects**: Updates `st.session_state` for pagination

## 5. Suggestions Component

**Module**: `src/ui/components/suggestions.py`

### API

```python
from src.ui.components.suggestions import render_suggestions

selected = render_suggestions(
    query="Show me total revenue by region",
    results=results_df,
    suggestions=[
        "Break down by product category",
        "Compare to last year",
        "Show top 10 regions only"
    ]
)

# Returns Optional[str] - Selected suggestion if clicked, None otherwise
```

### UI Elements

1. **Suggestion Buttons** (Inline)
   ```python
   st.caption("💡 Follow-up questions:")
   cols = st.columns(len(suggestions))
   for i, suggestion in enumerate(suggestions):
       if cols[i].button(suggestion, key=f"suggest_{i}"):
           return suggestion
   ```

2. **Visual Styling**
   ```python
   st.markdown("""
   <style>
   .stButton button {
       background-color: #f0f2f6;
       border: 1px solid #e0e0e0;
       border-radius: 8px;
       padding: 8px 12px;
   }
   </style>
   """, unsafe_allow_html=True)
   ```

### Contract

**Input**:
- `query`: str - Original query
- `results`: pd.DataFrame - Query results (for context)
- `suggestions`: List[str] - Suggested follow-up questions

**Output**: `Optional[str]` - Selected suggestion if clicked

**Side Effects**: Updates `st.session_state.query_input` if suggestion clicked

## 6. History Component

**Module**: `src/ui/components/history.py`

### API

```python
from src.ui.components.history import render_history

selected_entry = render_history(
    conversation_history=st.session_state.conversation_history,
    max_display=20
)

# Returns Optional[ConversationEntry] - Selected entry if clicked, None otherwise
```

### UI Elements

1. **Conversation Timeline** (Collapsible)
   ```python
   with st.expander(f"Conversation History ({len(history)} queries)", expanded=False):
       for i, entry in enumerate(reversed(history[-max_display:])):
           with st.container():
               st.markdown(f"**Query {len(history) - i}**: {entry.user_input}")
               st.caption(f"{entry.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
               if st.button("Rerun", key=f"rerun_{entry.query_id}"):
                   return entry
               st.divider()
   ```

2. **Clear History Button**
   ```python
   if st.button("🗑️ Clear History"):
       st.session_state.conversation_history = []
       st.rerun()
   ```

### Contract

**Input**:
- `conversation_history`: List[ConversationEntry] - All conversation entries
- `max_display`: int - Maximum entries to display (default: 20)

**Output**: `Optional[ConversationEntry]` - Selected entry if "Rerun" clicked

**Side Effects**: May update `st.session_state.conversation_history` (clear)

## Session State Contract

**Module**: `src/ui/utils/session_state.py`

### Required Session State Keys

```python
# Initialize session state
def init_session_state():
    if 'conversation_history' not in st.session_state:
        st.session_state.conversation_history = []
    if 'active_dataset' not in st.session_state:
        st.session_state.active_dataset = 'default'
    if 'connection_mode' not in st.session_state:
        st.session_state.connection_mode = 'sample'
    if 'query_input' not in st.session_state:
        st.session_state.query_input = ''
    if 'current_page' not in st.session_state:
        st.session_state.current_page = 1
    if 'display_preferences' not in st.session_state:
        st.session_state.display_preferences = DisplayPreferences()
```

### Session State Keys

| Key | Type | Description |
|-----|------|-------------|
| conversation_history | List[ConversationEntry] | All queries and results |
| active_dataset | str | Currently selected dataset name |
| connection_mode | str | "sample" or "database" |
| query_input | str | Current query input text |
| current_page | int | Current page number for pagination |
| display_preferences | DisplayPreferences | User display settings |

## Error Handling Contract

### Error Display

```python
try:
    results = execute_query(sql)
except Exception as e:
    st.error(f"❌ Query failed: {str(e)}")
    st.info("💡 Try simplifying your query or check the schema browser")
    # Show available tables
    st.json({"available_tables": adapter.list_tables()})
```

### Warning Display

```python
if len(results) > 1000:
    st.warning(f"⚠️ Large result set ({len(results)} rows). Consider adding a LIMIT clause.")
```

### Success Display

```python
st.success(f"✓ Query completed successfully ({execution_time}ms, {len(results)} rows)")
```

## Performance Contract

| Component | Max Render Time | Notes |
|-----------|----------------|-------|
| Sidebar | < 100ms | Cached schema information |
| Query Input | < 50ms | Minimal DOM |
| SQL Display | < 100ms | Syntax highlighting may take time |
| Results Table | < 500ms | For 50 rows per page |
| Suggestions | < 50ms | 3-5 buttons only |
| History | < 200ms | Lazy rendering with expander |

**Total Page Load**: < 1 second (excluding query execution)

## Testing Requirements

### Unit Tests

1. Test each component renders without errors
2. Test component input validation
3. Test session state updates
4. Test error display formatting

### Integration Tests

1. Test full query workflow: input → SQL → results → suggestions
2. Test pagination with various dataset sizes
3. Test export functionality (CSV, Excel)
4. Test conversation history management

### UI Tests (Manual or Playwright)

1. Test responsive layout (different screen sizes)
2. Test interaction: button clicks, input typing, scrolling
3. Test browser compatibility (Chrome, Firefox, Safari, Edge)

## Version History

- **1.0.0** (2026-02-03): Initial contract
  - 6 reusable components
  - Session state management
  - Error handling patterns
  - Performance benchmarks
