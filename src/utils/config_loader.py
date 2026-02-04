"""Configuration loader for YAML and environment variables."""
import os
import re
from pathlib import Path
from typing import Any, Dict
import yaml
from dotenv import load_dotenv


# Load environment variables from .env file
load_dotenv()


def resolve_env_vars(value: Any) -> Any:
    """
    Recursively resolve environment variables in configuration values.
    
    Supports syntax: ${VAR_NAME} or ${VAR_NAME:default_value}
    
    Args:
        value: Configuration value (can be string, dict, list, etc.)
        
    Returns:
        Value with environment variables resolved
    """
    if isinstance(value, str):
        # Pattern: ${VAR_NAME} or ${VAR_NAME:default}
        pattern = r'\$\{([^}:]+)(?::([^}]*))?\}'
        
        def replacer(match):
            var_name = match.group(1)
            default_value = match.group(2) if match.group(2) is not None else ''
            return os.getenv(var_name, default_value)
        
        return re.sub(pattern, replacer, value)
    
    elif isinstance(value, dict):
        return {k: resolve_env_vars(v) for k, v in value.items()}
    
    elif isinstance(value, list):
        return [resolve_env_vars(item) for item in value]
    
    return value


def load_yaml_config(config_path: str) -> Dict[str, Any]:
    """
    Load YAML configuration file with environment variable resolution.
    
    Args:
        config_path: Path to YAML configuration file
        
    Returns:
        Dictionary with resolved configuration
        
    Raises:
        FileNotFoundError: If configuration file doesn't exist
        yaml.YAMLError: If YAML parsing fails
    """
    path = Path(config_path)
    
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(path, 'r') as f:
        config = yaml.safe_load(f)
    
    # Resolve environment variables
    return resolve_env_vars(config)


def load_database_config() -> Dict[str, Any]:
    """
    Load database configuration.
    
    Returns:
        Database configuration dictionary
    """
    return load_yaml_config('config/database.yaml')


def load_llm_config() -> Dict[str, Any]:
    """
    Load LLM configuration.
    
    Returns:
        LLM configuration dictionary
    """
    return load_yaml_config('config/llm.yaml')


def load_sample_data_config() -> Dict[str, Any]:
    """
    Load sample data configuration.
    
    Returns:
        Sample data configuration dictionary
    """
    return load_yaml_config('config/sample_data.yaml')


def get_database_url() -> str:
    """
    Build PostgreSQL database URL from configuration.
    
    Returns:
        Database connection URL
    """
    config = load_database_config()
    
    host = config.get('host', 'localhost')
    port = config.get('port', 5432)
    database = config.get('database')
    user = config.get('user')
    password = config.get('password')
    
    if not all([database, user, password]):
        raise ValueError("Database configuration incomplete: database, user, and password are required")
    
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


def get_openai_api_key() -> str:
    """
    Get OpenAI API key from environment or config.
    
    Returns:
        OpenAI API key
        
    Raises:
        ValueError: If API key not found
    """
    config = load_llm_config()
    api_key = config.get('openai', {}).get('api_key')
    
    if not api_key:
        raise ValueError("OpenAI API key not configured")
    
    return api_key


def get_anthropic_api_key() -> str:
    """
    Get Anthropic API key from environment or config.
    
    Returns:
        Anthropic API key
        
    Raises:
        ValueError: If API key not found
    """
    config = load_llm_config()
    api_key = config.get('anthropic', {}).get('api_key')
    
    if not api_key:
        raise ValueError("Anthropic API key not configured")
    
    return api_key


def get_log_level() -> str:
    """
    Get logging level from environment variable.
    
    Returns:
        Log level string (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    return os.getenv('LOG_LEVEL', 'INFO').upper()


def get_max_query_context() -> int:
    """
    Get maximum number of queries to retain in context.
    
    Returns:
        Maximum context size
    """
    return int(os.getenv('MAX_QUERY_CONTEXT', '10'))


def get_query_timeout() -> int:
    """
    Get query execution timeout in seconds.
    
    Returns:
        Timeout in seconds
    """
    config = load_database_config()
    return config.get('query_timeout', 30)


def get_max_result_rows() -> int:
    """
    Get maximum number of result rows to display.
    
    Returns:
        Maximum row count
    """
    config = load_database_config()
    return config.get('max_result_rows', 100000)
