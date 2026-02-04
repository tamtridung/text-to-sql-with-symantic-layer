"""Data models for natural language queries and SQL generation."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List
from uuid import UUID, uuid4


class QueryIntent(Enum):
    """Enum for different query intention types."""
    DATA_RETRIEVAL = "data_retrieval"
    AGGREGATION = "aggregation"
    COMPARISON = "comparison"
    TREND_ANALYSIS = "trend_analysis"
    CLARIFICATION_NEEDED = "clarification_needed"
    UNKNOWN = "unknown"


class QueryStatus(Enum):
    """Enum for query execution status."""
    SUBMITTED = "submitted"
    PARSING = "parsing"
    GENERATING_SQL = "generating_sql"
    VALIDATING = "validating"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"


@dataclass
class NaturalLanguageQuery:
    """
    Represents a natural language query from the user.
    
    Attributes:
        query_id: Unique identifier for the query
        user_input: The original natural language query text
        session_id: Identifier for the user's session
        timestamp: When the query was submitted
        intent: Classified intent of the query
        is_followup: Whether this is a follow-up query
        context_used: Whether conversation context was used
        metadata: Additional metadata about the query
    """
    user_input: str
    session_id: str
    query_id: UUID = field(default_factory=uuid4)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    intent: QueryIntent = QueryIntent.UNKNOWN
    is_followup: bool = False
    context_used: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate query constraints."""
        if not self.user_input or not self.user_input.strip():
            raise ValueError("User input cannot be empty")
        if len(self.user_input) > 1000:
            raise ValueError("User input cannot exceed 1000 characters")


@dataclass
class SQLQuery:
    """
    Represents a generated SQL query.
    
    Attributes:
        query_id: Reference to the parent NaturalLanguageQuery
        generated_sql: The generated SQL statement
        attempt_number: Retry attempt number (1-based)
        status: Current execution status
        validated: Whether the SQL passed validation
        tables_referenced: List of tables used in the query
        columns_referenced: List of columns used in the query
        estimated_row_count: Estimated number of rows to be returned
        metadata: Additional SQL generation metadata
    """
    query_id: UUID
    generated_sql: str
    attempt_number: int = 1
    status: QueryStatus = QueryStatus.SUBMITTED
    validated: bool = False
    tables_referenced: List[str] = field(default_factory=list)
    columns_referenced: List[str] = field(default_factory=list)
    estimated_row_count: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Validate SQL query constraints."""
        if not self.generated_sql or not self.generated_sql.strip():
            raise ValueError("Generated SQL cannot be empty")
        if self.attempt_number < 1 or self.attempt_number > 3:
            raise ValueError("Attempt number must be between 1 and 3")


@dataclass
class AmbiguityDetection:
    """
    Represents detected ambiguities in a query.
    
    Attributes:
        has_ambiguity: Whether ambiguity was detected
        ambiguous_terms: List of ambiguous terms found
        possible_interpretations: Possible meanings for each term
        clarification_needed: Whether user clarification is required
        suggested_questions: Questions to ask user for clarification
    """
    has_ambiguity: bool = False
    ambiguous_terms: List[str] = field(default_factory=list)
    possible_interpretations: Dict[str, List[str]] = field(default_factory=dict)
    clarification_needed: bool = False
    suggested_questions: List[str] = field(default_factory=list)
