"""Data models for database metadata and business terminology."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum


class MappingType(Enum):
    """Enum for business term mapping types."""
    COLUMN = "column"
    FILTER = "filter"
    TIME_PERIOD = "time_period"
    METRIC = "metric"
    AGGREGATION = "aggregation"


@dataclass
class MetadataEntry:
    """
    Represents database schema metadata for a table column.
    
    Attributes:
        table_name: Name of the database table
        column_name: Name of the column
        data_type: PostgreSQL data type
        description: Human-readable description
        business_aliases: Alternative names used in business context
        is_searchable: Whether this column should be included in searches
        sample_values: Example values from this column
        created_at: When this entry was created
        updated_at: When this entry was last updated
    """
    table_name: str
    column_name: str
    data_type: str
    description: Optional[str] = None
    business_aliases: List[str] = field(default_factory=list)
    is_searchable: bool = True
    sample_values: List[Any] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self):
        """Validate metadata entry."""
        if not self.table_name or not self.column_name:
            raise ValueError("Table name and column name are required")
    
    def get_full_column_name(self) -> str:
        """Get fully qualified column name."""
        return f"{self.table_name}.{self.column_name}"
    
    def matches_term(self, term: str, fuzzy: bool = True) -> float:
        """
        Check if this metadata entry matches a search term.
        
        Args:
            term: Search term to match against
            fuzzy: Whether to use fuzzy matching
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        term_lower = term.lower()
        
        # Exact matches
        if self.column_name.lower() == term_lower:
            return 1.0
        if term_lower in [alias.lower() for alias in self.business_aliases]:
            return 1.0
            
        # Partial matches
        if term_lower in self.column_name.lower():
            return 0.8
        if any(term_lower in alias.lower() for alias in self.business_aliases):
            return 0.7
            
        # Description match
        if self.description and term_lower in self.description.lower():
            return 0.5
            
        return 0.0


@dataclass
class BusinessTermMapping:
    """
    Maps business terminology to database schema elements.
    
    Attributes:
        term_alias: Business term (e.g., "GBV", "USNC", "Q4 2024")
        mapping_type: Type of mapping (column, filter, metric, etc.)
        table_name: Target table name
        column_name: Target column name
        sql_expression: SQL expression for this term
        value_mapping: Value translations (e.g., USNC -> [1, 2])
        description: Explanation of the term
        priority: Priority for disambiguation (higher = preferred)
        is_active: Whether this mapping is currently active
    """
    term_alias: str
    mapping_type: MappingType
    table_name: Optional[str] = None
    column_name: Optional[str] = None
    sql_expression: Optional[str] = None
    value_mapping: Optional[Dict[str, Any]] = None
    description: Optional[str] = None
    priority: int = 0
    is_active: bool = True
    
    def __post_init__(self):
        """Validate business term mapping."""
        if not self.term_alias:
            raise ValueError("Term alias is required")
        
        # Ensure at least one mapping target is provided
        if not any([self.table_name, self.column_name, self.sql_expression, self.value_mapping]):
            raise ValueError("At least one mapping target must be provided")
    
    def get_sql_fragment(self, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Generate SQL fragment for this business term.
        
        Args:
            context: Optional context for dynamic SQL generation
            
        Returns:
            SQL fragment string
        """
        if self.sql_expression:
            return self.sql_expression
            
        if self.mapping_type == MappingType.COLUMN and self.column_name:
            if self.table_name:
                return f"{self.table_name}.{self.column_name}"
            return self.column_name
            
        if self.mapping_type == MappingType.FILTER and self.value_mapping:
            # Generate filter condition
            column = self.column_name or self.value_mapping.get("column")
            values = self.value_mapping.get("values", [])
            if len(values) == 1:
                return f"{column} = {values[0]}"
            elif len(values) > 1:
                values_str = ", ".join(str(v) for v in values)
                return f"{column} IN ({values_str})"
                
        return self.term_alias


@dataclass
class TableSchema:
    """
    Complete schema information for a database table.
    
    Attributes:
        table_name: Name of the table
        columns: List of metadata entries for each column
        primary_keys: List of primary key columns
        foreign_keys: Dictionary of foreign key relationships
        row_count: Approximate number of rows
        description: Table description
    """
    table_name: str
    columns: List[MetadataEntry] = field(default_factory=list)
    primary_keys: List[str] = field(default_factory=list)
    foreign_keys: Dict[str, str] = field(default_factory=dict)
    row_count: Optional[int] = None
    description: Optional[str] = None
    
    def get_column(self, column_name: str) -> Optional[MetadataEntry]:
        """
        Get metadata for a specific column.
        
        Args:
            column_name: Name of the column
            
        Returns:
            MetadataEntry or None if not found
        """
        for col in self.columns:
            if col.column_name.lower() == column_name.lower():
                return col
        return None
    
    def get_searchable_columns(self) -> List[MetadataEntry]:
        """Get list of columns that are searchable."""
        return [col for col in self.columns if col.is_searchable]


@dataclass
class ColumnMatch:
    """
    Represents a fuzzy match result for a column search.
    
    Attributes:
        metadata_entry: The matched metadata entry
        similarity_score: Similarity score (0.0 to 1.0)
        match_type: Type of match (exact, alias, fuzzy, description)
        matched_on: The field that was matched
    """
    metadata_entry: MetadataEntry
    similarity_score: float
    match_type: str
    matched_on: str
    
    def __lt__(self, other):
        """Allow sorting by similarity score."""
        return self.similarity_score > other.similarity_score  # Higher scores first
