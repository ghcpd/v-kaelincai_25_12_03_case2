"""
Custom exceptions for MNIST Inference Service.
"""


class ServiceException(Exception):
    """Base exception for service errors."""
    
    def __init__(self, message: str, code: str, details: dict = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}


class ValidationError(ServiceException):
    """Input validation failed."""
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, "VALIDATION_ERROR", details)


class ImageDecodingError(ServiceException):
    """Failed to decode image."""
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, "IMAGE_DECODING_ERROR", details)


class PreprocessingError(ServiceException):
    """Image preprocessing failed."""
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, "PREPROCESSING_ERROR", details)


class ModelInferenceError(ServiceException):
    """Model inference failed."""
    
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, "MODEL_INFERENCE_ERROR", details)


class TimeoutError(ServiceException):
    """Operation timed out."""
    
    def __init__(self, message: str, timeout_ms: int):
        super().__init__(
            message,
            "TIMEOUT_ERROR",
            {"timeout_ms": timeout_ms}
        )


class CircuitBreakerOpenError(ServiceException):
    """Circuit breaker is open."""
    
    def __init__(self):
        super().__init__(
            "Service temporarily unavailable due to repeated failures",
            "CIRCUIT_BREAKER_OPEN",
            {"retry_after_seconds": 30}
        )
