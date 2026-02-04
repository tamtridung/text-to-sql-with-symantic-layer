"""Data models for query results and execution outcomes."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any, List
from uuid import UUID
import pandas as pd


class ResultStatus(Enum):
    """Enum for query result status."""
    SUCCESS = "success"
    ERROR = "error"
    TIMEOUT = "timeout"
    PARTIAL = "partial"
    EMPTY = "empty"


@dataclass
class QueryResult:
    """
    Represents the result of a SQL query execution.
    
    Attributes:
        query_id: Reference to the parent SQLQuery
        status: Execution status
        row_count: Number of rows returned
        execution_time_ms: Time taken to execute query in milliseconds
        result_data: The actual query results (as pandas DataFrame)
        columns: List of column names in results
        error_message: Error message if query failed
        exceeded_limit: Whether result exceeded row limit
        export_required: Whether results should be exported to file
        export_path: Path to exported file if generated
        metadata: Additional result metadata
    """
    query_id: UUID
    status: ResultStatus
    row_count: int = 0
    execution_time_ms: float = 0.0
    result_data: Optional[pd.DataFrame] = None
    columns: List[str] = field(default_factory=list)
    error_message: Optional[str] = None
    exceeded_limit: bool = False
    export_required: bool = False
    export_path: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self):
        """Validate and process result constraints."""
        # Check row limit
        if self.row_count > 100000:
            self.exceeded_limit = True
            self.export_required = True
            
        # Extract columns from DataFrame if present
        if self.result_data is not None and not self.columns:
            self.columns = list(self.result_data.columns)
            
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert result to dictionary (excluding DataFrame for serialization).
        
        Returns:
            Dictionary representation of the result
        """
        return {
            "query_id": str(self.query_id),
            "status": self.status.value,
            "row_count": self.row_count,
            "execution_time_ms": self.execution_time_ms,
            "columns": self.columns,
            "error_message": self.error_message,
            "exceeded_limit": self.exceeded_limit,
            "export_required": self.export_required,
            "export_path": self.export_path,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata
        }
    
    def get_preview(self, num_rows: int = 100) -> Optional[pd.DataFrame]:
        """
        Get a preview of the result data.
        
        Args:
            num_rows: Number of rows to include in preview
            
        Returns:
            DataFrame with limited rows or None if no data
        """
        if self.result_data is None:
            return None
        return self.result_data.head(num_rows)


@dataclass
class ErrorDetail:
    """
    Detailed information about query errors.
    
    Attributes:
        error_type: Category of error (syntax, column_not_found, etc.)
        error_message: Raw error message from database
        user_friendly_message: Simplified error message for users
        suggested_fix: Suggested correction for the error
        recoverable: Whether error can be auto-corrected
        retry_recommended: Whether query should be retried
        context: Additional context about the error
    """
    error_type: str
    error_message: str
    user_friendly_message: str
    suggested_fix: Optional[str] = None
    recoverable: bool = False
    retry_recommended: bool = False
    context: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QueryMetrics:
    """
    Performance metrics for query execution.
    
    Attributes:
        total_time_ms: Total time from query to results
        parse_time_ms: Time to parse natural language
        sql_generation_time_ms: Time to generate SQL
        validation_time_ms: Time to validate SQL
        execution_time_ms: Time to execute SQL
        formatting_time_ms: Time to format results
        llm_api_calls: Number of LLM API calls made
        retry_count: Number of retry attempts
    """
    total_time_ms: float = 0.0
    parse_time_ms: float = 0.0
    sql_generation_time_ms: float = 0.0
    validation_time_ms: float = 0.0
    execution_time_ms: float = 0.0
    formatting_time_ms: float = 0.0
    llm_api_calls: int = 0
    retry_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary."""
        return {
            "total_time_ms": self.total_time_ms,
            "parse_time_ms": self.parse_time_ms,
            "sql_generation_time_ms": self.sql_generation_time_ms,
            "validation_time_ms": self.validation_time_ms,
            "execution_time_ms": self.execution_time_ms,
            "formatting_time_ms": self.formatting_time_ms,
            "llm_api_calls": self.llm_api_calls,
            "retry_count": self.retry_count
        }
