"""Simple Text-to-SQL converter using LLM."""
from typing import Optional, Tuple
from pathlib import Path
import os

from ..utils.logger import get_logger

logger = get_logger(__name__)


class TextToSQLConverter:
    """Convert natural language queries to SQL using LLM."""
    
    def __init__(self, schema_info: Optional[dict] = None):
        """
        Initialize converter with schema information.
        
        Args:
            schema_info: Dictionary with table schemas
        """
        self.schema_info = schema_info or self._get_default_schema()
        self.llm = None
        self._initialize_llm()
    
    def _get_default_schema(self) -> dict:
        """Get default e-commerce schema information."""
        return {
            "regions": {
                "columns": ["id", "name", "country"],
                "description": "Geographic regions for customer segmentation"
            },
            "customers": {
                "columns": ["id", "name", "email", "region_id", "created_at"],
                "description": "Customer accounts and profiles"
            },
            "products": {
                "columns": ["id", "name", "category", "price", "stock_quantity"],
                "description": "Product catalog"
            },
            "orders": {
                "columns": ["id", "customer_id", "order_date", "status", "total_amount"],
                "description": "Customer purchase orders"
            },
            "transactions": {
                "columns": ["id", "order_id", "product_id", "quantity", "unit_price", "subtotal"],
                "description": "Line items within orders"
            }
        }
    
    def _initialize_llm(self):
        """Initialize LLM client (OpenAI or Anthropic)."""
        try:
            # Try OpenAI first
            openai_key = os.getenv("OPENAI_API_KEY")
            if openai_key:
                from langchain_openai import ChatOpenAI
                self.llm = ChatOpenAI(
                    model="gpt-4o-mini",
                    temperature=0,
                    api_key=openai_key
                )
                logger.info("Initialized OpenAI LLM")
                return
            
            # Try Anthropic
            anthropic_key = os.getenv("ANTHROPIC_API_KEY")
            if anthropic_key:
                from langchain_anthropic import ChatAnthropic
                self.llm = ChatAnthropic(
                    model="claude-3-5-sonnet-20241022",
                    temperature=0,
                    api_key=anthropic_key
                )
                logger.info("Initialized Anthropic LLM")
                return
            
            logger.warning("No LLM API key found in environment")
            
        except ImportError as e:
            logger.warning(f"LLM library not available: {e}")
        except Exception as e:
            logger.error(f"Failed to initialize LLM: {e}")
    
    def _build_schema_context(self) -> str:
        """Build schema context for LLM prompt."""
        schema_text = "Available tables and columns:\n\n"
        
        for table, info in self.schema_info.items():
            schema_text += f"Table: {table}\n"
            schema_text += f"Description: {info['description']}\n"
            schema_text += f"Columns: {', '.join(info['columns'])}\n\n"
        
        return schema_text
    
    def convert(self, natural_language_query: str) -> Tuple[Optional[str], Optional[str]]:
        """
        Convert natural language query to SQL.
        
        Args:
            natural_language_query: User's question in natural language
            
        Returns:
            Tuple of (sql_query, error_message)
            If successful, returns (sql, None)
            If failed, returns (None, error_message)
        """
        if not self.llm:
            return None, "LLM not initialized. Please set OPENAI_API_KEY or ANTHROPIC_API_KEY environment variable."
        
        try:
            # Build prompt
            schema_context = self._build_schema_context()
            
            prompt = f"""You are a SQL expert. Convert the following natural language query to a DuckDB SQL query.

{schema_context}

Important notes:
- Use DuckDB SQL syntax (PostgreSQL compatible)
- Only generate SELECT queries
- Use proper JOINs when querying multiple tables
- Include appropriate WHERE, GROUP BY, ORDER BY clauses as needed
- Return ONLY the SQL query, no explanations

Natural language query: {natural_language_query}

SQL Query:"""
            
            # Call LLM
            response = self.llm.invoke(prompt)
            sql = response.content.strip()
            
            # Clean up SQL (remove markdown code blocks if present)
            if sql.startswith("```sql"):
                sql = sql[6:]
            if sql.startswith("```"):
                sql = sql[3:]
            if sql.endswith("```"):
                sql = sql[:-3]
            sql = sql.strip()
            
            # Validate it starts with SELECT
            if not sql.upper().startswith("SELECT"):
                return None, f"Generated query is not a SELECT statement: {sql[:100]}"
            
            logger.info(f"Converted query: {natural_language_query[:50]}... -> {sql[:100]}...")
            return sql, None
            
        except Exception as e:
            logger.error(f"Failed to convert query: {e}", exc_info=True)
            return None, f"LLM conversion failed: {str(e)}"
    
    def is_available(self) -> bool:
        """Check if LLM is available for conversion."""
        return self.llm is not None
