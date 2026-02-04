"""Query input component for natural language queries."""
import streamlit as st
from typing import List, Optional


def render_query_input(
    placeholder: str = "Ask a question about your data...",
    examples: Optional[List[str]] = None
) -> Optional[str]:
    """
    Render query input text area with example queries.
    
    Args:
        placeholder: Placeholder text for input
        examples: List of example queries to display as buttons
        
    Returns:
        Submitted query text or None if not submitted
    """
    if examples is None:
        examples = [
            "Show me total revenue by region",
            "What are the top 5 products by sales?",
            "Which customers have placed the most orders?",
        ]
    
    st.subheader("Ask a Question")
    
    # Example queries as buttons
    st.write("**Try an example:**")
    cols = st.columns(len(examples))
    
    for i, example in enumerate(examples):
        if cols[i].button(f"💡 {example[:30]}...", key=f"example_{i}"):
            st.session_state.current_query_input = example
            st.rerun()
    
    # Text area for query input
    query = st.text_area(
        "Your Question",
        value=st.session_state.current_query_input,
        placeholder=placeholder,
        height=100,
        key="query_input_area"
    )
    
    # Submit button
    submitted = st.button("🚀 Generate SQL & Run Query", type="primary", use_container_width=True)
    
    if submitted and query.strip():
        return query.strip()
    
    return None
