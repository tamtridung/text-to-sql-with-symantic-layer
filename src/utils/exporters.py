"""Export utilities for query results."""
import pandas as pd
from pathlib import Path
from typing import Optional
from uuid import UUID
from datetime import datetime

from ..utils.logger import get_logger

logger = get_logger(__name__)


class ResultExporter:
    """Export query results to various formats."""
    
    def __init__(self, export_dir: str = "exports"):
        """
        Initialize exporter.
        
        Args:
            export_dir: Directory to save exported files
        """
        self.export_dir = Path(export_dir)
        self.export_dir.mkdir(exist_ok=True)
    
    def export_to_csv(
        self,
        df: pd.DataFrame,
        query_id: UUID,
        filename: Optional[str] = None
    ) -> str:
        """
        Export DataFrame to CSV file.
        
        Args:
            df: DataFrame to export
            query_id: Query identifier
            filename: Optional custom filename
            
        Returns:
            Path to exported file
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"query_{query_id}_{timestamp}.csv"
        
        filepath = self.export_dir / filename
        
        try:
            df.to_csv(filepath, index=False)
            logger.info(f"Exported {len(df)} rows to CSV: {filepath}")
            return str(filepath)
        except Exception as e:
            logger.error(f"Failed to export to CSV: {e}")
            raise
    
    def export_to_excel(
        self,
        df: pd.DataFrame,
        query_id: UUID,
        filename: Optional[str] = None,
        sheet_name: str = "Results"
    ) -> str:
        """
        Export DataFrame to Excel file.
        
        Args:
            df: DataFrame to export
            query_id: Query identifier
            filename: Optional custom filename
            sheet_name: Excel sheet name
            
        Returns:
            Path to exported file
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"query_{query_id}_{timestamp}.xlsx"
        
        filepath = self.export_dir / filename
        
        try:
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            logger.info(f"Exported {len(df)} rows to Excel: {filepath}")
            return str(filepath)
        except Exception as e:
            logger.error(f"Failed to export to Excel: {e}")
            raise
    
    def export_to_json(
        self,
        df: pd.DataFrame,
        query_id: UUID,
        filename: Optional[str] = None,
        orient: str = "records"
    ) -> str:
        """
        Export DataFrame to JSON file.
        
        Args:
            df: DataFrame to export
            query_id: Query identifier
            filename: Optional custom filename
            orient: JSON orientation (records, split, index, etc.)
            
        Returns:
            Path to exported file
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"query_{query_id}_{timestamp}.json"
        
        filepath = self.export_dir / filename
        
        try:
            df.to_json(filepath, orient=orient, indent=2)
            logger.info(f"Exported {len(df)} rows to JSON: {filepath}")
            return str(filepath)
        except Exception as e:
            logger.error(f"Failed to export to JSON: {e}")
            raise


# Global exporter instance
result_exporter = ResultExporter()
