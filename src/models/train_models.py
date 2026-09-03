"""Train CNN and LSTM models and compare their performance."""
import numpy as np
import pickle
from pathlib import Path
import sys
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, roc_curve
import matplotlib.pyplot as plt

sys.path.append(str(Path(__file__).parent.parent.parent))
from src.utils import load_config, ensure_dir
from src.models.cnn_model import build_cnn_model, compile_model as compile_cnn
from src.models.lstm_model import build_lstm_model, compile_model as compile_lstm
from src.feature_engineering.features import FeatureExtractor
import pandas as pd

def load_data(data_dir):
    """Load preprocessed data."""
    data_dir = Path(data_dir)
    
    # Load preprocessed data
    train_data = np.load(data_dir / "train.npz", allow_pickle=True)
    val_data = np.load(data_dir / "val.npz", allow_pickle=True)
    test_data = np.load(data_dir / "test.npz", allow_pickle=True)
    
    X_train, y_train = train_data['X'], train_data['y']
    X_val, y_val = val_data['X'], val_data['y']
    X_test, y_test = test_data['X'], test_data['y']
    
    # Load URLs
    urls_train = train_data['urls']
    urls_val = val_data['urls']
    urls_test = test_data['urls']
    
    # Recreate preprocessor (avoiding pickle issues)
    from src.preprocessing.preprocess import URLPreprocessor
    from src.utils import load_config
    config = load_config()
    preprocessor = URLPreprocessor(max_length=config['model']['max_url_length'])
    
    return (X_train, y_train, urls_train), (X_val, y_val, urls_val), (X_test, y_test, urls_test), preprocessor

def extract_features_for_splits(urls_train, urls_val, urls_test):
    """Extract handcrafted features for each split."""
    feature_extractor = FeatureExtractor()
    
    train_features = feature_extractor.extract_batch_features(urls_train)
    val_features = feature_extractor.extract_batch_features(urls_val)
    test_features = feature_extractor.extract_batch_features(urls_test)
    
    return train_features, val_features, test_features

def evaluate_model(model, X_test, X_test_features, y_test):
    """Evaluate model and return metrics."""
    predictions = model.predict([X_test, X_test_features], verbose=0)
    y_pred = (predictions > 0.5).astype(int).flatten()
    y_pred_proba = predictions.flatten()
    
    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, zero_division=0)
    recall = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    roc_auc = roc_auc_score(y_test, y_pred_proba)
    
    return {
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1_score': f1,
        'roc_auc': roc_auc,
        'predictions': y_pred,
        'probabilities': y_pred_proba
    }

def train_model(model_type, X_train, X_train_features, y_train, X_val, X_val_features, y_val, 
                vocab_size, embedding_dim, max_length, num_features, config):
    """Train a model."""
    print(f"\n{'='*50}")
    print(f"Training {model_type.upper()} Model")
    print(f"{'='*50}")
    
    # Build model
    if model_type == 'cnn':
        model = build_cnn_model(vocab_size, embedding_dim, max_length, num_features)
        model = compile_cnn(model)
    else:
        model = build_lstm_model(vocab_size, embedding_dim, max_length, num_features)
        model = compile_lstm(model)
    
    # Callbacks
    from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
    
    callbacks = [
        EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True),
        ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=3, min_lr=1e-7),
        ModelCheckpoint(
            f"models/{model_type}_best.keras",
            monitor='val_loss',
            save_best_only=True,
            verbose=1
        )
    ]
    
    # Train model
    history = model.fit(
        [X_train, X_train_features],
        y_train,
        validation_data=([X_val, X_val_features], y_val),
        epochs=config['model']['epochs'],
        batch_size=config['model']['batch_size'],
        callbacks=callbacks,
        verbose=1
    )
    
    return model, history

def plot_training_history(history, model_type, save_path):
    """Plot training history."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    
    # Plot accuracy
    axes[0].plot(history.history['accuracy'], label='Train Accuracy')
    axes[0].plot(history.history['val_accuracy'], label='Val Accuracy')
    axes[0].set_title(f'{model_type.upper()} Model Accuracy')
    axes[0].set_xlabel('Epoch')
    axes[0].set_ylabel('Accuracy')
    axes[0].legend()
    axes[0].grid(True)
    
    # Plot loss
    axes[1].plot(history.history['loss'], label='Train Loss')
    axes[1].plot(history.history['val_loss'], label='Val Loss')
    axes[1].set_title(f'{model_type.upper()} Model Loss')
    axes[1].set_xlabel('Epoch')
    axes[1].set_ylabel('Loss')
    axes[1].legend()
    axes[1].grid(True)
    
    plt.tight_layout()
    plt.savefig(save_path)
    plt.close()

def plot_roc_curves(cnn_metrics, lstm_metrics, y_test, save_path):
    """Plot ROC curves for both models."""
    fpr_cnn, tpr_cnn, _ = roc_curve(y_test, cnn_metrics['probabilities'])
    fpr_lstm, tpr_lstm, _ = roc_curve(y_test, lstm_metrics['probabilities'])
    
    plt.figure(figsize=(8, 6))
    plt.plot(fpr_cnn, tpr_cnn, label=f"CNN (AUC = {cnn_metrics['roc_auc']:.4f})")
    plt.plot(fpr_lstm, tpr_lstm, label=f"LSTM (AUC = {lstm_metrics['roc_auc']:.4f})")
    plt.plot([0, 1], [0, 1], 'k--', label='Random')
    plt.xlabel('False Positive Rate')
    plt.ylabel('True Positive Rate')
    plt.title('ROC Curves Comparison')
    plt.legend()
    plt.grid(True)
    plt.savefig(save_path)
    plt.close()

def main():
    """Main training function."""
    config = load_config()
    processed_dir = Path(config['data']['processed_dir'])
    models_dir = Path(config['model']['best_model_path']).parent
    ensure_dir(models_dir)
    
    print("Loading data...")
    (X_train, y_train, urls_train), (X_val, y_val, urls_val), (X_test, y_test, urls_test), preprocessor = load_data(processed_dir)
    
    print("Extracting handcrafted features...")
    X_train_features, X_val_features, X_test_features = extract_features_for_splits(
        urls_train, urls_val, urls_test
    )
    
    # Normalize features
    from sklearn.preprocessing import StandardScaler
    scaler = StandardScaler()
    X_train_features = scaler.fit_transform(X_train_features)
    X_val_features = scaler.transform(X_val_features)
    X_test_features = scaler.transform(X_test_features)
    
    # Save scaler
    with open(processed_dir / "feature_scaler.pkl", 'wb') as f:
        pickle.dump(scaler, f)
    
    vocab_size = preprocessor.vocab_size
    embedding_dim = config['model']['embedding_dim']
    max_length = config['model']['max_url_length']
    num_features = X_train_features.shape[1]
    
    # Train CNN model
    cnn_model, cnn_history = train_model(
        'cnn', X_train, X_train_features, y_train,
        X_val, X_val_features, y_val,
        vocab_size, embedding_dim, max_length, num_features, config
    )
    
    # Evaluate CNN
    print("\nEvaluating CNN model...")
    cnn_metrics = evaluate_model(cnn_model, X_test, X_test_features, y_test)
    print(f"CNN - Accuracy: {cnn_metrics['accuracy']:.4f}, Precision: {cnn_metrics['precision']:.4f}, "
          f"Recall: {cnn_metrics['recall']:.4f}, F1: {cnn_metrics['f1_score']:.4f}, "
          f"ROC-AUC: {cnn_metrics['roc_auc']:.4f}")
    
    # Train LSTM model
    lstm_model, lstm_history = train_model(
        'lstm', X_train, X_train_features, y_train,
        X_val, X_val_features, y_val,
        vocab_size, embedding_dim, max_length, num_features, config
    )
    
    # Evaluate LSTM
    print("\nEvaluating LSTM model...")
    lstm_metrics = evaluate_model(lstm_model, X_test, X_test_features, y_test)
    print(f"LSTM - Accuracy: {lstm_metrics['accuracy']:.4f}, Precision: {lstm_metrics['precision']:.4f}, "
          f"Recall: {lstm_metrics['recall']:.4f}, F1: {lstm_metrics['f1_score']:.4f}, "
          f"ROC-AUC: {lstm_metrics['roc_auc']:.4f}")
    
    # Compare models and select best
    print("\n" + "="*50)
    print("Model Comparison")
    print("="*50)
    
    comparison = {
        'CNN': cnn_metrics['accuracy'],
        'LSTM': lstm_metrics['accuracy']
    }
    
    best_model_name = max(comparison, key=comparison.get)
    best_model = cnn_model if best_model_name == 'CNN' else lstm_model
    best_metrics = cnn_metrics if best_model_name == 'CNN' else lstm_metrics
    
    print(f"\nBest Model: {best_model_name}")
    print(f"Best Accuracy: {best_metrics['accuracy']:.4f}")
    
    # Save best model
    best_model_path = Path(config['model']['best_model_path'])
    best_model.save(best_model_path)
    print(f"\nBest model saved to: {best_model_path}")
    
    # Save preprocessor and scaler paths in config
    import json
    model_info = {
        'best_model_type': best_model_name.lower(),
        'metrics': {
            'accuracy': float(best_metrics['accuracy']),
            'precision': float(best_metrics['precision']),
            'recall': float(best_metrics['recall']),
            'f1_score': float(best_metrics['f1_score']),
            'roc_auc': float(best_metrics['roc_auc'])
        },
        'cnn_metrics': {k: float(v) if isinstance(v, (np.float32, np.float64)) else v 
                        for k, v in cnn_metrics.items() if k not in ['predictions', 'probabilities']},
        'lstm_metrics': {k: float(v) if isinstance(v, (np.float32, np.float64)) else v 
                        for k, v in lstm_metrics.items() if k not in ['predictions', 'probabilities']}
    }
    
    with open(models_dir / "model_info.json", 'w') as f:
        json.dump(model_info, f, indent=2)
    
    # Plot results
    plot_training_history(cnn_history, 'CNN', models_dir / "cnn_training_history.png")
    plot_training_history(lstm_history, 'LSTM', models_dir / "lstm_training_history.png")
    plot_roc_curves(cnn_metrics, lstm_metrics, y_test, models_dir / "roc_curves.png")
    
    print("\nTraining complete!")
    print(f"Model comparison saved to: {models_dir / 'model_info.json'}")
    print(f"Training plots saved to: {models_dir}")

if __name__ == "__main__":
    main()

