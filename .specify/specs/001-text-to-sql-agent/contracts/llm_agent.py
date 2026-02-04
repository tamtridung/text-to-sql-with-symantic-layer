"""
LLM Agent Interface Contract
Text-to-SQL Query Agent

Purpose: Defines the interface for LLM-based SQL generation and query understanding
"""

from typing import Protocol, Dict, List, Optional
from dataclasses import dataclass
from enum import Enum


class QueryIntent(Enum):
    """Classification of user query intent"""
    DATA_QUERY = "data_query"          # Requires SQL generation
    NON_DATA_QUESTION = "non_data"     # General question, no SQL needed
    AMBIGUOUS = "ambiguous"             # Needs clarification
    GREETING = "greeting"               # Conversational


class AmbiguityType(Enum):
    """Types of ambiguities that require clarification"""
    MISSING_TIME_PERIOD = "missing_time_period"
    UNCLEAR_METRIC = "unclear_metric"
    MULTIPLE_INTERPRETATIONS = "multiple_interpretations"
    INSUFFICIENT_CONTEXT = "insufficient_context"


@dataclass
class IntentResult:
    """Result of query intent classification"""
    intent: QueryIntent
    confidence: float  # 0.0 to 1.0
    reasoning: str     # Why this classification was chosen


@dataclass
class AmbiguityResult:
    """Result of ambiguity detection"""
    is_ambiguous: bool
    ambiguity_types: List[AmbiguityType]
    clarification_needed: str  # Question to ask user
    confidence: float          # 0.0 to 1.0


@dataclass
class SQLResponse:
    """Response from SQL generation"""
    sql: str
    confidence: float              # 0.0 to 1.0 how confident LLM is
    reasoning: str                 # Step-by-step explanation
    tables_used: List[str]         # Tables referenced in query
    columns_used: List[str]        # Columns referenced
    filters_applied: Dict[str, any]  # Extracted filters (region, date, etc.)


@dataclass
class ErrorExplanation:
    """Plain language explanation of SQL error"""
    user_message: str              # Non-technical explanation
    suggested_fix: str             # What user should try
    technical_details: Optional[str]  # For verification requests


class LLMAgent(Protocol):
    """
    Protocol for LLM-based agents in the system.
    
    Implementations must handle:
    - Natural language understanding
    - SQL generation from NL queries
    - Error analysis and self-correction
    - Ambiguity detection
    
    All methods are stateless - context passed explicitly.
    """
    
    def classify_intent(
        self,
        user_query: str,
        conversation_history: Optional[List[Dict]] = None
    ) -> IntentResult:
        """
        Determine if query requires SQL generation or other handling.
        
        Args:
            user_query: Raw natural language input from user
            conversation_history: Previous queries in session (max 10)
            
        Returns:
            IntentResult with classification and confidence
            
        Example:
            >>> result = agent.classify_intent("Show me Q4 bookings")
            >>> result.intent == QueryIntent.DATA_QUERY
            True
            >>> result.confidence > 0.9
            True
        """
        ...
    
    def detect_ambiguity(
        self,
        user_query: str,
        metadata: List[Dict],
        conversation_context: Optional[Dict] = None
    ) -> AmbiguityResult:
        """
        Check if query is clear enough to generate SQL.
        
        Args:
            user_query: Natural language query
            metadata: Available tables/columns from metadata search
            conversation_context: Session context (filters, last metric, etc.)
            
        Returns:
            AmbiguityResult indicating if clarification needed
            
        Example:
            >>> result = agent.detect_ambiguity("Show me bookings")
            >>> result.is_ambiguous
            True
            >>> "time period" in result.clarification_needed
            True
        """
        ...
    
    def generate_sql(
        self,
        user_query: str,
        conversation_context: Dict,
        metadata: List[Dict],
        few_shot_examples: Optional[List[Dict]] = None
    ) -> SQLResponse:
        """
        Generate PostgreSQL SQL from natural language query.
        
        Args:
            user_query: Natural language question
            conversation_context: Session state (history, filters, etc.)
            metadata: Schema info from metadata search
            few_shot_examples: Example NL→SQL pairs for prompting
            
        Returns:
            SQLResponse with generated SQL and explanation
            
        Raises:
            ValueError: If query cannot be converted to SQL
            
        Example:
            >>> response = agent.generate_sql(
            ...     "Show me GBV for Q4 2024",
            ...     context={},
            ...     metadata=[{table: "bookings", columns: [...]}]
            ... )
            >>> "SELECT" in response.sql
            True
            >>> "bookings" in response.tables_used
            True
        """
        ...
    
    def correct_sql_error(
        self,
        original_sql: str,
        error_message: str,
        metadata: List[Dict],
        attempt_number: int
    ) -> SQLResponse:
        """
        Analyze SQL error and generate corrected version.
        
        Args:
            original_sql: SQL that produced error
            error_message: PostgreSQL error message
            metadata: Available schema information
            attempt_number: Which retry attempt (1-3)
            
        Returns:
            SQLResponse with corrected SQL
            
        Example:
            >>> corrected = agent.correct_sql_error(
            ...     "SELECT booking_amt FROM bookings",
            ...     "column 'booking_amt' does not exist",
            ...     metadata=[...],
            ...     attempt_number=1
            ... )
            >>> "booking_amount" in corrected.sql
            True
        """
        ...
    
    def explain_error(
        self,
        error_message: str,
        sql: str,
        user_query: str
    ) -> ErrorExplanation:
        """
        Convert technical error to user-friendly explanation.
        
        Args:
            error_message: PostgreSQL error
            sql: SQL that caused error
            user_query: Original natural language query
            
        Returns:
            ErrorExplanation with plain language message
            
        Example:
            >>> explanation = agent.explain_error(
            ...     "column does not exist",
            ...     "SELECT bad_col FROM table",
            ...     "Show me revenue"
            ... )
            >>> "technical" not in explanation.user_message.lower()
            True
        """
        ...


class SupervisorAgent(Protocol):
    """
    Orchestrates routing and coordination between specialized agents.
    
    Responsibilities:
    - Route queries to appropriate handler (SQL agent, doc reader, etc.)
    - Maintain conversation flow
    - Handle retries and error escalation
    - Coordinate multi-step operations
    """
    
    def route_query(
        self,
        user_query: str,
        conversation_history: List[Dict]
    ) -> str:
        """
        Determine which specialized agent should handle this query.
        
        Args:
            user_query: User's input
            conversation_history: Session context
            
        Returns:
            Agent name: "sql_writer" | "doc_reader" | "clarification" | "error"
            
        Example:
            >>> agent = supervisor.route_query("Show me bookings", [])
            >>> agent == "sql_writer"
            True
        """
        ...
    
    def handle_query(
        self,
        user_query: str,
        session_id: str
    ) -> Dict:
        """
        Main entry point - orchestrate full query lifecycle.
        
        Args:
            user_query: Natural language input
            session_id: Browser session identifier
            
        Returns:
            Dict with keys: status, message, data, sql_used, etc.
            
        Example:
            >>> result = supervisor.handle_query("Q4 bookings", "session123")
            >>> result['status'] in ['success', 'error', 'needs_clarification']
            True
        """
        ...


# Type aliases for common structures
ConversationHistory = List[Dict[str, any]]
MetadataList = List[Dict[str, any]]
FewShotExamples = List[Dict[str, str]]  # {"nl_query": ..., "sql": ...}
