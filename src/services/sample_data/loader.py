"""Sample dataset loader and management utilities."""
import json
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

from ...models.sample_data import SampleDatasetConfig
from ...utils.logger import get_logger

logger = get_logger(__name__)


def load_dataset_config(dataset_path: Path) -> SampleDatasetConfig:
    """
    Load dataset configuration from metadata file.
    
    Args:
        dataset_path: Path to dataset directory
        
    Returns:
        SampleDatasetConfig object
        
    Raises:
        FileNotFoundError: If metadata file doesn't exist
        ValueError: If metadata is invalid
    """
    dataset_path = Path(dataset_path)
    metadata_file = dataset_path / "metadata.json"
    
    if not metadata_file.exists():
        raise FileNotFoundError(f"Metadata file not found: {metadata_file}")
    
    try:
        with open(metadata_file, 'r') as f:
            metadata = json.load(f)
        
        config = SampleDatasetConfig(
            name=metadata.get('name', dataset_path.name),
            path=dataset_path,
            record_counts=metadata['record_counts'],
            schema_version=metadata['schema_version'],
            generated_at=datetime.fromisoformat(metadata['generated_at']),
            seed=metadata['seed'],
            description=metadata.get('description'),
        )
        
        logger.info(f"Loaded dataset config: {config.name} ({sum(config.record_counts.values())} total records)")
        return config
        
    except KeyError as e:
        raise ValueError(f"Invalid metadata file, missing required field: {e}")
    except Exception as e:
        raise ValueError(f"Failed to load dataset config: {e}")


def detect_available_datasets(data_dir: Path = Path("data")) -> List[Dict[str, any]]:
    """
    Scan data directory for available datasets.
    
    Args:
        data_dir: Root data directory to scan
        
    Returns:
        List of dataset info dictionaries
    """
    data_dir = Path(data_dir)
    
    if not data_dir.exists():
        logger.warning(f"Data directory does not exist: {data_dir}")
        return []
    
    datasets = []
    
    # Scan for subdirectories containing Parquet files
    for subdir in data_dir.iterdir():
        if not subdir.is_dir():
            continue
        
        # Check if directory contains Parquet files
        parquet_files = list(subdir.glob("*.parquet"))
        if not parquet_files:
            continue
        
        try:
            # Try to load metadata
            config = load_dataset_config(subdir)
            
            datasets.append({
                "name": config.name,
                "path": str(config.path),
                "record_counts": config.record_counts,
                "total_records": sum(config.record_counts.values()),
                "schema_version": config.schema_version,
                "generated_at": config.generated_at.isoformat(),
                "seed": config.seed,
                "description": config.description,
            })
            
        except Exception as e:
            logger.warning(f"Could not load dataset from {subdir}: {e}")
            
            # Add basic info even without metadata
            datasets.append({
                "name": subdir.name,
                "path": str(subdir),
                "parquet_files": [f.name for f in parquet_files],
                "error": str(e),
            })
    
    logger.info(f"Found {len(datasets)} datasets in {data_dir}")
    return datasets


def get_dataset_info(dataset_name: str, data_dir: Path = Path("data")) -> Optional[Dict[str, any]]:
    """
    Get information about a specific dataset.
    
    Args:
        dataset_name: Name of the dataset
        data_dir: Root data directory
        
    Returns:
        Dataset info dictionary or None if not found
    """
    dataset_path = data_dir / dataset_name
    
    if not dataset_path.exists():
        logger.warning(f"Dataset not found: {dataset_name}")
        return None
    
    try:
        config = load_dataset_config(dataset_path)
        
        return {
            "name": config.name,
            "path": str(config.path),
            "record_counts": config.record_counts,
            "total_records": sum(config.record_counts.values()),
            "schema_version": config.schema_version,
            "generated_at": config.generated_at.isoformat(),
            "seed": config.seed,
            "description": config.description,
        }
        
    except Exception as e:
        logger.error(f"Failed to get dataset info for {dataset_name}: {e}")
        return None
