"""Setup script for initial project configuration."""
import os
from pathlib import Path

def setup_kaggle():
    """Setup Kaggle API credentials."""
    home = Path.home()
    kaggle_dir = home / '.kaggle'
    kaggle_dir.mkdir(exist_ok=True)
    
    project_root = Path(__file__).parent
    kaggle_json = project_root / 'kaggle.json'
    kaggle_dest = kaggle_dir / 'kaggle.json'
    
    if kaggle_json.exists() and not kaggle_dest.exists():
        import shutil
        shutil.copy(kaggle_json, kaggle_dest)
        os.chmod(kaggle_dest, 0o600)
        print("✓ Kaggle credentials configured")
    elif kaggle_dest.exists():
        print("✓ Kaggle credentials already configured")
    else:
        print("⚠ Kaggle credentials not found")

if __name__ == "__main__":
    setup_kaggle()

