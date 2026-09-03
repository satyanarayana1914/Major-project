"""Data preprocessing module for URL data."""
import pandas as pd
import numpy as np
import re
from sklearn.model_selection import train_test_split
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent.parent))
from src.utils import load_config, ensure_dir

class URLPreprocessor:
    """Preprocess URLs for model training."""
    
    def __init__(self, max_length=200):
        self.max_length = max_length
        self.char_to_idx = {}
        self.idx_to_char = {}
        self.vocab_size = 0
        self._build_vocab()
    
    def _build_vocab(self):
        """Build character vocabulary."""
        # All printable ASCII characters
        chars = set()
        for i in range(32, 127):  # Printable ASCII range
            chars.add(chr(i))
        
        # Add special tokens
        chars.add('<PAD>')
        chars.add('<UNK>')
        
        self.char_to_idx = {char: idx for idx, char in enumerate(sorted(chars))}
        self.idx_to_char = {idx: char for char, idx in self.char_to_idx.items()}
        self.vocab_size = len(self.char_to_idx)
    
    def clean_url(self, url):
        """Clean URL by removing unnecessary characters."""
        if pd.isna(url):
            return ""
        
        url = str(url).strip().lower()
        
        # Remove protocol if present (we'll add it back if needed)
        url = re.sub(r'^https?://', '', url)
        url = re.sub(r'^www\.', '', url)
        
        # Remove extra whitespace
        url = re.sub(r'\s+', '', url)
        
        return url
    
    def tokenize(self, url):
        """Tokenize URL at character level."""
        url = self.clean_url(url)
        tokens = [self.char_to_idx.get(char, self.char_to_idx['<UNK>']) for char in url]
        return tokens
    
    def pad_sequence(self, sequence):
        """Pad or truncate sequence to max_length."""
        if len(sequence) > self.max_length:
            return sequence[:self.max_length]
        else:
            return sequence + [self.char_to_idx['<PAD>']] * (self.max_length - len(sequence))
    
    def preprocess_urls(self, urls):
        """Preprocess a list of URLs."""
        processed = []
        for url in urls:
            tokens = self.tokenize(url)
            padded = self.pad_sequence(tokens)
            processed.append(padded)
        return np.array(processed)
    
    def prepare_data(self, df, url_col='url', label_col='label'):
        """Prepare data for training."""
        print("Preprocessing URLs...")
        
        # Clean and preprocess URLs
        X = self.preprocess_urls(df[url_col].values)
        y = df[label_col].values
        
        print(f"Preprocessed {len(X)} URLs")
        print(f"Sequence length: {self.max_length}")
        print(f"Vocabulary size: {self.vocab_size}")
        
        return X, y
    
    def split_data(self, X, y, urls, test_size=0.2, val_size=0.2, random_state=42):
        """Split data into train, validation, and test sets."""
        # First split: train+val vs test
        X_train_val, X_test, y_train_val, y_test, urls_train_val, urls_test = train_test_split(
            X, y, urls, test_size=test_size, random_state=random_state, stratify=y
        )
        
        # Second split: train vs val
        val_size_adjusted = val_size / (1 - test_size)
        X_train, X_val, y_train, y_val, urls_train, urls_val = train_test_split(
            X_train_val, y_train_val, urls_train_val, test_size=val_size_adjusted, 
            random_state=random_state, stratify=y_train_val
        )
        
        print(f"Train set: {len(X_train)} samples")
        print(f"Validation set: {len(X_val)} samples")
        print(f"Test set: {len(X_test)} samples")
        
        return (X_train, y_train, urls_train), (X_val, y_val, urls_val), (X_test, y_test, urls_test)

def main():
    """Main preprocessing function."""
    config = load_config()
    processed_dir = Path(config['data']['processed_dir'])
    train_file = Path(config['data']['train_file'])
    test_file = Path(config['data']['test_file'])
    max_length = config['model']['max_url_length']
    
    ensure_dir(processed_dir)
    
    # Load combined dataset
    combined_file = processed_dir / "combined_dataset.csv"
    if not combined_file.exists():
        print(f"Error: {combined_file} not found. Please run download_datasets.py first.")
        return
    
    df = pd.read_csv(combined_file)
    print(f"Loaded {len(df)} URLs")
    
    # Initialize preprocessor
    preprocessor = URLPreprocessor(max_length=max_length)
    
    # Prepare data
    X, y = preprocessor.prepare_data(df)
    urls = df['url'].values
    
    # Split data
    (X_train, y_train, urls_train), (X_val, y_val, urls_val), (X_test, y_test, urls_test) = preprocessor.split_data(
        X, y, urls,
        test_size=config['model']['test_split'],
        val_size=config['model']['validation_split']
    )
    
    # Save preprocessed data with URLs
    np.savez_compressed(
        processed_dir / "train.npz",
        X=X_train, y=y_train, urls=urls_train
    )
    np.savez_compressed(
        processed_dir / "val.npz",
        X=X_val, y=y_val, urls=urls_val
    )
    np.savez_compressed(
        processed_dir / "test.npz",
        X=X_test, y=y_test, urls=urls_test
    )
    
    # Save preprocessor
    import pickle
    with open(processed_dir / "preprocessor.pkl", 'wb') as f:
        pickle.dump(preprocessor, f)
    
    print("\nPreprocessing complete!")
    print(f"Train data saved to: {processed_dir / 'train.npz'}")
    print(f"Validation data saved to: {processed_dir / 'val.npz'}")
    print(f"Test data saved to: {processed_dir / 'test.npz'}")
    print(f"Preprocessor saved to: {processed_dir / 'preprocessor.pkl'}")

if __name__ == "__main__":
    main()

