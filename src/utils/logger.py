"""Logging configuration and utilities for audit trail."""
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional
import json

# Create logs directory if it doesn't exist
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

# Log file paths
APP_LOG_FILE = LOG_DIR / "app.log"
AUDIT_LOG_FILE = LOG_DIR / "audit.log"


class AuditLogFormatter(logging.Formatter):
    """Custom formatter for audit trail logs."""
    
    def format(self, record):
        """Format log record with structured audit information."""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
        }
        
        # Add extra audit fields if present
        if hasattr(record, "query_id"):
            log_data["query_id"] = record.query_id
        if hasattr(record, "session_id"):
            log_data["session_id"] = record.session_id
        if hasattr(record, "user_query"):
            log_data["user_query"] = record.user_query
        if hasattr(record, "generated_sql"):
            log_data["generated_sql"] = record.generated_sql
        if hasattr(record, "execution_time_ms"):
            log_data["execution_time_ms"] = record.execution_time_ms
        if hasattr(record, "row_count"):
            log_data["row_count"] = record.row_count
        if hasattr(record, "error"):
            log_data["error"] = str(record.error)
            
        return json.dumps(log_data)


def setup_logging(log_level: str = "INFO") -> None:
    """
    Configure application logging with both app and audit logs.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    # Convert string to logging level
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console handler (standard format)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    # Application log file handler (standard format)
    app_file_handler = logging.FileHandler(APP_LOG_FILE)
    app_file_handler.setLevel(numeric_level)
    app_file_handler.setFormatter(console_formatter)
    root_logger.addHandler(app_file_handler)
    
    # Audit log file handler (JSON format for audit trail)
    audit_logger = logging.getLogger("audit")
    audit_logger.setLevel(logging.INFO)
    audit_logger.propagate = False  # Don't propagate to root logger
    
    audit_file_handler = logging.FileHandler(AUDIT_LOG_FILE)
    audit_file_handler.setLevel(logging.INFO)
    audit_file_handler.setFormatter(AuditLogFormatter())
    audit_logger.addHandler(audit_file_handler)


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a specific module.
    
    Args:
        name: Logger name (typically __name__)
        
    Returns:
        Configured logger instance
    """
    return logging.getLogger(name)


def get_audit_logger() -> logging.Logger:
    """
    Get the audit logger for query tracking.
    
    Returns:
        Audit logger instance
    """
    return logging.getLogger("audit")


def log_query_execution(
    query_id: str,
    session_id: str,
    user_query: str,
    generated_sql: str,
    execution_time_ms: float,
    row_count: int,
    status: str,
    error: Optional[str] = None
) -> None:
    """
    Log query execution to audit trail.
    
    Args:
        query_id: Unique query identifier
        session_id: User session identifier
        user_query: Original natural language query
        generated_sql: Generated SQL statement
        execution_time_ms: Query execution time in milliseconds
        row_count: Number of rows returned
        status: Query status (success, error, timeout)
        error: Error message if query failed
    """
    audit_logger = get_audit_logger()
    
    extra = {
        "query_id": query_id,
        "session_id": session_id,
        "user_query": user_query,
        "generated_sql": generated_sql,
        "execution_time_ms": execution_time_ms,
        "row_count": row_count,
    }
    
    if error:
        extra["error"] = error
        audit_logger.error(f"Query execution {status}", extra=extra)
    else:
        audit_logger.info(f"Query execution {status}", extra=extra)


# Initialize logging on module import
setup_logging()
