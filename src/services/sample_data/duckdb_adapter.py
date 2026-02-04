"""DuckDB adapter for querying Parquet-based sample data."""
from pathlib import Path
from typing import Dict, List, Optional, Any
import pandas as pd
import duckdb
from contextlib import contextmanager

from ...utils.logger import get_logger

logger = get_logger(__name__)


class DuckDBAdapter:
    """Adapter for querying sample data stored in Parquet files using DuckDB."""
    
    def __init__(self, dataset_path: Path, memory_limit: str = "1GB", threads: int = 4):
        """
        Initialize DuckDB adapter with sample dataset.
        
        Args:
            dataset_path: Path to directory containing Parquet files
            memory_limit: DuckDB memory limit (e.g., "1GB", "512MB")
            threads: Number of threads for query execution
        """
        self.dataset_path = Path(dataset_path) if not isinstance(dataset_path, Path) else dataset_path
        self.memory_limit = memory_limit
        self.threads = threads
        self._connection: Optional[duckdb.DuckDBPyConnection] = None
        self.tables_loaded: List[str] = []
        
        if not self.dataset_path.exists():
            raise FileNotFoundError(f"Dataset path does not exist: {dataset_path}")
        
        logger.info(f"Initialized DuckDB adapter for dataset: {self.dataset_path}")
    
    def connect(self):
        """Establish DuckDB connection and configure settings."""
        if self._connection is not None:
            logger.warning("DuckDB connection already exists, closing and reconnecting")
            self.close()
        
        # Create in-memory DuckDB connection
        self._connection = duckdb.connect(database=':memory:')
        
        # Configure DuckDB settings
        self._connection.execute(f"SET memory_limit='{self.memory_limit}'")
        self._connection.execute(f"SET threads TO {self.threads}")
        self._connection.execute("SET enable_object_cache=true")
        
        logger.info(f"DuckDB connection established (memory: {self.memory_limit}, threads: {self.threads})")
    
    def load_parquet_tables(self) -> List[str]:
        """
        Load all Parquet files from dataset directory as DuckDB tables.
        
        Returns:
            List of table names loaded
        """
        if self._connection is None:
            self.connect()
        
        # Expected tables
        table_names = ['regions', 'customers', 'products', 'orders', 'transactions']
        loaded = []
        
        for table_name in table_names:
            parquet_file = self.dataset_path / f"{table_name}.parquet"
            
            if not parquet_file.exists():
                logger.warning(f"Parquet file not found: {parquet_file}")
                continue
            
            try:
                # Create table from Parquet file
                # DuckDB can directly query Parquet files or load them into memory
                sql = f"""
                CREATE OR REPLACE TABLE {table_name} AS 
                SELECT * FROM read_parquet('{parquet_file}')
                """
                self._connection.execute(sql)
                loaded.append(table_name)
                
                # Get row count
                row_count = self._connection.execute(
                    f"SELECT COUNT(*) FROM {table_name}"
                ).fetchone()[0]
                
                logger.info(f"✓ Loaded {table_name} ({row_count} rows)")
                
            except Exception as e:
                logger.error(f"Failed to load {table_name}: {e}")
                raise
        
        self.tables_loaded = loaded
        logger.info(f"Successfully loaded {len(loaded)} tables: {', '.join(loaded)}")
        return loaded
    
    def execute_query(
        self,
        sql: str,
        timeout: int = 30,
        max_rows: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Execute SQL query and return results as DataFrame.
        
        Args:
            sql: SQL query string
            timeout: Query timeout in seconds
            max_rows: Maximum number of rows to return (None for all)
            
        Returns:
            pandas DataFrame with query results
            
        Raises:
            RuntimeError: If connection not established or tables not loaded
            duckdb.Error: For SQL errors, timeouts, etc.
        """
        if self._connection is None:
            raise RuntimeError("DuckDB connection not established. Call connect() first.")
        
        if not self.tables_loaded:
            raise RuntimeError("No tables loaded. Call load_parquet_tables() first.")
        
        try:
            # Set query timeout (DuckDB uses milliseconds)
            self._connection.execute(f"SET query_timeout={timeout * 1000}")
            
            # Execute query
            logger.debug(f"Executing query: {sql[:100]}...")
            result = self._connection.execute(sql)
            
            # Fetch results as DataFrame
            df = result.df()
            
            # Limit rows if specified
            if max_rows is not None and len(df) > max_rows:
                logger.warning(f"Query returned {len(df)} rows, limiting to {max_rows}")
                df = df.head(max_rows)
            
            logger.info(f"Query returned {len(df)} rows, {len(df.columns)} columns")
            return df
            
        except duckdb.CatalogException as e:
            logger.error(f"Table or column not found: {e}")
            raise ValueError(f"Invalid table or column in query: {e}")
        
        except duckdb.ParserException as e:
            logger.error(f"SQL syntax error: {e}")
            raise ValueError(f"SQL syntax error: {e}")
        
        except duckdb.Error as e:
            error_msg = str(e).lower()
            if 'timeout' in error_msg or 'interrupted' in error_msg:
                logger.error(f"Query timeout after {timeout}s")
                raise TimeoutError(f"Query exceeded timeout of {timeout}s")
            else:
                logger.error(f"DuckDB error: {e}")
                raise
        
        except Exception as e:
            logger.error(f"Unexpected error executing query: {e}", exc_info=True)
            raise
    
    def get_table_schema(self, table_name: str) -> Dict[str, str]:
        """
        Get column names and types for a table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            Dictionary mapping column names to data types
        """
        if self._connection is None:
            raise RuntimeError("DuckDB connection not established. Call connect() first.")
        
        try:
            # Query information_schema (DuckDB supports this)
            sql = f"""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = '{table_name}'
            ORDER BY ordinal_position
            """
            result = self._connection.execute(sql).fetchall()
            
            schema = {row[0]: row[1] for row in result}
            logger.debug(f"Schema for {table_name}: {schema}")
            return schema
            
        except Exception as e:
            logger.error(f"Failed to get schema for {table_name}: {e}")
            raise
    
    def list_tables(self) -> List[str]:
        """
        List all tables in the DuckDB database.
        
        Returns:
            List of table names
        """
        if self._connection is None:
            raise RuntimeError("DuckDB connection not established. Call connect() first.")
        
        try:
            sql = """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'main'
            ORDER BY table_name
            """
            result = self._connection.execute(sql).fetchall()
            tables = [row[0] for row in result]
            logger.debug(f"Available tables: {tables}")
            return tables
            
        except Exception as e:
            logger.error(f"Failed to list tables: {e}")
            raise
    
    def validate_schema(self, expected_tables: Optional[List[str]] = None) -> List[str]:
        """
        Validate that all expected tables exist with correct schema.
        
        Args:
            expected_tables: List of expected table names (default: standard 5 tables)
            
        Returns:
            List of validation errors (empty if all valid)
        """
        if expected_tables is None:
            expected_tables = ['regions', 'customers', 'products', 'orders', 'transactions']
        
        errors = []
        actual_tables = set(self.list_tables())
        expected_set = set(expected_tables)
        
        # Check for missing tables
        missing = expected_set - actual_tables
        if missing:
            errors.append(f"Missing tables: {', '.join(missing)}")
        
        # Check for unexpected tables
        extra = actual_tables - expected_set
        if extra:
            errors.append(f"Unexpected tables: {', '.join(extra)}")
        
        # Validate each expected table has columns
        for table in expected_set & actual_tables:
            schema = self.get_table_schema(table)
            if not schema:
                errors.append(f"Table {table} has no columns")
        
        if errors:
            logger.warning(f"Schema validation found {len(errors)} issues")
        else:
            logger.info("Schema validation passed")
        
        return errors
    
    def close(self):
        """Close DuckDB connection."""
        if self._connection is not None:
            self._connection.close()
            self._connection = None
            self.tables_loaded = []
            logger.info("DuckDB connection closed")
    
    def __enter__(self):
        """Context manager entry."""
        if self._connection is None:
            self.connect()
            self.load_parquet_tables()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
    
    def __del__(self):
        """Cleanup on deletion."""
        self.close()
