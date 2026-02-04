"""Session state initialization for Streamlit UI."""
import streamlit as st
from typing import Any, Dict


def init_session_state():
    """Initialize Streamlit session state with default values."""
    
    # Connection and dataset
    if 'connection_mode' not in st.session_state:
        st.session_state.connection_mode = 'sample'
    
    if 'active_dataset' not in st.session_state:
        st.session_state.active_dataset = 'default'
    
    if 'duckdb_adapter' not in st.session_state:
        st.session_state.duckdb_adapter = None
    
    # Query and results
    if 'current_query_input' not in st.session_state:
        st.session_state.current_query_input = ''
    
    if 'last_query' not in st.session_state:
        st.session_state.last_query = None
    
    if 'last_sql' not in st.session_state:
        st.session_state.last_sql = None
    
    if 'last_results' not in st.session_state:
        st.session_state.last_results = None
    
    if 'last_error' not in st.session_state:
        st.session_state.last_error = None
    
    if 'execution_time_ms' not in st.session_state:
        st.session_state.execution_time_ms = None
    
    # Conversation history
    if 'conversation_history' not in st.session_state:
        st.session_state.conversation_history = []
    
    # Display preferences
    if 'rows_per_page' not in st.session_state:
        st.session_state.rows_per_page = 50
    
    if 'show_sql_by_default' not in st.session_state:
        st.session_state.show_sql_by_default = True
    
    if 'export_format' not in st.session_state:
        st.session_state.export_format = 'csv'
