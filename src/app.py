"""Flask web application for phishing detection."""
from flask import Flask, render_template, request, jsonify
from pathlib import Path
import sys
import traceback

sys.path.append(str(Path(__file__).parent.parent))
from src.utils import load_config
from src.detection.classifier import PhishingClassifier
from src.blocking.blacklist import BlockingService

# Set template and static folders relative to project root
project_root = Path(__file__).parent.parent
app = Flask(__name__, 
            template_folder=str(project_root / 'templates'),
            static_folder=str(project_root / 'static'))
app.config['JSON_SORT_KEYS'] = False

# Initialize classifier and blocking service
try:
    classifier = PhishingClassifier()
    blocking_service = BlockingService()
    model_loaded = True
except Exception as e:
    print(f"Warning: Could not load model: {e}")
    print("Please train the model first by running: python src/models/train_models.py")
    classifier = None
    blocking_service = None
    model_loaded = False

@app.route('/')
def index():
    """Home page."""
    return render_template('index.html', model_loaded=model_loaded)

@app.route('/check', methods=['POST'])
def check_url():
    """Check a single URL."""
    if not model_loaded:
        return jsonify({
            'error': 'Model not loaded. Please train the model first.'
        }), 500
    
    try:
        data = request.get_json()
        url = data.get('url', '').strip()
        
        if not url:
            return jsonify({'error': 'URL is required'}), 400
        
        # Check if already blocked
        if blocking_service.is_blocked(url):
            return jsonify({
                'url': url,
                'is_phishing': True,
                'confidence': 1.0,
                'probability': 1.0,
                'blocked': True,
                'message': 'This URL is already in the blacklist'
            })
        
        # Predict
        result = classifier.predict(url)
        
        # Block if phishing
        if result['is_phishing']:
            blocking_service.block_url(url, result['confidence'])
            result['blocked'] = True
            result['message'] = 'Phishing URL detected and blocked'
        else:
            result['blocked'] = False
            result['message'] = 'URL appears to be safe'
        
        result['url'] = url
        return jsonify(result)
    
    except Exception as e:
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500

@app.route('/check_batch', methods=['POST'])
def check_batch():
    """Check multiple URLs."""
    if not model_loaded:
        return jsonify({
            'error': 'Model not loaded. Please train the model first.'
        }), 500
    
    try:
        data = request.get_json()
        urls = data.get('urls', [])
        
        if not urls or not isinstance(urls, list):
            return jsonify({'error': 'URLs list is required'}), 400
        
        results = []
        for url in urls:
            url = str(url).strip()
            if not url:
                continue
            
            # Check if already blocked
            is_blocked = blocking_service.is_blocked(url)
            
            if is_blocked:
                result = {
                    'url': url,
                    'is_phishing': True,
                    'confidence': 1.0,
                    'probability': 1.0,
                    'blocked': True,
                    'message': 'Already in blacklist'
                }
            else:
                # Predict
                result = classifier.predict(url)
                
                # Block if phishing
                if result['is_phishing']:
                    blocking_service.block_url(url, result['confidence'])
                    result['blocked'] = True
                    result['message'] = 'Phishing detected and blocked'
                else:
                    result['blocked'] = False
                    result['message'] = 'Safe'
                
                result['url'] = url
            
            results.append(result)
        
        return jsonify({
            'results': results,
            'total': len(results),
            'phishing_count': sum(1 for r in results if r['is_phishing']),
            'safe_count': sum(1 for r in results if not r['is_phishing'])
        })
    
    except Exception as e:
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500

@app.route('/blacklist', methods=['GET'])
def get_blacklist():
    """Get blacklisted domains."""
    try:
        blacklist = blocking_service.blacklist_manager.get_blacklist()
        return jsonify({
            'blacklist': [
                {
                    'id': item[0],
                    'domain': item[1],
                    'url': item[2],
                    'detected_at': item[3],
                    'reason': item[4]
                }
                for item in blacklist
            ],
            'count': len(blacklist)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'model_loaded': model_loaded
    })

if __name__ == '__main__':
    config = load_config()
    app.run(
        host=config['app']['host'],
        port=config['app']['port'],
        debug=config['app']['debug']
    )

