"""
SQL Executor Interface Contract
Text-to-SQL Query Agent

Purpose: Defines the interface for executing SQL queries against PostgreSQL
"""

from typing import Protocol, List, Dict, Optional, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime


class QueryStatus(Enum):
    """SQL query execution status"""
    PENDING = "pending"
    EXECUTING = "executing"
    SUCCESS = "success"
    ERROR = "error"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class ErrorType(Enum):
    """Categories of SQL errors"""
    SYNTAX_ERROR = "syntax"           # Invalid SQL syntax
    COLUMN_NOT_FOUND = "column_not_found"
    TABLE_NOT_FOUND = "table_not_found"
    TYPE_MISMATCH = "type_mismatch"
    PERMISSION_DENIED = "permission"
    TIMEOUT = "timeout"
    CONNECTION_ERROR = "connection"
    UNKNOWN = "unknown"


@dataclass
class ValidationResult:
    """Result of SQL syntax validation"""
    is_valid: bool
    is_select_only: bool          # Ensures read-only operation
    error_message: Optional[str]
    detected_tables: List[str]    # Tables referenced
    detected_columns: List[str]   # Columns referenced
    has_joins: bool
    has_subqueries: bool


@dataclass
class QueryResult:
    """Result from SQL execution"""
    status: QueryStatus
    column_names: List[str]
    rows: List[Dict[str, Any]]    # List of row dictionaries
    row_count: int                # Total rows returned
    execution_time_ms: int        # Query duration
    exceeded_limit: bool          # True if row_count > 100,000
    sql_executed: str             # Actual SQL that ran
    error_message: Optional[str]  # If status = ERROR
    error_type: Optional[ErrorType]
    timestamp: datetime


@dataclass
class QueryStats:
    """Performance statistics for executed query"""
    execution_time_ms: int
    rows_scanned: int
    bytes_processed: int
    cache_hit: bool
    plan_time_ms: int            # Query planning time
    execution_plan: Optional[str]  # EXPLAIN output


class SQLExecutor(Protocol):
    """
    Protocol for executing SQL queries against PostgreSQL.
    
    Responsibilities:
    - Validate SQL before execution (SELECT-only, syntax check)
    - Execute queries with timeout enforcement
    - Handle large result sets (pagination, export triggers)
    - Provide performance statistics
    - Enforce read-only access via database permissions
    
    Security: All queries executed with read-only database user.
    Performance: 30-second timeout limit enforced.
    """
    
    def validate_syntax(
        self,
        sql: str
    ) -> ValidationResult:
        """
        Validate SQL syntax and ensure read-only operation.
        
        Args:
            sql: SQL statement to validate
            
        Returns:
            ValidationResult with validation details
            
        Raises:
            None - validation errors returned in result
            
        Example:
            >>> result = executor.validate_syntax("SELECT * FROM bookings")
            >>> result.is_valid
            True
            >>> result.is_select_only
            True
            >>> 
            >>> bad_result = executor.validate_syntax("DROP TABLE bookings")
            >>> bad_result.is_select_only
            False
        """
        ...
    
    def execute_query(
        self,
        sql: str,
        timeout_seconds: int = 30,
        max_rows: Optional[int] = None
    ) -> QueryResult:
        """
        Execute SQL query against PostgreSQL database.
        
        Args:
            sql: SELECT statement to execute (validated first)
            timeout_seconds: Max execution time (default 30s)
            max_rows: Limit result set (None = no limit, but 100K display threshold)
            
        Returns:
            QueryResult with data and metadata
            
        Raises:
            ValueError: If SQL is not SELECT-only
            TimeoutError: If execution exceeds timeout
            PermissionError: If database user lacks permissions
            
        Example:
            >>> result = executor.execute_query("SELECT COUNT(*) FROM bookings")
            >>> result.status == QueryStatus.SUCCESS
            True
            >>> len(result.rows) > 0
            True
        """
        ...
    
    def check_row_count(
        self,
        sql: str
    ) -> int:
        """
        Get approximate row count without fetching all data.
        
        Useful for determining if result will exceed display limits
        before executing full query.
        
        Args:
            sql: SELECT statement
            
        Returns:
            Estimated row count (may be approximate for large results)
            
        Example:
            >>> count = executor.check_row_count("SELECT * FROM bookings WHERE date > '2024-01-01'")
            >>> count > 0
            True
        """
        ...
    
    def execute_with_pagination(
        self,
        sql: str,
        page_size: int = 1000,
        page: int = 1
    ) -> QueryResult:
        """
        Execute query with pagination for large result sets.
        
        Args:
            sql: SELECT statement (LIMIT/OFFSET added automatically)
            page_size: Rows per page
            page: Page number (1-indexed)
            
        Returns:
            QueryResult for specified page
            
        Example:
            >>> result = executor.execute_with_pagination(
            ...     "SELECT * FROM bookings",
            ...     page_size=100,
            ...     page=1
            ... )
            >>> len(result.rows) <= 100
            True
        """
        ...
    
    def get_query_stats(
        self,
        sql: str
    ) -> QueryStats:
        """
        Get performance statistics without executing query.
        
        Uses PostgreSQL EXPLAIN to estimate query cost and plan.
        
        Args:
            sql: SELECT statement to analyze
            
        Returns:
            QueryStats with estimated performance metrics
            
        Example:
            >>> stats = executor.get_query_stats("SELECT * FROM bookings")
            >>> stats.plan_time_ms > 0
            True
        """
        ...
    
    def test_connection(self) -> bool:
        """
        Verify database connection is active.
        
        Returns:
            True if connected, False otherwise
            
        Example:
            >>> executor.test_connection()
            True
        """
        ...
    
    def get_table_row_count(
        self,
        table_name: str
    ) -> int:
        """
        Get approximate row count for a table.
        
        Uses PostgreSQL statistics for fast estimate.
        
        Args:
            table_name: Table to check
            
        Returns:
            Approximate row count
            
        Example:
            >>> count = executor.get_table_row_count("bookings")
            >>> count >= 0
            True
        """
        ...


class ErrorCorrector(Protocol):
    """
    Protocol for automatic SQL error correction.
    
    Analyzes PostgreSQL error messages and attempts to fix
    common issues without user intervention.
    """
    
    def analyze_error(
        self,
        sql: str,
        error_message: str,
        database_schema: Dict
    ) -> ErrorType:
        """
        Classify SQL error type.
        
        Args:
            sql: SQL that caused error
            error_message: PostgreSQL error message
            database_schema: Available schema information
            
        Returns:
            ErrorType classification
            
        Example:
            >>> error_type = corrector.analyze_error(
            ...     "SELECT bad_col FROM bookings",
            ...     "column 'bad_col' does not exist",
            ...     schema_info
            ... )
            >>> error_type == ErrorType.COLUMN_NOT_FOUND
            True
        """
        ...
    
    def suggest_correction(
        self,
        sql: str,
        error_type: ErrorType,
        error_message: str,
        metadata: List[Dict]
    ) -> Optional[str]:
        """
        Generate corrected SQL based on error analysis.
        
        Args:
            sql: Original SQL with error
            error_type: Classified error type
            error_message: PostgreSQL error
            metadata: Available schema for corrections
            
        Returns:
            Corrected SQL string, or None if cannot auto-fix
            
        Example:
            >>> corrected = corrector.suggest_correction(
            ...     "SELECT booking_amt FROM bookings",
            ...     ErrorType.COLUMN_NOT_FOUND,
            ...     "column does not exist",
            ...     metadata
            ... )
            >>> "booking_amount" in corrected
            True
        """
        ...
    
    def can_auto_fix(
        self,
        error_type: ErrorType,
        attempt_number: int
    ) -> bool:
        """
        Determine if error can be automatically corrected.
        
        Args:
            error_type: Type of error encountered
            attempt_number: Which retry attempt (1-3)
            
        Returns:
            True if auto-correction should be attempted
            
        Example:
            >>> corrector.can_auto_fix(ErrorType.COLUMN_NOT_FOUND, 1)
            True
            >>> corrector.can_auto_fix(ErrorType.PERMISSION_DENIED, 1)
            False
        """
        ...


class ResultExporter(Protocol):
    """
    Protocol for exporting query results to files.
    
    Handles CSV and Excel exports for large result sets.
    """
    
    def export_to_csv(
        self,
        result: QueryResult,
        include_headers: bool = True
    ) -> bytes:
        """
        Export query results to CSV format.
        
        Args:
            result: QueryResult to export
            include_headers: Whether to include column names
            
        Returns:
            CSV file as bytes (ready for download)
            
        Example:
            >>> csv_data = exporter.export_to_csv(query_result)
            >>> len(csv_data) > 0
            True
        """
        ...
    
    def export_to_excel(
        self,
        result: QueryResult,
        sheet_name: str = "Query Results"
    ) -> bytes:
        """
        Export query results to Excel format.
        
        Args:
            result: QueryResult to export
            sheet_name: Name for Excel worksheet
            
        Returns:
            Excel file as bytes (ready for download)
            
        Example:
            >>> excel_data = exporter.export_to_excel(query_result)
            >>> len(excel_data) > 0
            True
        """
        ...
    
    def should_auto_export(
        self,
        row_count: int,
        threshold: int = 100000
    ) -> bool:
        """
        Determine if result should trigger auto-export.
        
        Args:
            row_count: Number of rows in result
            threshold: Export threshold (default 100K)
            
        Returns:
            True if export should be automatically triggered
            
        Example:
            >>> exporter.should_auto_export(150000)
            True
            >>> exporter.should_auto_export(5000)
            False
        """
        ...
