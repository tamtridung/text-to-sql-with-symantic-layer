"""Data models for conversation context and session management."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any, List
from uuid import UUID


@dataclass
class QuerySummary:
    """
    Condensed summary of a previous query for context retention.
    
    Attributes:
        query_id: Unique query identifier
        user_query: Original natural language query
        sql_query: Generated SQL
        filters: Extracted filter conditions
        metrics: Extracted metrics/aggregations
        time_period: Extracted time period
        tables_used: Tables referenced in query
        timestamp: When query was executed
    """
    query_id: UUID
    user_query: str
    sql_query: str
    filters: Dict[str, Any] = field(default_factory=dict)
    metrics: List[str] = field(default_factory=list)
    time_period: Optional[str] = None
    tables_used: List[str] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ConversationContext:
    """
    Maintains conversation context for a user session.
    
    Attributes:
        session_id: Unique session identifier
        query_history: List of previous query summaries (max 10)
        active_filters: Currently active filter conditions
        last_metric: Last queried metric
        last_time_period: Last queried time period
        last_tables: Last tables referenced
        created_at: Session creation time
        last_updated: Last activity time
    """
    session_id: str
    query_history: List[QuerySummary] = field(default_factory=list)
    active_filters: Dict[str, Any] = field(default_factory=dict)
    last_metric: Optional[str] = None
    last_time_period: Optional[str] = None
    last_tables: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_updated: datetime = field(default_factory=datetime.utcnow)
    
    def add_query(self, summary: QuerySummary) -> None:
        """
        Add a new query to history, maintaining max 10 queries.
        
        Args:
            summary: QuerySummary to add
        """
        self.query_history.append(summary)
        
        # Keep only last 10 queries
        if len(self.query_history) > 10:
            self.query_history = self.query_history[-10:]
            
        # Update context from latest query
        if summary.filters:
            self.active_filters.update(summary.filters)
        if summary.metrics:
            self.last_metric = summary.metrics[-1]
        if summary.time_period:
            self.last_time_period = summary.time_period
        if summary.tables_used:
            self.last_tables = summary.tables_used
            
        self.last_updated = datetime.utcnow()
    
    def get_recent_queries(self, count: int = 3) -> List[QuerySummary]:
        """
        Get most recent queries from history.
        
        Args:
            count: Number of queries to retrieve
            
        Returns:
            List of recent QuerySummary objects
        """
        return self.query_history[-count:] if self.query_history else []
    
    def get_context_summary(self) -> Dict[str, Any]:
        """
        Get a summary of current context for LLM prompt.
        
        Returns:
            Dictionary with context summary
        """
        recent = self.get_recent_queries(3)
        return {
            "recent_queries": [q.user_query for q in recent],
            "active_filters": self.active_filters,
            "last_metric": self.last_metric,
            "last_time_period": self.last_time_period,
            "last_tables": self.last_tables,
            "query_count": len(self.query_history)
        }
    
    def clear(self) -> None:
        """Clear all context data."""
        self.query_history.clear()
        self.active_filters.clear()
        self.last_metric = None
        self.last_time_period = None
        self.last_tables.clear()
        self.last_updated = datetime.utcnow()


@dataclass
class VerificationRequest:
    """
    Request for analyst verification of query results.
    
    Attributes:
        request_id: Unique verification request ID
        query_id: Reference to the query being verified
        session_id: User session ID
        user_query: Original natural language query
        generated_sql: Generated SQL statement
        result_preview: Sample of query results
        requester_notes: Notes from the requester
        analyst_notes: Notes from reviewing analyst
        status: Current verification status
        reviewed_by: Analyst who reviewed
        requested_at: When verification was requested
        reviewed_at: When verification was completed
    """
    query_id: UUID
    session_id: str
    user_query: str
    generated_sql: str
    request_id: UUID = field(default_factory=lambda: __import__('uuid').uuid4())
    result_preview: Optional[Dict[str, Any]] = None
    requester_notes: Optional[str] = None
    analyst_notes: Optional[str] = None
    status: str = "pending"
    reviewed_by: Optional[str] = None
    requested_at: datetime = field(default_factory=datetime.utcnow)
    reviewed_at: Optional[datetime] = None
    
    def approve(self, analyst: str, notes: Optional[str] = None) -> None:
        """
        Approve the verification request.
        
        Args:
            analyst: Name of approving analyst
            notes: Optional approval notes
        """
        self.status = "approved"
        self.reviewed_by = analyst
        self.analyst_notes = notes
        self.reviewed_at = datetime.utcnow()
    
    def flag(self, analyst: str, notes: str) -> None:
        """
        Flag the verification request as problematic.
        
        Args:
            analyst: Name of reviewing analyst
            notes: Required explanation of issues
        """
        self.status = "flagged"
        self.reviewed_by = analyst
        self.analyst_notes = notes
        self.reviewed_at = datetime.utcnow()
