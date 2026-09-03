"""CNN model architecture for phishing detection."""
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent.parent))
from src.utils import load_config

def build_cnn_model(vocab_size, embedding_dim, max_length, num_features=20):
    """Build CNN model for phishing detection."""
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
    
    # Multiple Conv1D layers with different kernel sizes
    conv1 = layers.Conv1D(filters=64, kernel_size=3, activation='relu', padding='same')(embedding)
    conv1 = layers.MaxPooling1D(pool_size=2)(conv1)
    
    conv2 = layers.Conv1D(filters=128, kernel_size=5, activation='relu', padding='same')(conv1)
    conv2 = layers.MaxPooling1D(pool_size=2)(conv2)
    
    conv3 = layers.Conv1D(filters=256, kernel_size=7, activation='relu', padding='same')(conv2)
    conv3 = layers.GlobalMaxPooling1D()(conv3)
    
    # Input for handcrafted features
    feature_input = layers.Input(shape=(num_features,), name='feature_input')
    
    # Dense layer for features
    feature_dense = layers.Dense(64, activation='relu')(feature_input)
    feature_dense = layers.Dropout(0.3)(feature_dense)
    
    # Concatenate CNN output with feature output
    concatenated = layers.concatenate([conv3, feature_dense])
    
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
    """Compile the CNN model."""
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss='binary_crossentropy',
        metrics=['accuracy', keras.metrics.Precision(name='precision'), keras.metrics.Recall(name='recall')]
    )
    return model

