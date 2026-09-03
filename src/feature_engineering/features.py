"""Feature engineering module for extracting handcrafted features from URLs."""
import re
import tldextract
from urllib.parse import urlparse
import numpy as np
import pandas as pd
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent.parent))
from src.utils import load_config

class FeatureExtractor:
    """Extract handcrafted features from URLs."""
    
    def __init__(self):
        config = load_config()
        self.suspicious_keywords = config['features']['suspicious_keywords']
        self.url_shorteners = config['features']['url_shorteners']
    
    def extract_features(self, url):
        """Extract all handcrafted features from a URL."""
        if not url or pd.isna(url):
            url = ""
        
        url = str(url).lower()
        
        features = {
            'url_length': len(url),
            'num_digits': len(re.findall(r'\d', url)),
            'num_special_chars': len(re.findall(r'[^a-z0-9]', url)),
            'num_dots': url.count('.'),
            'num_hyphens': url.count('-'),
            'num_underscores': url.count('_'),
            'num_slashes': url.count('/'),
            'num_equals': url.count('='),
            'num_question_marks': url.count('?'),
            'num_ampersands': url.count('&'),
            'num_percent': url.count('%'),
            'has_https': 1 if url.startswith('https') else 0,
            'has_http': 1 if url.startswith('http') else 0,
            'has_ip': 1 if self._has_ip_address(url) else 0,
            'num_suspicious_keywords': sum(1 for keyword in self.suspicious_keywords if keyword in url),
            'is_url_shortener': 1 if any(shortener in url for shortener in self.url_shorteners) else 0,
            'domain_length': len(self._get_domain(url)),
            'path_length': len(self._get_path(url)),
            'query_length': len(self._get_query(url)),
            'num_subdomains': len(self._get_subdomains(url)),
        }
        
        return np.array(list(features.values()), dtype=np.float32)
    
    def _has_ip_address(self, url):
        """Check if URL contains an IP address."""
        ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
        return bool(re.search(ip_pattern, url))
    
    def _get_domain(self, url):
        """Extract domain from URL."""
        try:
            parsed = urlparse(url if url.startswith('http') else f'http://{url}')
            return parsed.netloc or parsed.path.split('/')[0]
        except:
            return ""
    
    def _get_path(self, url):
        """Extract path from URL."""
        try:
            parsed = urlparse(url if url.startswith('http') else f'http://{url}')
            return parsed.path
        except:
            return ""
    
    def _get_query(self, url):
        """Extract query string from URL."""
        try:
            parsed = urlparse(url if url.startswith('http') else f'http://{url}')
            return parsed.query
        except:
            return ""
    
    def _get_subdomains(self, url):
        """Extract subdomains from URL."""
        try:
            extracted = tldextract.extract(url)
            subdomains = extracted.subdomain.split('.') if extracted.subdomain else []
            return [s for s in subdomains if s]
        except:
            return []
    
    def extract_batch_features(self, urls):
        """Extract features for a batch of URLs."""
        features_list = []
        for url in urls:
            features = self.extract_features(url)
            features_list.append(features)
        return np.array(features_list)
    
    def get_feature_count(self):
        """Get the number of features."""
        # Return the number of features extracted
        sample_features = self.extract_features("https://example.com/test")
        return len(sample_features)

