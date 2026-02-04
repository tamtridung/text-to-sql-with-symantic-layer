"""Business terminology mapping service."""
import json
from pathlib import Path
from typing import List, Optional, Dict, Any
from ..models.metadata import BusinessTermMapping, MappingType
from ..utils.db_connection import db
from ..utils.logger import get_logger

logger = get_logger(__name__)


class TerminologyMapper:
    """
    Service for mapping business terms to database schema elements.
    
    Handles exact lookups and complex value mappings.
    """
    
    def __init__(self):
        """Initialize terminology mapper."""
        self._cache: Dict[str, BusinessTermMapping] = {}
        self._load_cache()
    
    def _load_cache(self):
        """Load terminology mappings from database into cache."""
        query = """
        SELECT 
            term_alias,
            mapping_type,
            table_name,
            column_name,
            sql_expression,
            value_mapping,
            description,
            priority
        FROM business_term_mappings
        WHERE is_active = true
        ORDER BY priority DESC, term_alias
        """
        
        try:
            rows = db.execute_query(query)
            
            for row in rows:
                mapping = BusinessTermMapping(
                    term_alias=row['term_alias'],
                    mapping_type=MappingType(row['mapping_type']),
                    table_name=row['table_name'],
                    column_name=row['column_name'],
                    sql_expression=row['sql_expression'],
                    value_mapping=row['value_mapping'],
                    description=row['description'],
                    priority=row['priority']
                )
                self._cache[row['term_alias'].lower()] = mapping
            
            logger.info(f"Loaded {len(self._cache)} business term mappings into cache")
            
        except Exception as e:
            logger.error(f"Failed to load terminology mappings: {e}")
    
    def lookup_term(self, term: str) -> Optional[BusinessTermMapping]:
        """
        Look up exact business term mapping.
        
        Args:
            term: Business term to look up
            
        Returns:
            BusinessTermMapping or None if not found
        """
        mapping = self._cache.get(term.lower())
        
        if mapping:
            logger.debug(f"Found mapping for term: {term} -> {mapping.mapping_type.value}")
        else:
            logger.debug(f"No mapping found for term: {term}")
        
        return mapping
    
    def lookup_multiple(self, terms: List[str]) -> Dict[str, BusinessTermMapping]:
        """
        Look up multiple business terms at once.
        
        Args:
            terms: List of business terms
            
        Returns:
            Dictionary mapping terms to their BusinessTermMapping objects
        """
        results = {}
        
        for term in terms:
            mapping = self.lookup_term(term)
            if mapping:
                results[term] = mapping
        
        logger.info(f"Looked up {len(terms)} terms, found {len(results)} mappings")
        return results
    
    def map_value(self, term: str, context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        Map business term to SQL expression or value.
        
        Args:
            term: Business term to map
            context: Optional context for dynamic mapping
            
        Returns:
            SQL expression/value or None if term not found
        """
        mapping = self.lookup_term(term)
        
        if not mapping:
            return None
        
        return mapping.get_sql_fragment(context)
    
    def parse_time_period(self, period_str: str) -> Optional[str]:
        """
        Parse time period string and return SQL expression.
        
        Args:
            period_str: Time period string (e.g., "Q4 2024", "last quarter", "YTD")
            
        Returns:
            SQL WHERE clause for the time period or None
        """
        # Try exact lookup first
        mapping = self.lookup_term(period_str)
        if mapping and mapping.mapping_type == MappingType.TIME_PERIOD:
            return mapping.sql_expression
        
        # Parse common patterns
        period_lower = period_str.lower()
        
        # Quarter patterns: Q1, Q2, Q3, Q4
        if period_lower.startswith('q') and len(period_lower) >= 2:
            quarter = period_lower[1]
            if quarter in '1234':
                # Check if year is specified
                if len(period_lower) > 2:
                    # Extract year
                    import re
                    year_match = re.search(r'(\d{4})', period_str)
                    if year_match:
                        year = year_match.group(1)
                        return f"EXTRACT(QUARTER FROM {{date_column}}) = {quarter} AND EXTRACT(YEAR FROM {{date_column}}) = {year}"
                # Just quarter without year
                return f"EXTRACT(QUARTER FROM {{date_column}}) = {quarter}"
        
        # Year patterns: 2024, 2023, etc.
        import re
        year_match = re.match(r'^(\d{4})$', period_str)
        if year_match:
            year = year_match.group(1)
            return f"EXTRACT(YEAR FROM {{date_column}}) = {year}"
        
        logger.warning(f"Could not parse time period: {period_str}")
        return None
    
    def get_metrics(self) -> List[BusinessTermMapping]:
        """
        Get all metric mappings.
        
        Returns:
            List of metric BusinessTermMapping objects
        """
        return [
            mapping for mapping in self._cache.values()
            if mapping.mapping_type == MappingType.METRIC
        ]
    
    def get_filters(self) -> List[BusinessTermMapping]:
        """
        Get all filter mappings.
        
        Returns:
            List of filter BusinessTermMapping objects
        """
        return [
            mapping for mapping in self._cache.values()
            if mapping.mapping_type == MappingType.FILTER
        ]
    
    def reload_mappings(self):
        """Reload mappings from database (clears cache and reloads)."""
        self._cache.clear()
        self._load_cache()
        logger.info("Terminology mappings reloaded")


# Global terminology mapper instance
terminology_mapper = TerminologyMapper()
