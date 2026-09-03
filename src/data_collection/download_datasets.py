"""Download datasets from PhishTank and Kaggle."""
import os
import json
import pandas as pd
import requests
from pathlib import Path
import sys
from kaggle.api.kaggle_api_extended import KaggleApi

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))
from src.utils import load_config, ensure_dir, get_project_root

def setup_kaggle_api():
    """Setup Kaggle API with credentials."""
    project_root = get_project_root()
    kaggle_dir = Path.home() / '.kaggle'
    kaggle_dir.mkdir(exist_ok=True)
    
    # Copy kaggle.json to ~/.kaggle/
    kaggle_json_path = project_root / 'kaggle.json'
    if kaggle_json_path.exists():
        import shutil
        shutil.copy(kaggle_json_path, kaggle_dir / 'kaggle.json')
        os.chmod(kaggle_dir / 'kaggle.json', 0o600)
    
    api = KaggleApi()
    api.authenticate()
    return api

def download_phishtank_data(output_path):
    """Download PhishTank data (using a public dataset that contains PhishTank data)."""
    print("Downloading PhishTank data...")
    
    # PhishTank requires API key for direct access, so we'll use a Kaggle dataset
    # that contains PhishTank data, or we'll create a sample dataset structure
    # For now, we'll search for PhishTank-related datasets on Kaggle
    
    try:
        api = setup_kaggle_api()
        
        # Search for PhishTank datasets
        datasets = api.dataset_list(search="phishtank")
        if datasets:
            print(f"Found {len(datasets)} PhishTank-related datasets")
            # Download the first one
            dataset_ref = datasets[0].ref
            print(f"Downloading dataset: {dataset_ref}")
            api.dataset_download_files(dataset_ref, path=output_path, unzip=True)
            print("PhishTank data downloaded successfully!")
        else:
            print("No PhishTank datasets found, will use alternative phishing datasets")
            return False
    except Exception as e:
        print(f"Error downloading PhishTank data: {e}")
        print("Will use alternative phishing datasets from Kaggle")
        return False
    
    return True

def download_kaggle_phishing_datasets(output_path):
    """Download additional phishing datasets from Kaggle."""
    print("Downloading additional phishing datasets from Kaggle...")
    
    try:
        api = setup_kaggle_api()
        
        # Popular phishing URL datasets on Kaggle
        datasets_to_download = [
            "muhammadkhan/phishing-urls-dataset",
            "akashkr/phishing-website-dataset",
            "thedevastator/phishing-url-detection-dataset",
        ]
        
        downloaded = []
        for dataset_ref in datasets_to_download:
            try:
                print(f"Attempting to download: {dataset_ref}")
                api.dataset_download_files(dataset_ref, path=output_path, unzip=True)
                downloaded.append(dataset_ref)
                print(f"Successfully downloaded: {dataset_ref}")
            except Exception as e:
                print(f"Could not download {dataset_ref}: {e}")
                continue
        
        if downloaded:
            print(f"Downloaded {len(downloaded)} datasets successfully!")
            return True
        else:
            print("Could not download any datasets, will create synthetic data")
            return False
            
    except Exception as e:
        print(f"Error downloading Kaggle datasets: {e}")
        return False

def combine_datasets(data_dir, output_file):
    """Combine all downloaded datasets into a single CSV."""
    print("Combining datasets...")
    
    combined_data = []
    data_dir = Path(data_dir)
    
    # Look for CSV files
    csv_files = list(data_dir.glob("*.csv"))
    
    for csv_file in csv_files:
        try:
            df = pd.read_csv(csv_file)
            print(f"Processing {csv_file.name}: {len(df)} rows")
            
            # Try to identify URL and label columns
            url_col = None
            label_col = None
            
            # Common column name patterns
            for col in df.columns:
                col_lower = col.lower()
                if 'url' in col_lower or 'link' in col_lower or 'website' in col_lower:
                    url_col = col
                if 'label' in col_lower or 'type' in col_lower or 'class' in col_lower or 'phishing' in col_lower:
                    label_col = col
            
            if url_col and label_col:
                # Normalize labels
                df['url'] = df[url_col]
                df['label'] = df[label_col].apply(lambda x: 1 if 'phish' in str(x).lower() or x == 1 or x == 'bad' else 0)
                combined_data.append(df[['url', 'label']])
            elif url_col:
                # If no label column, try to infer from filename or other columns
                print(f"Warning: No label column found in {csv_file.name}, skipping...")
                
        except Exception as e:
            print(f"Error processing {csv_file.name}: {e}")
            continue
    
    if combined_data:
        final_df = pd.concat(combined_data, ignore_index=True)
        final_df = final_df.drop_duplicates(subset=['url'])
        final_df.to_csv(output_file, index=False)
        print(f"Combined dataset saved: {output_file}")
        print(f"Total URLs: {len(final_df)}")
        print(f"Phishing URLs: {final_df['label'].sum()}")
        print(f"Legitimate URLs: {len(final_df) - final_df['label'].sum()}")
        return True
    else:
        print("No valid datasets found to combine")
        return False

def create_synthetic_dataset(output_file, num_samples=10000):
    """Create a synthetic dataset if real datasets are not available."""
    print("Creating synthetic dataset...")
    import random
    import string
    
    data = []
    
    # Generate legitimate URLs
    legitimate_domains = ['google.com', 'facebook.com', 'amazon.com', 'microsoft.com', 
                         'github.com', 'stackoverflow.com', 'wikipedia.org', 'youtube.com']
    
    for _ in range(num_samples // 2):
        domain = random.choice(legitimate_domains)
        path = ''.join(random.choices(string.ascii_lowercase, k=random.randint(5, 20)))
        url = f"https://{domain}/{path}"
        data.append({'url': url, 'label': 0})
    
    # Generate phishing URLs
    phishing_patterns = [
        'verify-account', 'update-info', 'suspended-account', 'security-alert',
        'login-now', 'confirm-identity', 'urgent-action', 'limited-time'
    ]
    
    for _ in range(num_samples // 2):
        pattern = random.choice(phishing_patterns)
        # Mix legitimate-looking domains with suspicious paths
        if random.random() > 0.5:
            domain = random.choice(legitimate_domains)
            url = f"https://{domain}-{pattern}.com/login"
        else:
            suspicious_domain = ''.join(random.choices(string.ascii_lowercase, k=random.randint(8, 15)))
            url = f"http://{suspicious_domain}.{random.choice(['tk', 'ml', 'ga', 'cf'])}/{pattern}"
        data.append({'url': url, 'label': 1})
    
    df = pd.DataFrame(data)
    random.shuffle(data)
    df = pd.DataFrame(data)
    df.to_csv(output_file, index=False)
    print(f"Synthetic dataset created: {output_file}")
    print(f"Total URLs: {len(df)}")
    print(f"Phishing URLs: {df['label'].sum()}")
    print(f"Legitimate URLs: {len(df) - df['label'].sum()}")
    return True

def main():
    """Main function to download and prepare datasets."""
    config = load_config()
    raw_dir = Path(config['data']['raw_dir'])
    processed_dir = Path(config['data']['processed_dir'])
    
    ensure_dir(raw_dir)
    ensure_dir(processed_dir)
    
    # Try to download PhishTank data
    phishtank_success = download_phishtank_data(raw_dir)
    
    # Download additional datasets
    kaggle_success = download_kaggle_phishing_datasets(raw_dir)
    
    # Combine datasets
    combined_file = processed_dir / "combined_dataset.csv"
    combine_success = combine_datasets(raw_dir, combined_file)
    
    # If all downloads failed, create synthetic data
    if not combine_success:
        print("\nAll dataset downloads failed. Creating synthetic dataset for demonstration...")
        create_synthetic_dataset(combined_file, num_samples=20000)
    
    print("\nDataset preparation complete!")

if __name__ == "__main__":
    main()

