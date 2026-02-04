"""Conversation history component."""
import streamlit as st
from typing import List, Optional


def render_history(
    conversation_history: List = None,
    max_display: int = 20
) -> None:
    """
    Render conversation history.
    
    Args:
        conversation_history: List of conversation entries
        max_display: Maximum number of entries to display
    """
    if not conversation_history:
        return
    
    with st.expander(f"📜 Conversation History ({len(conversation_history)} queries)", expanded=False):
        if st.button("🗑️ Clear History"):
            st.session_state.conversation_history = []
            st.rerun()
        
        st.markdown("---")
        
        # Show most recent first
        for i, entry in enumerate(reversed(conversation_history[-max_display:])):
            col1, col2 = st.columns([4, 1])
            
            with col1:
                st.write(f"**Q{len(conversation_history) - i}:** {entry.get('query', 'Unknown query')}")
            
            with col2:
                if st.button("🔄 Rerun", key=f"rerun_{i}"):
                    st.session_state.current_query_input = entry.get('query', '')
                    st.rerun()
            
            if i < min(len(conversation_history), max_display) - 1:
                st.markdown("---")
