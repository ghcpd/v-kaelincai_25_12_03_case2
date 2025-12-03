"""
Configuration management for MNIST Inference Service.
"""

from dataclasses import dataclass
from typing import Optional
import os


@dataclass
class ServiceConfig:
    """Service-level configuration."""
    
    service_name: str = "mnist-inference-v2"
    version: str = "2.0.0"
    environment: str = os.getenv("ENVIRONMENT", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Timeout configuration (milliseconds)
    request_timeout_ms: int = 5000
    preprocessing_timeout_ms: int = 1000
    inference_timeout_ms: int = 3000
    
    # Retry configuration
    max_retries: int = 3
    retry_backoff_base_ms: int = 100
    
    # Circuit breaker configuration
    circuit_breaker_failure_threshold: int = 5
    circuit_breaker_recovery_timeout_s: int = 30
    
    # Input validation
    max_image_size_bytes: int = 1_048_576  # 1MB
    allowed_image_formats: tuple = ("PNG", "JPEG", "BMP", "GIF")
    
    # Model configuration
    model_path: str = os.getenv("MODEL_PATH", "models/mnist_model.npy")
    expected_input_shape: tuple = (784,)
    expected_output_classes: int = 10
    
    # Cache configuration (optional)
    enable_cache: bool = os.getenv("ENABLE_CACHE", "false").lower() == "true"
    cache_ttl_seconds: int = 3600


@dataclass
class PreprocessingConfig:
    """Image preprocessing configuration."""
    
    target_size: tuple = (28, 28)
    color_mode: str = "L"  # Grayscale
    
    # CRITICAL: Normalization parameters
    normalize: bool = True
    normalization_factor: float = 255.0
    expected_pixel_range: tuple = (0.0, 1.0)
    
    # Validation thresholds
    min_image_dimension: int = 8
    max_image_dimension: int = 1024


# Global configuration instance
config = ServiceConfig()
preprocessing_config = PreprocessingConfig()
