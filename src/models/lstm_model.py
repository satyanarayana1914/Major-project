"""LSTM model architecture for phishing detection."""
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent.parent))
from src.utils import load_config

def build_lstm_model(vocab_size, embedding_dim, max_length, num_features=20):
    """Build LSTM/BiLSTM model for phishing detection."""
    config = load_config()
    
    # Input for character sequences
    url_input = layers.Input(shape=(max_length,), name='url_input')
    
    # Embedding layer
    embedding = layers.Embedding(
        input_dim=vocab_size,
        output_dim=embedding_dim,
        input_length=max_length,
        name='embedding'
    )(url_input)
    
    # Bidirectional LSTM layers
    lstm1 = layers.Bidirectional(
        layers.LSTM(128, return_sequences=True, dropout=0.3, recurrent_dropout=0.3)
    )(embedding)
    
    lstm2 = layers.Bidirectional(
        layers.LSTM(64, return_sequences=False, dropout=0.3, recurrent_dropout=0.3)
    )(lstm1)
    
    # Input for handcrafted features
    feature_input = layers.Input(shape=(num_features,), name='feature_input')
    
    # Dense layer for features
    feature_dense = layers.Dense(64, activation='relu')(feature_input)
    feature_dense = layers.Dropout(0.3)(feature_dense)
    
    # Concatenate LSTM output with feature output
    concatenated = layers.concatenate([lstm2, feature_dense])
    
    # Fully connected layers
    dense1 = layers.Dense(256, activation='relu')(concatenated)
    dense1 = layers.Dropout(0.5)(dense1)
    
    dense2 = layers.Dense(128, activation='relu')(dense1)
    dense2 = layers.Dropout(0.3)(dense2)
    
    # Output layer
    output = layers.Dense(1, activation='sigmoid', name='output')(dense2)
    
    # Create model
    model = keras.Model(inputs=[url_input, feature_input], outputs=output)
    
    return model

def compile_model(model):
    """Compile the LSTM model."""
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss='binary_crossentropy',
        metrics=['accuracy', keras.metrics.Precision(name='precision'), keras.metrics.Recall(name='recall')]
    )
    return model

