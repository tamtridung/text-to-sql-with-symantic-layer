"""Metadata search service using PostgreSQL pg_trgm for fuzzy matching."""
from typing import List, Optional, Dict, Any
from ..models.metadata import MetadataEntry, TableSchema, ColumnMatch
from ..utils.db_connection import db
from ..utils.logger import get_logger
from ..utils.config_loader import load_database_config

logger = get_logger(__name__)


class MetadataSearch:
    """
    Service for searching database metadata using fuzzy matching.
    
    Uses PostgreSQL pg_trgm extension for similarity-based searches.
    """
    
    def __init__(self):
        """Initialize metadata search service."""
        self.config = load_database_config()
        self.fuzzy_threshold = self.config.get('fuzzy_match_threshold', 0.6)
    
    def search_terms(self, query_terms: List[str]) -> List[MetadataEntry]:
        """
        Search for metadata entries matching any of the given terms.
        
        Args:
            query_terms: List of search terms
            
        Returns:
            List of matching MetadataEntry objects
        """
        if not query_terms:
            return []
        
        results = []
        
        for term in query_terms:
            # Search in column names, table names, and business aliases
            matches = self.fuzzy_match_column(term, self.fuzzy_threshold)
            results.extend([match.metadata_entry for match in matches])
        
        # Remove duplicates while preserving order
        seen = set()
        unique_results = []
        for entry in results:
            key = (entry.table_name, entry.column_name)
            if key not in seen:
                seen.add(key)
                unique_results.append(entry)
        
        return unique_results
    
    def fuzzy_match_column(
        self,
        term: str,
        threshold: float = 0.6
    ) -> List[ColumnMatch]:
        """
        Find columns matching the term using fuzzy search.
        
        Args:
            term: Search term
            threshold: Minimum similarity score (0.0 to 1.0)
            
        Returns:
            List of ColumnMatch objects sorted by similarity
        """
        query = """
        SELECT 
            table_name,
            column_name,
            data_type,
            description,
            business_aliases,
            is_searchable,
            created_at,
            updated_at,
            GREATEST(
                similarity(column_name, %s),
                similarity(table_name, %s),
                COALESCE((
                    SELECT MAX(similarity(alias, %s))
                    FROM unnest(business_aliases) AS alias
                ), 0)
            ) as similarity_score,
            CASE
                WHEN column_name = %s THEN 'exact_column'
                WHEN table_name = %s THEN 'exact_table'
                WHEN %s = ANY(business_aliases) THEN 'exact_alias'
                WHEN column_name ILIKE %s THEN 'partial_column'
                WHEN description ILIKE %s THEN 'description'
                ELSE 'fuzzy'
            END as match_type
        FROM metadata_entries
        WHERE is_searchable = true
        HAVING GREATEST(
            similarity(column_name, %s),
            similarity(table_name, %s),
            COALESCE((
                SELECT MAX(similarity(alias, %s))
                FROM unnest(business_aliases) AS alias
            ), 0)
        ) >= %s
        ORDER BY similarity_score DESC, match_type
        LIMIT 20
        """
        
        params = (
            term, term, term,  # For similarity calculation
            term, term, term,  # For exact matches
            f"%{term}%", f"%{term}%",  # For partial matches
            term, term, term,  # For HAVING clause
            threshold
        )
        
        try:
            rows = db.execute_query(query, params)
            
            matches = []
            for row in rows:
                entry = MetadataEntry(
                    table_name=row['table_name'],
                    column_name=row['column_name'],
                    data_type=row['data_type'],
                    description=row['description'],
                    business_aliases=row['business_aliases'] or [],
                    is_searchable=row['is_searchable'],
                    created_at=row['created_at'],
                    updated_at=row['updated_at']
                )
                
                match = ColumnMatch(
                    metadata_entry=entry,
                    similarity_score=float(row['similarity_score']),
                    match_type=row['match_type'],
                    matched_on=self._get_matched_field(row, term)
                )
                matches.append(match)
            
            logger.info(f"Found {len(matches)} metadata matches for term: {term}")
            return matches
            
        except Exception as e:
            logger.error(f"Metadata search failed for term '{term}': {e}")
            return []
    
    def get_table_schema(self, table_name: str) -> Optional[TableSchema]:
        """
        Get complete schema information for a table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            TableSchema object or None if table not found
        """
        # Get all columns for the table
        query = """
        SELECT 
            table_name,
            column_name,
            data_type,
            description,
            business_aliases,
            is_searchable,
            created_at,
            updated_at
        FROM metadata_entries
        WHERE table_name = %s
        ORDER BY column_name
        """
        
        try:
            rows = db.execute_query(query, (table_name,))
            
            if not rows:
                logger.warning(f"Table schema not found: {table_name}")
                return None
            
            columns = []
            for row in rows:
                entry = MetadataEntry(
                    table_name=row['table_name'],
                    column_name=row['column_name'],
                    data_type=row['data_type'],
                    description=row['description'],
                    business_aliases=row['business_aliases'] or [],
                    is_searchable=row['is_searchable'],
                    created_at=row['created_at'],
                    updated_at=row['updated_at']
                )
                columns.append(entry)
            
            # Get primary keys
            pk_query = """
            SELECT column_name
            FROM information_schema.key_column_usage
            WHERE table_name = %s
            AND constraint_name LIKE %s
            """
            pk_rows = db.execute_query(pk_query, (table_name, '%_pkey'))
            primary_keys = [row['column_name'] for row in pk_rows] if pk_rows else []
            
            schema = TableSchema(
                table_name=table_name,
                columns=columns,
                primary_keys=primary_keys
            )
            
            logger.info(f"Retrieved schema for table: {table_name} ({len(columns)} columns)")
            return schema
            
        except Exception as e:
            logger.error(f"Failed to get table schema for {table_name}: {e}")
            return None
    
    def get_all_tables(self) -> List[str]:
        """
        Get list of all tables with metadata.
        
        Returns:
            List of table names
        """
        query = """
        SELECT DISTINCT table_name
        FROM metadata_entries
        ORDER BY table_name
        """
        
        try:
            rows = db.execute_query(query)
            return [row['table_name'] for row in rows]
        except Exception as e:
            logger.error(f"Failed to get table list: {e}")
            return []
    
    def _get_matched_field(self, row: Dict[str, Any], term: str) -> str:
        """Determine which field was matched."""
        if row['match_type'] in ['exact_column', 'partial_column', 'fuzzy']:
            return row['column_name']
        elif row['match_type'] in ['exact_table']:
            return row['table_name']
        elif row['match_type'] == 'exact_alias':
            # Find which alias matched
            aliases = row['business_aliases'] or []
            for alias in aliases:
                if alias.lower() == term.lower():
                    return alias
        elif row['match_type'] == 'description':
            return 'description'
        return row['column_name']


# Global metadata search instance
metadata_search = MetadataSearch()
