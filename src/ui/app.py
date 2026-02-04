"""
Text-to-SQL Streamlit Application

Main entry point for the Streamlit UI that provides natural language querying
of sample e-commerce data.
"""
import streamlit as st
import sys
from pathlib import Path
import time
import dotenv
dotenv.load_dotenv()

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.ui.utils.session_state import init_session_state
from src.ui.components.sidebar import render_sidebar
from src.ui.components.query_input import render_query_input
from src.ui.components.sql_display import render_sql_display
from src.ui.components.results_table import render_results_table
from src.ui.components.suggestions import render_suggestions
from src.ui.components.history import render_history
from src.services.sample_data.duckdb_adapter import DuckDBAdapter
from src.services.sample_data.loader import load_dataset_config
from src.services.text_to_sql import TextToSQLConverter


# Page configuration
st.set_page_config(
    page_title="Text-to-SQL Demo",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
init_session_state()


@st.cache_resource
def get_text_to_sql_converter() -> TextToSQLConverter:
    """
    Get or create Text-to-SQL converter with caching.
    
    Returns:
        Initialized TextToSQLConverter
    """
    return TextToSQLConverter()


@st.cache_resource
def get_duckdb_adapter(dataset_path: str) -> DuckDBAdapter:
    """
    Get or create DuckDB adapter with caching.
    
    Args:
        dataset_path: Path to dataset directory
        
    Returns:
        Initialized DuckDBAdapter
    """
    adapter = DuckDBAdapter(Path(dataset_path))
    adapter.connect()
    adapter.load_parquet_tables()
    return adapter


def execute_sql_query(sql: str) -> tuple:
    """
    Execute SQL query against DuckDB and return results.
    
    Args:
        sql: SQL query string
        
    Returns:
        Tuple of (results DataFrame, execution_time_ms, error)
    """
    try:
        adapter = st.session_state.duckdb_adapter
        
        if adapter is None:
            return None, None, "Database adapter not initialized"
        
        start_time = time.time()
        results = adapter.execute_query(sql, timeout=30)
        execution_time = int((time.time() - start_time) * 1000)
        
        return results, execution_time, None
        
    except Exception as e:
        return None, None, str(e)


def main():
    """Main application logic."""
    
    # Render sidebar
    render_sidebar()
    
    # Main content area
    st.title("🔍 Text-to-SQL Demo Application")
    st.markdown("Ask questions about your e-commerce data in natural language!")
    
    # Initialize DuckDB adapter if not already done
    if st.session_state.duckdb_adapter is None:
        try:
            dataset_path = f"data/{st.session_state.active_dataset}"
            
            with st.spinner("Loading sample dataset..."):
                # Load dataset config to verify it exists
                config = load_dataset_config(Path(dataset_path))
                st.success(
                    f"✅ Loaded dataset: **{config.name}** "
                    f"({sum(config.record_counts.values()):,} records across {len(config.record_counts)} tables)"
                )
                
                # Initialize DuckDB adapter
                st.session_state.duckdb_adapter = get_duckdb_adapter(dataset_path)
                
        except FileNotFoundError as e:
            st.error(f"❌ Dataset not found: {e}")
            st.info("💡 Run `python scripts/generate_sample_data.py` to generate sample data")
            return
        except Exception as e:
            st.error(f"❌ Failed to initialize database: {e}")
            return
    
    # Display dataset info
    st.markdown("---")
    
    # Query input section
    query = render_query_input(
        placeholder="e.g., What are the top 5 products by revenue?",
        examples=[
            "Show me total revenue by region",
            "What are the top 5 products by sales?",
            "Which customers have placed the most orders?",
            "Show me monthly order trends",
            "What is the average order value by customer region?",
        ]
    )
    
    # Process query submission
    if query:
        st.markdown("---")
        st.subheader("🤖 Processing Your Query...")
        
        # Check if it's a direct SQL query or natural language
        if query.upper().strip().startswith("SELECT"):
            # Direct SQL query
            sql = query
            st.info("💡 Executing direct SQL query")
        else:
            # Natural language - convert to SQL using LLM
            st.info("🔄 Converting natural language to SQL...")
            
            # Get Text-to-SQL converter
            converter = get_text_to_sql_converter()
            
            if not converter.is_available():
                st.warning(
                    "⚠️ Natural language to SQL translation requires an LLM API key.\n\n"
                    "Please set one of these environment variables:\n"
                    "- `OPENAI_API_KEY` for OpenAI GPT-4\n"
                    "- `ANTHROPIC_API_KEY` for Claude\n\n"
                    "Alternatively, you can enter a SQL query directly (starting with SELECT)."
                )
                
                # Provide example SQL
                st.code(
                    """-- Try this example SQL query:
SELECT 
    r.name as region,
    COUNT(DISTINCT o.id) as total_orders,
    SUM(o.total_amount) as total_revenue,
    AVG(o.total_amount) as avg_order_value
FROM orders o
JOIN customers c ON o.customer_id = c.id
JOIN regions r ON c.region_id = r.id
GROUP BY r.name
ORDER BY total_revenue DESC""",
                    language="sql"
                )
                return
            
            # Convert natural language to SQL
            with st.spinner("Generating SQL from your question..."):
                sql, error = converter.convert(query)
            
            if error:
                st.error(f"❌ Failed to convert query: {error}")
                return
            
            st.success("✅ SQL generated successfully!")
            
            # Show the generated SQL
            with st.expander("📝 Generated SQL", expanded=True):
                st.code(sql, language="sql", line_numbers=True)
        
        # Execute SQL
        with st.spinner("Executing query..."):
            results, exec_time, error = execute_sql_query(sql)
        
        if error:
            st.error(f"❌ Query failed: {error}")
            st.session_state.last_error = error
        else:
            # Store results
            st.session_state.last_query = query
            st.session_state.last_sql = sql
            st.session_state.last_results = results
            st.session_state.execution_time_ms = exec_time
            st.session_state.last_error = None
            
            # Add to conversation history
            st.session_state.conversation_history.append({
                'query': query,
                'sql': sql,
                'timestamp': time.time(),
            })
            
            st.success(f"✅ Query executed successfully in {exec_time}ms!")
    
    # Display results section
    if st.session_state.last_results is not None:
        st.markdown("---")
        
        # Show SQL
        render_sql_display(
            st.session_state.last_sql,
            st.session_state.execution_time_ms,
            show_by_default=st.session_state.show_sql_by_default
        )
        
        # Show results table
        render_results_table(
            st.session_state.last_results,
            rows_per_page=st.session_state.rows_per_page
        )
        
        # Show suggestions
        render_suggestions()
    
    # Show conversation history
    if st.session_state.conversation_history:
        st.markdown("---")
        render_history(st.session_state.conversation_history)
    
    # Footer
    st.markdown("---")
    st.caption("Built with Streamlit • Powered by DuckDB and Parquet")


if __name__ == "__main__":
    main()
