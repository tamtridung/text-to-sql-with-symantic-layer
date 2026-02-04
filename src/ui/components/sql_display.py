"""SQL display component with syntax highlighting."""
import streamlit as st
from typing import Optional


def render_sql_display(
    sql: str,
    execution_time_ms: Optional[int] = None,
    show_by_default: bool = True
) -> None:
    """
    Render SQL query with syntax highlighting in expandable container.
    
    Args:
        sql: SQL query string
        execution_time_ms: Query execution time in milliseconds
        show_by_default: Whether expander is expanded by default
    """
    if not sql:
        return
    
    # Create expander title with execution time
    title = "📝 Generated SQL"
    if execution_time_ms is not None:
        title += f" (executed in {execution_time_ms}ms)"
    
    with st.expander(title, expanded=show_by_default):
        st.code(sql, language="sql", line_numbers=True)
