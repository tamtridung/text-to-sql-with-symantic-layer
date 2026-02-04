"""Database connection management with connection pooling."""
import psycopg2
from psycopg2 import pool, extras
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
import threading

from ..utils.config_loader import load_database_config, load_sample_data_config, get_database_url
from ..utils.logger import get_logger

logger = get_logger(__name__)


def detect_connection_mode() -> str:
    """
    Detect whether to use sample data or database connection.
    
    Returns:
        "sample" or "database" based on configuration
    """
    try:
        db_config = load_database_config()
        db_enabled = db_config.get('enabled', False)
        
        # Convert string 'false' to boolean if needed
        if isinstance(db_enabled, str):
            db_enabled = db_enabled.lower() == 'true'
        
        if db_enabled:
            # Verify database connection is actually configured
            try:
                get_database_url()
                return "database"
            except (ValueError, KeyError):
                logger.warning("Database enabled but configuration incomplete, falling back to sample mode")
                return "sample"
        else:
            return "sample"
    except Exception as e:
        logger.warning(f"Error detecting connection mode, defaulting to sample: {e}")
        return "sample"


def is_database_available() -> bool:
    """
    Check if database connection is available and configured.
    
    Returns:
        True if database is available and enabled, False otherwise
    """
    return detect_connection_mode() == "database"


class DatabaseConnection:
    """
    Singleton database connection pool manager.
    
    Provides thread-safe connection pooling and context managers
    for database operations.
    """
    
    _instance = None
    _lock = threading.Lock()
    _pool: Optional[pool.SimpleConnectionPool] = None
    
    def __new__(cls):
        """Ensure singleton instance."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize connection pool if not already initialized."""
        if self._pool is None:
            self._initialize_pool()
    
    def _initialize_pool(self):
        """Create connection pool with configured parameters."""
        try:
            config = load_database_config()
            db_url = get_database_url()
            
            pool_size = config.get('pool_size', 5)
            max_overflow = config.get('max_overflow', 10)
            
            # Parse database URL for connection parameters
            # Format: postgresql://user:password@host:port/database
            import urllib.parse as urlparse
            parsed = urlparse.urlparse(db_url)
            
            self._pool = pool.SimpleConnectionPool(
                pool_size,
                pool_size + max_overflow,
                host=parsed.hostname,
                port=parsed.port,
                database=parsed.path[1:],  # Remove leading /
                user=parsed.username,
                password=parsed.password
            )
            
            logger.info(f"Database connection pool initialized (size: {pool_size}, max: {pool_size + max_overflow})")
            
        except Exception as e:
            logger.error(f"Failed to initialize database connection pool: {e}")
            raise
    
    @contextmanager
    def get_connection(self):
        """
        Get a database connection from the pool.
        
        Yields:
            psycopg2 connection object
            
        Usage:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM table")
        """
        conn = None
        try:
            conn = self._pool.getconn()
            yield conn
            conn.commit()
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Database operation failed: {e}")
            raise
        finally:
            if conn:
                self._pool.putconn(conn)
    
    @contextmanager
    def get_cursor(self, cursor_factory=None):
        """
        Get a database cursor from the pool.
        
        Args:
            cursor_factory: Optional cursor factory (e.g., RealDictCursor)
            
        Yields:
            psycopg2 cursor object
            
        Usage:
            with db.get_cursor() as cursor:
                cursor.execute("SELECT * FROM table")
                results = cursor.fetchall()
        """
        with self.get_connection() as conn:
            cursor = conn.cursor(cursor_factory=cursor_factory)
            try:
                yield cursor
            finally:
                cursor.close()
    
    def execute_query(
        self,
        query: str,
        params: Optional[tuple] = None,
        fetch_one: bool = False,
        fetch_all: bool = True
    ) -> Optional[List[Dict[str, Any]]]:
        """
        Execute a SELECT query and return results.
        
        Args:
            query: SQL query string
            params: Optional query parameters
            fetch_one: Return only first row
            fetch_all: Return all rows (default)
            
        Returns:
            List of dictionaries (rows) or single dictionary if fetch_one=True
        """
        with self.get_cursor(cursor_factory=extras.RealDictCursor) as cursor:
            cursor.execute(query, params)
            
            if fetch_one:
                result = cursor.fetchone()
                return dict(result) if result else None
            elif fetch_all:
                results = cursor.fetchall()
                return [dict(row) for row in results]
            else:
                return None
    
    def execute_update(
        self,
        query: str,
        params: Optional[tuple] = None
    ) -> int:
        """
        Execute an INSERT, UPDATE, or DELETE query.
        
        Args:
            query: SQL query string
            params: Optional query parameters
            
        Returns:
            Number of affected rows
        """
        with self.get_cursor() as cursor:
            cursor.execute(query, params)
            return cursor.rowcount
    
    def execute_many(
        self,
        query: str,
        params_list: List[tuple]
    ) -> int:
        """
        Execute a query with multiple parameter sets.
        
        Args:
            query: SQL query string
            params_list: List of parameter tuples
            
        Returns:
            Number of affected rows
        """
        with self.get_cursor() as cursor:
            cursor.executemany(query, params_list)
            return cursor.rowcount
    
    def test_connection(self) -> bool:
        """
        Test database connection.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            with self.get_cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                return result[0] == 1
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            return False
    
    def close_all_connections(self):
        """Close all connections in the pool."""
        if self._pool:
            self._pool.closeall()
            logger.info("All database connections closed")


# Global database connection instance
db = DatabaseConnection()
