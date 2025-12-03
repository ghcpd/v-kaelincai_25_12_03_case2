"""
Model inference engine with circuit breaker protection.
"""

import time
from typing import List, Tuple
from dataclasses import dataclass

import numpy as np

from .config import config
from .exceptions import ModelInferenceError, CircuitBreakerOpenError
from .logger import logger


@dataclass
class Prediction:
    """Single prediction result."""
    digit: int
    confidence: float


class CircuitBreaker:
    """Circuit breaker pattern implementation."""
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
    
    def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection."""
        if self.state == "OPEN":
            # Check if recovery timeout has elapsed
            if time.time() - self.last_failure_time >= self.recovery_timeout:
                logger.info("circuit_breaker_half_open")
                self.state = "HALF_OPEN"
            else:
                logger.warning("circuit_breaker_open", failure_count=self.failure_count)
                raise CircuitBreakerOpenError()
        
        try:
            result = func(*args, **kwargs)
            
            # Success - reset circuit breaker
            if self.state == "HALF_OPEN":
                logger.info("circuit_breaker_closed")
                self.state = "CLOSED"
                self.failure_count = 0
            
            return result
            
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                self.state = "OPEN"
                logger.error(
                    "circuit_breaker_opened",
                    failure_count=self.failure_count,
                    threshold=self.failure_threshold
                )
            
            raise e


class InferenceEngine:
    """Model inference engine with reliability patterns."""
    
    def __init__(self, model_path: str):
        """
        Initialize inference engine.
        
        Args:
            model_path: Path to model weights file (.npy)
        """
        self.model_path = model_path
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=config.circuit_breaker_failure_threshold,
            recovery_timeout=config.circuit_breaker_recovery_timeout_s
        )
        
        # Load model weights
        self._load_model()
        
        logger.info(
            "inference_engine_initialized",
            model_path=model_path,
            input_shape=config.expected_input_shape,
            output_classes=config.expected_output_classes
        )
    
    def _load_model(self):
        """Load model weights from file."""
        try:
            weights = np.load(self.model_path, allow_pickle=True).item()
            
            self.w1 = weights['w1']  # 784 x 128
            self.b1 = weights['b1']  # 128
            self.w2 = weights['w2']  # 128 x 10
            self.b2 = weights['b2']  # 10
            
            # Validate shapes
            assert self.w1.shape == (784, 128), f"Invalid w1 shape: {self.w1.shape}"
            assert self.b1.shape == (128,), f"Invalid b1 shape: {self.b1.shape}"
            assert self.w2.shape == (128, 10), f"Invalid w2 shape: {self.w2.shape}"
            assert self.b2.shape == (10,), f"Invalid b2 shape: {self.b2.shape}"
            
            logger.info("model_loaded_successfully")
            
        except Exception as e:
            logger.error("model_load_failed", error=e)
            raise ModelInferenceError(
                f"Failed to load model from {self.model_path}: {str(e)}",
                {"model_path": self.model_path}
            )
    
    def _relu(self, x: np.ndarray) -> np.ndarray:
        """ReLU activation function."""
        return np.maximum(0, x)
    
    def _softmax(self, x: np.ndarray) -> np.ndarray:
        """Softmax activation function with numerical stability."""
        exp_x = np.exp(x - np.max(x))
        return exp_x / np.sum(exp_x)
    
    def _predict_internal(
        self,
        features: np.ndarray,
        top_k: int = 1
    ) -> List[Prediction]:
        """
        Internal prediction method (without circuit breaker).
        
        Args:
            features: Preprocessed image features (784,)
            top_k: Number of top predictions to return
            
        Returns:
            List of Prediction objects sorted by confidence
        """
        start_time = time.time()
        
        try:
            # Validate input shape
            if features.shape != config.expected_input_shape:
                raise ModelInferenceError(
                    "Invalid input shape",
                    {
                        "expected": config.expected_input_shape,
                        "received": features.shape
                    }
                )
            
            # Check for NaN/Inf
            if np.any(np.isnan(features)) or np.any(np.isinf(features)):
                raise ModelInferenceError(
                    "Input contains NaN or Inf values",
                    {
                        "nan_count": int(np.sum(np.isnan(features))),
                        "inf_count": int(np.sum(np.isinf(features)))
                    }
                )
            
            # Forward pass - Layer 1
            z1 = np.dot(features, self.w1) + self.b1
            a1 = self._relu(z1)
            
            # Forward pass - Layer 2
            z2 = np.dot(a1, self.w2) + self.b2
            probabilities = self._softmax(z2)
            
            # Check for NaN in output
            if np.any(np.isnan(probabilities)):
                raise ModelInferenceError("Model produced NaN outputs")
            
            # Get top-k predictions
            top_k = min(top_k, len(probabilities))
            top_indices = np.argsort(probabilities)[::-1][:top_k]
            
            predictions = [
                Prediction(
                    digit=int(idx),
                    confidence=float(probabilities[idx])
                )
                for idx in top_indices
            ]
            
            inference_time_ms = (time.time() - start_time) * 1000
            
            logger.info(
                "inference_completed",
                top_prediction=predictions[0].digit,
                confidence=round(predictions[0].confidence, 4),
                inference_time_ms=round(inference_time_ms, 2)
            )
            
            return predictions
            
        except ModelInferenceError:
            raise
        except Exception as e:
            logger.error("inference_failed", error=e)
            raise ModelInferenceError(
                f"Unexpected error during inference: {str(e)}",
                {"error_type": type(e).__name__}
            )
    
    def predict(
        self,
        features: np.ndarray,
        top_k: int = 1
    ) -> List[Prediction]:
        """
        Predict digit from preprocessed features.
        
        Args:
            features: Preprocessed image features (784,)
            top_k: Number of top predictions to return
            
        Returns:
            List of Prediction objects sorted by confidence
            
        Raises:
            ModelInferenceError: If inference fails
            CircuitBreakerOpenError: If circuit breaker is open
        """
        return self.circuit_breaker.call(
            self._predict_internal,
            features,
            top_k
        )
