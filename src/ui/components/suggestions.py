"""Follow-up suggestions component."""
import streamlit as st
from typing import List, Optional


def render_suggestions(
    query: Optional[str] = None,
    results: Optional[any] = None,
    suggestions: Optional[List[str]] = None
) -> None:
    """
    Render follow-up query suggestions.
    
    Args:
        query: Original query
        results: Query results
        suggestions: List of suggestion strings
    """
    if suggestions is None or not suggestions:
        # Default suggestions
        suggestions = [
            "Show me more details",
            "Break down by category",
            "Compare to last year",
        ]
    
    if not suggestions:
        return
    
    st.subheader("💡 Try these follow-ups")
    
    cols = st.columns(min(len(suggestions), 3))
    
    for i, suggestion in enumerate(suggestions[:3]):
        if cols[i].button(f"▶️ {suggestion}", key=f"suggestion_{i}"):
            st.session_state.current_query_input = suggestion
            st.rerun()
