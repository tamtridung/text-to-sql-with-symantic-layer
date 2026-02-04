"""
Metadata Search Interface Contract
Text-to-SQL Query Agent

Purpose: Defines the interface for searching database schema metadata and terminology
"""

from typing import Protocol, List, Dict, Optional
from dataclasses import dataclass
from enum import Enum


class MatchQuality(Enum):
    """Quality of terminology match"""
    EXACT = "exact"              # Perfect match
    HIGH_CONFIDENCE = "high"     # Similarity > 0.8
    MEDIUM_CONFIDENCE = "medium" # Similarity 0.6-0.8
    LOW_CONFIDENCE = "low"       # Similarity 0.4-0.6


@dataclass
class MetadataEntry:
    """Database schema metadata"""
    table_name: str
    column_name: Optional[str]      # None for table-level entries
    data_type: str
    business_aliases: List[str]     # Alternative names
    description: str
    sample_values: Optional[List[str]]  # Example data
    is_aggregate_table: bool        # Pre-aggregated mart table


@dataclass
class ColumnMatch:
    """Result from fuzzy column search"""
    table_name: str
    column_name: str
    matched_term: str              # Which alias matched
    similarity_score: float        # 0.0 to 1.0
    match_quality: MatchQuality
    data_type: str
    description: str


@dataclass
class TableSchema:
    """Complete schema for a table"""
    table_name: str
    columns: List[ColumnMetadata]
    description: str
    row_count_estimate: int
    is_aggregate_table: bool
    related_tables: List[str]      # Common JOINs


@dataclass
class ColumnMetadata:
    """Detailed column information"""
    column_name: str
    data_type: str
    is_nullable: bool
    is_primary_key: bool
    is_foreign_key: bool
    foreign_key_ref: Optional[str]  # "table.column"
    business_aliases: List[str]
    description: str
    sample_values: List[str]


@dataclass
class TermSearchResult:
    """Result from business terminology search"""
    matched_entries: List[MetadataEntry]
    confidence: float              # Overall match confidence
    suggested_tables: List[str]    # Tables likely needed
    suggested_columns: List[str]   # Columns likely needed
    ambiguities: List[str]         # Terms with multiple meanings


class MetadataSearch(Protocol):
    """
    Protocol for searching and retrieving database metadata.
    
    Implementations must support:
    - Fuzzy matching for business terminology
    - Full-text search across schema descriptions
    - Efficient retrieval of table schemas
    - Terminology mapping lookups
    
    Performance target: <50ms for typical searches
    """
    
    def search_terms(
        self,
        query_terms: List[str],
        match_threshold: float = 0.6
    ) -> TermSearchResult:
        """
        Search for database elements matching business terms.
        
        Uses fuzzy matching (trigram similarity) and full-text search
        to find tables/columns referenced by user's terminology.
        
        Args:
            query_terms: Business terms from user query (e.g., ["USNC", "GBV", "Q4"])
            match_threshold: Minimum similarity score (0.0-1.0)
            
        Returns:
            TermSearchResult with matched metadata and suggestions
            
        Example:
            >>> result = search.search_terms(["USNC", "bookings"])
            >>> any(e.table_name == "bookings" for e in result.matched_entries)
            True
            >>> "region_id" in result.suggested_columns
            True
        """
        ...
    
    def fuzzy_match_column(
        self,
        term: str,
        table_hint: Optional[str] = None,
        threshold: float = 0.6
    ) -> List[ColumnMatch]:
        """
        Find columns matching a term using fuzzy string matching.
        
        Args:
            term: Business term or column name variant
            table_hint: If provided, search only this table
            threshold: Minimum similarity score
            
        Returns:
            List of ColumnMatch results, sorted by similarity descending
            
        Example:
            >>> matches = search.fuzzy_match_column("booking_amt")
            >>> matches[0].column_name == "booking_amount"
            True
            >>> matches[0].similarity_score > 0.8
            True
        """
        ...
    
    def get_table_schema(
        self,
        table_name: str,
        include_samples: bool = True
    ) -> TableSchema:
        """
        Retrieve complete schema information for a table.
        
        Args:
            table_name: PostgreSQL table name
            include_samples: Whether to include sample data values
            
        Returns:
            TableSchema with all columns and metadata
            
        Raises:
            ValueError: If table does not exist
            
        Example:
            >>> schema = search.get_table_schema("bookings")
            >>> len(schema.columns) > 0
            True
            >>> any(c.column_name == "booking_date" for c in schema.columns)
            True
        """
        ...
    
    def get_business_mapping(
        self,
        term: str,
        exact_only: bool = False
    ) -> Optional[Dict]:
        """
        Look up business term in terminology mapping table.
        
        Args:
            term: Business alias (e.g., "USNC", "Q4 2024")
            exact_only: If True, only return exact matches
            
        Returns:
            Mapping dict with keys: canonical_term, table, column, value_mapping
            None if not found
            
        Example:
            >>> mapping = search.get_business_mapping("USNC")
            >>> mapping['canonical_term'] == "US and Canada"
            True
            >>> mapping['value_mapping'] == {"USNC": [1, 2]}
            True
        """
        ...
    
    def get_aggregate_tables(
        self,
        metric_type: Optional[str] = None
    ) -> List[str]:
        """
        Retrieve list of pre-aggregated mart tables.
        
        These are simplified tables that reduce need for complex JOINs.
        Following Uber Finch pattern of flattened data models.
        
        Args:
            metric_type: Filter by metric category (e.g., "bookings", "revenue")
            
        Returns:
            List of table names that are pre-aggregated
            
        Example:
            >>> tables = search.get_aggregate_tables("bookings")
            >>> "bookings_summary" in tables
            True
        """
        ...
    
    def search_by_description(
        self,
        search_text: str,
        limit: int = 10
    ) -> List[MetadataEntry]:
        """
        Full-text search across table/column descriptions.
        
        Args:
            search_text: Natural language search query
            limit: Maximum results to return
            
        Returns:
            List of MetadataEntry results, ranked by relevance
            
        Example:
            >>> results = search.search_by_description("customer booking data")
            >>> any("booking" in e.table_name for e in results)
            True
        """
        ...
    
    def get_related_tables(
        self,
        table_name: str
    ) -> List[str]:
        """
        Find tables commonly joined with specified table.
        
        Args:
            table_name: PostgreSQL table name
            
        Returns:
            List of related table names
            
        Example:
            >>> related = search.get_related_tables("bookings")
            >>> "customers" in related or "regions" in related
            True
        """
        ...
    
    def validate_table_exists(
        self,
        table_name: str
    ) -> bool:
        """
        Check if table exists in PostgreSQL schema.
        
        Args:
            table_name: Table to validate
            
        Returns:
            True if table exists, False otherwise
            
        Example:
            >>> search.validate_table_exists("bookings")
            True
            >>> search.validate_table_exists("nonexistent_table")
            False
        """
        ...
    
    def validate_column_exists(
        self,
        table_name: str,
        column_name: str
    ) -> bool:
        """
        Check if column exists in specified table.
        
        Args:
            table_name: Table name
            column_name: Column to validate
            
        Returns:
            True if column exists in table, False otherwise
            
        Example:
            >>> search.validate_column_exists("bookings", "booking_amount")
            True
            >>> search.validate_column_exists("bookings", "bad_column")
            False
        """
        ...


class TerminologyMapper(Protocol):
    """
    Protocol for mapping business terminology to database schema.
    
    Higher-level interface that combines metadata search with
    business logic for term translation.
    """
    
    def map_query_terms(
        self,
        user_query: str,
        conversation_context: Optional[Dict] = None
    ) -> Dict[str, any]:
        """
        Extract and map all business terms from query.
        
        Args:
            user_query: Natural language query
            conversation_context: Session state for context-aware mapping
            
        Returns:
            Dict with keys:
                - metrics: List of metric columns
                - filters: Dict of filter conditions
                - time_period: Date range info
                - tables: Suggested tables to query
                
        Example:
            >>> mapping = mapper.map_query_terms("Show me GBV for USNC in Q4 2024")
            >>> mapping['metrics'] == ['booking_amount']
            True
            >>> mapping['filters']['region_id'] == [1, 2]
            True
        """
        ...
    
    def resolve_ambiguity(
        self,
        term: str,
        context_clues: List[str]
    ) -> str:
        """
        Disambiguate term with multiple meanings using context.
        
        Args:
            term: Ambiguous business term
            context_clues: Other terms in query for context
            
        Returns:
            Best matching interpretation
            
        Example:
            >>> mapper.resolve_ambiguity("amount", ["booking", "revenue"])
            "booking_amount"
        """
        ...
