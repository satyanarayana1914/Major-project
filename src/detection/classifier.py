"""Detection and classification module."""
import numpy as np
import pickle
from pathlib import Path
import sys
import tensorflow as tf

sys.path.append(str(Path(__file__).parent.parent.parent))
from src.utils import load_config
from src.preprocessing.preprocess import URLPreprocessor
from src.feature_engineering.features import FeatureExtractor

class PhishingClassifier:
    """Phishing URL classifier."""
    
    def __init__(self, model_path=None, preprocessor_path=None, scaler_path=None):
        self.config = load_config()
        
        # Load model
        if model_path is None:
            model_path = Path(self.config['model']['best_model_path'])
        else:
            model_path = Path(model_path)
        
        if not model_path.exists():
            raise FileNotFoundError(f"Model not found at {model_path}. Please train the model first.")
        
        self.model = tf.keras.models.load_model(model_path)
        
        # Load preprocessor
        if preprocessor_path is None:
            processed_dir = Path(self.config['data']['processed_dir'])
            preprocessor_path = processed_dir / "preprocessor.pkl"
        else:
            preprocessor_path = Path(preprocessor_path)
        
        # Fix pickle loading by ensuring module is imported and mapped correctly
        try:
            with open(preprocessor_path, 'rb') as f:
                # Use custom unpickler to handle module name changes
                class CustomUnpickler(pickle.Unpickler):
                    def find_class(self, module, name):
                        # Map old module references to current module
                        if name == 'URLPreprocessor' and (module == '__main__' or 'preprocess' in module):
                            return URLPreprocessor
                        return super().find_class(module, name)
                
                self.preprocessor = CustomUnpickler(f).load()
        except (AttributeError, ModuleNotFoundError) as e:
            # If pickle fails, recreate preprocessor (loss of vocabulary, but allows fallback)
            print(f"Warning: Could not load preprocessor from pickle: {e}")
            print("Recreating preprocessor with default vocabulary...")
            max_length = self.config['model']['max_url_length']
            self.preprocessor = URLPreprocessor(max_length=max_length)
        
        # Load feature scaler
        if scaler_path is None:
            processed_dir = Path(self.config['data']['processed_dir'])
            scaler_path = processed_dir / "feature_scaler.pkl"
        else:
            scaler_path = Path(scaler_path)
        
        with open(scaler_path, 'rb') as f:
            self.scaler = pickle.load(f)
        
        # Initialize feature extractor
        self.feature_extractor = FeatureExtractor()
    
    def predict(self, url):
        """Predict if a URL is phishing.
        
        Returns:
            dict: {
                'is_phishing': bool,
                'confidence': float,
                'probability': float
            }
        """
        # Preprocess URL
        url_sequence = self.preprocessor.preprocess_urls([url])
        
        # Extract features
        features = self.feature_extractor.extract_features(url)
        features = features.reshape(1, -1)
        features = self.scaler.transform(features)
        
        # Predict
        prediction = self.model.predict([url_sequence, features], verbose=0)
        probability = float(prediction[0][0])
        is_phishing = probability > 0.5
        confidence = abs(probability - 0.5) * 2  # Convert to 0-1 confidence scale
        
        return {
            'is_phishing': bool(is_phishing),
            'confidence': float(confidence),
            'probability': float(probability)
        }
    
    def predict_batch(self, urls):
        """Predict for a batch of URLs.
        
        Returns:
            list: List of prediction dictionaries
        """
        results = []
        for url in urls:
            result = self.predict(url)
            result['url'] = url
            results.append(result)
        return results

