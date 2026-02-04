"""Suggestion generator for follow-up queries."""
from typing import List, Optional
import pandas as pd


def generate_suggestions(
    query: str,
    results_df: Optional[pd.DataFrame] = None
) -> List[str]:
    """
    Generate follow-up query suggestions based on current query and results.
    
    Args:
        query: Original query string
        results_df: Query results DataFrame
        
    Returns:
        List of suggested follow-up queries
    """
    suggestions = []
    
    # Basic template-based suggestions
    if results_df is not None and not results_df.empty:
        # Check if results have common columns for suggestions
        columns = results_df.columns.tolist()
        
        # Suggest grouping if not already grouped
        if 'category' in [col.lower() for col in columns]:
            suggestions.append("Break down by category")
        
        if 'region' in [col.lower() for col in columns]:
            suggestions.append("Show results by region")
        
        # Suggest time-based analysis if date columns present
        date_like_cols = [col for col in columns if any(
            word in col.lower() for word in ['date', 'time', 'month', 'year']
        )]
        if date_like_cols:
            suggestions.append("Show trends over time")
        
        # Suggest top N if results are numerous
        if len(results_df) > 10:
            suggestions.append("Show only top 10 results")
    
    # Default suggestions if none generated
    if not suggestions:
        suggestions = [
            "Show me more details",
            "Compare to previous period",
            "Break down by category",
        ]
    
    return suggestions[:5]  # Return max 5 suggestions
