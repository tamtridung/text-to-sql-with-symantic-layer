"""Data formatting utilities for display."""
from typing import Any, Union
from datetime import datetime, date
import pandas as pd


def format_number(value: Union[int, float, Any]) -> str:
    """
    Format number with thousand separators.
    
    Args:
        value: Numeric value to format
        
    Returns:
        Formatted string with thousand separators
    """
    try:
        if pd.isna(value):
            return ""
        
        num = float(value)
        
        # Check if it's an integer
        if num.is_integer():
            return f"{int(num):,}"
        else:
            return f"{num:,.2f}"
    except (ValueError, TypeError):
        return str(value)


def format_currency(value: Union[int, float, Any], currency: str = "$") -> str:
    """
    Format value as currency.
    
    Args:
        value: Numeric value to format
        currency: Currency symbol (default: $)
        
    Returns:
        Formatted currency string
    """
    try:
        if pd.isna(value):
            return ""
        
        num = float(value)
        return f"{currency}{num:,.2f}"
    except (ValueError, TypeError):
        return str(value)


def format_datetime(value: Union[datetime, date, str, Any]) -> str:
    """
    Format datetime/date value in human-readable format.
    
    Args:
        value: Date/datetime value to format
        
    Returns:
        Formatted date string
    """
    try:
        if pd.isna(value):
            return ""
        
        if isinstance(value, str):
            # Try to parse string to datetime
            value = pd.to_datetime(value)
        
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(value, date):
            return value.strftime("%Y-%m-%d")
        else:
            return str(value)
    except (ValueError, TypeError):
        return str(value)
