"""Utility functions for the phishing detection system."""
import yaml
import os
from pathlib import Path

def load_config(config_path="config/config.yaml"):
    """Load configuration from YAML file."""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config

def ensure_dir(path):
    """Ensure directory exists, create if not."""
    Path(path).mkdir(parents=True, exist_ok=True)

def get_project_root():
    """Get project root directory."""
    return Path(__file__).parent.parent

