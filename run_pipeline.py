"""Main pipeline script to run the complete system setup."""
import sys
from pathlib import Path
import subprocess

def run_step(step_name, script_path):
    """Run a pipeline step."""
    print(f"\n{'='*60}")
    print(f"Step: {step_name}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(
            [sys.executable, script_path],
            check=True,
            capture_output=False
        )
        print(f"✓ {step_name} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {step_name} failed with error: {e}")
        return False
    except FileNotFoundError:
        print(f"✗ Script not found: {script_path}")
        return False

def main():
    """Run the complete pipeline."""
    print("Phishing Detection System - Setup Pipeline")
    print("="*60)
    
    steps = [
        ("Download Datasets", "src/data_collection/download_datasets.py"),
        ("Preprocess Data", "src/preprocessing/preprocess.py"),
        ("Train Models", "src/models/train_models.py"),
    ]
    
    for step_name, script_path in steps:
        if not run_step(step_name, script_path):
            print(f"\nPipeline stopped at: {step_name}")
            print("Please fix the error and run again.")
            return False
    
    print("\n" + "="*60)
    print("Pipeline completed successfully!")
    print("="*60)
    print("\nNext steps:")
    print("1. Configure email settings in config/config.yaml")
    print("2. Run the Flask app: python src/app.py")
    print("3. Open http://localhost:5000 in your browser")
    
    return True

if __name__ == "__main__":
    main()

