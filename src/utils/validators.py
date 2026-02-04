"""Input validation utilities."""
from typing import Tuple


def validate_query_input(query: str) -> Tuple[bool, str]:
    """
    Validate user query input.
    
    Args:
        query: User's natural language query
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not query or not query.strip():
        return False, "Query cannot be empty"
    
    if len(query) > 1000:
        return False, "Query is too long (max 1000 characters)"
    
    # Check for suspicious patterns (basic SQL injection prevention)
    suspicious_patterns = [
        "';", "--", "/*", "*/", "xp_", "sp_", "exec", "execute",
        "drop table", "delete from", "insert into", "update "
    ]
    
    query_lower = query.lower()
    for pattern in suspicious_patterns:
        if pattern in query_lower:
            return False, f"Query contains suspicious pattern: {pattern}"
    
    return True, ""


def validate_sql_safety(sql: str) -> Tuple[bool, str]:
    """
    Validate SQL for safety constraints.
    
    Args:
        sql: SQL query string
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not sql or not sql.strip():
        return False, "SQL is empty"
    
    sql_upper = sql.upper()
    
    # Must be SELECT only
    if not sql_upper.strip().startswith("SELECT"):
        return False, "Only SELECT statements are allowed"
    
    # Forbidden operations
    forbidden = [
        "DROP", "DELETE", "INSERT", "UPDATE", "ALTER", "CREATE",
        "TRUNCATE", "EXEC", "EXECUTE", "GRANT", "REVOKE"
    ]
    
    for keyword in forbidden:
        if f" {keyword} " in f" {sql_upper} ":
            return False, f"Forbidden SQL operation: {keyword}"
    
    return True, ""


def validate_session_id(session_id: str) -> bool:
    """
    Validate session ID format.
    
    Args:
        session_id: Session identifier
        
    Returns:
        True if valid
    """
    if not session_id or not session_id.strip():
        return False
    
    if len(session_id) > 255:
        return False
    
    # Should be alphanumeric with hyphens/underscores
    import re
    if not re.match(r'^[a-zA-Z0-9_-]+$', session_id):
        return False
    
    return True
