"""Context manager for maintaining conversation history."""
from typing import Dict, Optional
from uuid import UUID

from ..models.context import ConversationContext, QuerySummary
from ..utils.logger import get_logger

logger = get_logger(__name__)


class ContextManager:
    """
    Manages conversation context for user sessions.
    
    Maintains query history and extracted context (filters, metrics, etc.)
    for contextual follow-up queries.
    """
    
    def __init__(self):
        """Initialize context manager with session storage."""
        self._sessions: Dict[str, ConversationContext] = {}
    
    def get_context(self, session_id: str) -> ConversationContext:
        """
        Get or create conversation context for a session.
        
        Args:
            session_id: User session identifier
            
        Returns:
            ConversationContext for the session
        """
        if session_id not in self._sessions:
            self._sessions[session_id] = ConversationContext(session_id=session_id)
            logger.info(f"Created new conversation context for session: {session_id}")
        
        return self._sessions[session_id]
    
    def update_context(
        self,
        session_id: str,
        query_id: UUID,
        user_query: str,
        sql_query: str,
        filters: Optional[Dict] = None,
        metrics: Optional[list] = None,
        time_period: Optional[str] = None,
        tables_used: Optional[list] = None
    ) -> None:
        """
        Update context with new query information.
        
        Args:
            session_id: User session identifier
            query_id: Query unique ID
            user_query: Original natural language query
            sql_query: Generated SQL
            filters: Extracted filter conditions
            metrics: Extracted metrics
            time_period: Extracted time period
            tables_used: Tables referenced in query
        """
        context = self.get_context(session_id)
        
        summary = QuerySummary(
            query_id=query_id,
            user_query=user_query,
            sql_query=sql_query,
            filters=filters or {},
            metrics=metrics or [],
            time_period=time_period,
            tables_used=tables_used or []
        )
        
        context.add_query(summary)
        
        logger.info(
            f"Updated context for session {session_id}: "
            f"{len(context.query_history)} queries in history"
        )
    
    def clear_context(self, session_id: str) -> None:
        """
        Clear context for a session.
        
        Args:
            session_id: User session identifier
        """
        if session_id in self._sessions:
            self._sessions[session_id].clear()
            logger.info(f"Cleared context for session: {session_id}")
    
    def remove_session(self, session_id: str) -> None:
        """
        Remove a session entirely.
        
        Args:
            session_id: User session identifier
        """
        if session_id in self._sessions:
            del self._sessions[session_id]
            logger.info(f"Removed session: {session_id}")
    
    def get_context_summary(self, session_id: str) -> Dict:
        """
        Get context summary for LLM prompt.
        
        Args:
            session_id: User session identifier
            
        Returns:
            Dictionary with context summary
        """
        context = self.get_context(session_id)
        return context.get_context_summary()
    
    def has_context(self, session_id: str) -> bool:
        """
        Check if session has any query history.
        
        Args:
            session_id: User session identifier
            
        Returns:
            True if session has query history
        """
        if session_id not in self._sessions:
            return False
        
        context = self._sessions[session_id]
        return len(context.query_history) > 0


# Global context manager instance
context_manager = ContextManager()
