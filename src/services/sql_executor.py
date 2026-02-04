"""SQL execution service with validation and timeout handling."""
import time
import signal
import sqlparse
from typing import Optional, Tuple
from uuid import UUID
import pandas as pd

from ..models.result import QueryResult, ResultStatus, ErrorDetail
from ..utils.db_connection import db
from ..utils.logger import get_logger, log_query_execution
from ..utils.config_loader import get_query_timeout, get_max_result_rows

logger = get_logger(__name__)


class TimeoutError(Exception):
    """Exception raised when query execution times out."""
    pass


class SQLExecutor:
    """
    Service for executing SQL queries with validation and safety checks.
    
    Ensures only SELECT queries are executed and enforces timeouts.
    """
    
    def __init__(self):
        """Initialize SQL executor."""
        self.timeout = get_query_timeout()
        self.max_rows = get_max_result_rows()
    
    def validate_syntax(self, sql: str) -> Tuple[bool, Optional[str]]:
        """
        Validate SQL syntax and safety constraints.
        
        Args:
            sql: SQL query string
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not sql or not sql.strip():
            return False, "SQL query is empty"
        
        # Parse SQL
        try:
            parsed = sqlparse.parse(sql)
            if not parsed:
                return False, "Failed to parse SQL"
            
            # Check if it's a SELECT statement
            for statement in parsed:
                # Get the first token that's not whitespace
                first_token = statement.token_first(skip_ws=True, skip_cm=True)
                if first_token is None:
                    return False, "Empty SQL statement"
                
                # Check if it's a SELECT
                if first_token.ttype is not sqlparse.tokens.Keyword.DML or \
                   first_token.value.upper() != 'SELECT':
                    return False, f"Only SELECT queries are allowed, got: {first_token.value}"
            
            return True, None
            
        except Exception as e:
            return False, f"SQL parsing error: {str(e)}"
    
    def execute_query(
        self,
        query_id: UUID,
        session_id: str,
        sql: str,
        user_query: str,
        timeout: Optional[int] = None
    ) -> QueryResult:
        """
        Execute SQL query with timeout and result handling.
        
        Args:
            query_id: Unique query identifier
            session_id: User session identifier
            sql: SQL query to execute
            user_query: Original natural language query
            timeout: Optional custom timeout (seconds)
            
        Returns:
            QueryResult object with execution results or error
        """
        start_time = time.time()
        timeout = timeout or self.timeout
        
        # Validate SQL
        is_valid, error_msg = self.validate_syntax(sql)
        if not is_valid:
            return self._create_error_result(
                query_id, session_id, user_query, sql,
                error_msg, "validation_error", 0
            )
        
        try:
            # Execute query with timeout
            with db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Set statement timeout
                cursor.execute(f"SET statement_timeout = {timeout * 1000}")  # Convert to ms
                
                # Execute the actual query
                cursor.execute(sql)
                
                # Fetch results
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                rows = cursor.fetchall()
                
                # Create DataFrame
                df = pd.DataFrame(rows, columns=columns)
                
                cursor.close()
            
            execution_time = (time.time() - start_time) * 1000  # Convert to ms
            row_count = len(df)
            
            # Create result
            result = QueryResult(
                query_id=query_id,
                status=ResultStatus.SUCCESS,
                row_count=row_count,
                execution_time_ms=execution_time,
                result_data=df,
                columns=columns
            )
            
            # Log successful execution
            log_query_execution(
                query_id=str(query_id),
                session_id=session_id,
                user_query=user_query,
                generated_sql=sql,
                execution_time_ms=execution_time,
                row_count=row_count,
                status="success"
            )
            
            logger.info(f"Query executed successfully: {row_count} rows in {execution_time:.2f}ms")
            return result
            
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            error_str = str(e)
            
            # Determine error type
            if "timeout" in error_str.lower() or "statement timeout" in error_str.lower():
                status = "timeout"
                error_type = "query_timeout"
            else:
                status = "error"
                error_type = self._classify_error(error_str)
            
            return self._create_error_result(
                query_id, session_id, user_query, sql,
                error_str, error_type, execution_time
            )
    
    def check_row_count(self, sql: str) -> Optional[int]:
        """
        Estimate number of rows that will be returned.
        
        Args:
            sql: SQL query
            
        Returns:
            Estimated row count or None if estimation fails
        """
        try:
            # Use EXPLAIN to get estimated row count
            with db.get_cursor() as cursor:
                cursor.execute(f"EXPLAIN {sql}")
                explain_output = cursor.fetchall()
                
                # Parse EXPLAIN output for row estimate
                # This is a simplified version
                for row in explain_output:
                    if "rows=" in str(row):
                        import re
                        match = re.search(r'rows=(\d+)', str(row))
                        if match:
                            return int(match.group(1))
                
                return None
                
        except Exception as e:
            logger.warning(f"Failed to estimate row count: {e}")
            return None
    
    def _classify_error(self, error_message: str) -> str:
        """
        Classify SQL error type.
        
        Args:
            error_message: Error message from database
            
        Returns:
            Error type category
        """
        error_lower = error_message.lower()
        
        if "column" in error_lower and ("does not exist" in error_lower or "not found" in error_lower):
            return "column_not_found"
        elif "table" in error_lower and ("does not exist" in error_lower or "not found" in error_lower):
            return "table_not_found"
        elif "syntax error" in error_lower:
            return "syntax_error"
        elif "type" in error_lower and "mismatch" in error_lower:
            return "type_mismatch"
        elif "ambiguous" in error_lower:
            return "ambiguous_column"
        elif "permission" in error_lower or "access denied" in error_lower:
            return "permission_error"
        else:
            return "unknown_error"
    
    def _create_error_result(
        self,
        query_id: UUID,
        session_id: str,
        user_query: str,
        sql: str,
        error_message: str,
        error_type: str,
        execution_time: float
    ) -> QueryResult:
        """Create error QueryResult."""
        # Log error
        log_query_execution(
            query_id=str(query_id),
            session_id=session_id,
            user_query=user_query,
            generated_sql=sql,
            execution_time_ms=execution_time,
            row_count=0,
            status="error",
            error=error_message
        )
        
        # Create user-friendly error message
        friendly_message = self._make_friendly_error(error_type, error_message)
        
        logger.error(f"Query execution failed ({error_type}): {error_message}")
        
        return QueryResult(
            query_id=query_id,
            status=ResultStatus.ERROR if error_type != "query_timeout" else ResultStatus.TIMEOUT,
            execution_time_ms=execution_time,
            error_message=friendly_message,
            metadata={
                "error_type": error_type,
                "raw_error": error_message
            }
        )
    
    def _make_friendly_error(self, error_type: str, raw_error: str) -> str:
        """Convert technical error to user-friendly message."""
        friendly_messages = {
            "column_not_found": "I couldn't find one of the columns in the database. Let me try a different approach.",
            "table_not_found": "I couldn't find the requested table in the database.",
            "syntax_error": "There was a syntax error in the generated SQL. I'll try to fix it.",
            "type_mismatch": "There was a data type mismatch in the query. I'll correct it.",
            "query_timeout": f"The query took too long to execute (over {self.timeout} seconds). Try narrowing your search.",
            "validation_error": "The query didn't pass safety validation.",
            "permission_error": "You don't have permission to access the requested data.",
            "unknown_error": "An unexpected error occurred while executing the query."
        }
        
        return friendly_messages.get(error_type, f"Error: {raw_error}")


# Global SQL executor instance
sql_executor = SQLExecutor()
