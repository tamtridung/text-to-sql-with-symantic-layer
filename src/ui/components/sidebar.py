"""Sidebar component with dataset info and settings."""
import streamlit as st
from pathlib import Path


def render_sidebar():
    """Render sidebar with dataset information and settings."""
    st.sidebar.title("Text-to-SQL App")
    st.sidebar.markdown("---")
    
    # Dataset information
    st.sidebar.subheader("📁 Current Dataset")
    st.sidebar.info(f"**{st.session_state.active_dataset}**\n\nMode: Sample Data")
    
    # Settings
    st.sidebar.markdown("---")
    st.sidebar.subheader("⚙️ Settings")
    
    # Rows per page
    rows_per_page = st.sidebar.slider(
        "Rows per page",
        min_value=10,
        max_value=100,
        value=st.session_state.rows_per_page,
        step=10
    )
    st.session_state.rows_per_page = rows_per_page
    
    # Show SQL by default
    show_sql = st.sidebar.checkbox(
        "Show SQL by default",
        value=st.session_state.show_sql_by_default
    )
    st.session_state.show_sql_by_default = show_sql
    
    # About
    st.sidebar.markdown("---")
    st.sidebar.caption("💡 Ask questions in natural language and get SQL queries with results instantly!")
