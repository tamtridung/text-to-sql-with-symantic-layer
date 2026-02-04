"""Data models for sample data generation and UI state management."""
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from uuid import UUID, uuid4
import pandas as pd


@dataclass
class SampleDatasetConfig:
    """Configuration for a sample dataset."""
    
    name: str
    path: Path
    record_counts: Dict[str, int]
    schema_version: str
    generated_at: datetime
    seed: int
    description: Optional[str] = None
    
    def __post_init__(self):
        """Validate configuration."""
        if not isinstance(self.path, Path):
            self.path = Path(self.path)
        
        required_tables = {'regions', 'customers', 'products', 'orders', 'transactions'}
        if not required_tables.issubset(set(self.record_counts.keys())):
            missing = required_tables - set(self.record_counts.keys())
            raise ValueError(f"Missing required tables in record_counts: {missing}")


@dataclass
class GeneratorConfig:
    """Configuration for sample data generation."""
    
    num_customers: int = 200
    num_products: int = 100
    num_orders: int = 400
    num_regions: int = 10
    seed: int = 42
    date_range_start: str = "2024-01-01"
    date_range_end: str = "2025-12-31"
    output_dir: Path = Path("data/default")
    
    def __post_init__(self):
        """Validate configuration."""
        if not isinstance(self.output_dir, Path):
            self.output_dir = Path(self.output_dir)
        
        # Validation rules from data model
        if self.num_orders < self.num_customers:
            raise ValueError(
                f"num_orders ({self.num_orders}) must be >= num_customers ({self.num_customers})"
            )
        
        if self.seed < 0:
            raise ValueError(f"seed must be non-negative, got {self.seed}")


@dataclass
class GenerationResult:
    """Results from sample data generation."""
    
    success: bool
    dataset_config: Optional[SampleDatasetConfig]
    file_paths: Dict[str, Path]
    file_sizes_bytes: Dict[str, int]
    generation_time_seconds: float
    validation_errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    
    @property
    def total_size_mb(self) -> float:
        """Total dataset size in megabytes."""
        return sum(self.file_sizes_bytes.values()) / (1024 * 1024)


@dataclass
class ConversationEntry:
    """Single query-response entry in conversation history."""
    
    query_id: UUID
    user_input: str
    generated_sql: str
    results: Optional[pd.DataFrame]
    timestamp: datetime
    error: Optional[str] = None
    execution_time_ms: Optional[int] = None
    
    def __post_init__(self):
        """Ensure query_id is UUID instance."""
        if isinstance(self.query_id, str):
            self.query_id = UUID(self.query_id)


@dataclass
class DisplayPreferences:
    """User display preferences for Streamlit UI."""
    
    rows_per_page: int = 50
    show_sql_by_default: bool = True
    theme: str = "light"
    export_format: str = "csv"
    
    def __post_init__(self):
        """Validate preferences."""
        if self.rows_per_page < 10 or self.rows_per_page > 100:
            raise ValueError(f"rows_per_page must be between 10 and 100, got {self.rows_per_page}")
        
        if self.theme not in ("light", "dark"):
            raise ValueError(f"theme must be 'light' or 'dark', got {self.theme}")
        
        if self.export_format not in ("csv", "excel"):
            raise ValueError(f"export_format must be 'csv' or 'excel', got {self.export_format}")


@dataclass
class UISessionState:
    """Streamlit session state management."""
    
    session_id: str = field(default_factory=lambda: str(uuid4()))
    active_dataset: str = "default"
    connection_mode: str = "sample"
    conversation_history: List[ConversationEntry] = field(default_factory=list)
    current_query_input: str = ""
    display_preferences: DisplayPreferences = field(default_factory=DisplayPreferences)
    
    def __post_init__(self):
        """Validate session state."""
        if self.connection_mode not in ("sample", "database"):
            raise ValueError(f"connection_mode must be 'sample' or 'database', got {self.connection_mode}")
    
    def add_conversation_entry(
        self,
        user_input: str,
        generated_sql: str,
        results: Optional[pd.DataFrame] = None,
        error: Optional[str] = None,
        execution_time_ms: Optional[int] = None,
    ) -> ConversationEntry:
        """Add a new entry to conversation history."""
        entry = ConversationEntry(
            query_id=uuid4(),
            user_input=user_input,
            generated_sql=generated_sql,
            results=results,
            timestamp=datetime.now(),
            error=error,
            execution_time_ms=execution_time_ms,
        )
        self.conversation_history.append(entry)
        return entry
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history.clear()
    
    def get_recent_history(self, max_entries: int = 20) -> List[ConversationEntry]:
        """Get most recent conversation entries."""
        return self.conversation_history[-max_entries:] if self.conversation_history else []
