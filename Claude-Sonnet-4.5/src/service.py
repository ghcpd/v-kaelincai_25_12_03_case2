"""
Main prediction service orchestrating all components.
"""

import time
import uuid
from typing import Dict, Any
from dataclasses import dataclass, asdict

from .config import config
from .logger import logger, set_request_context, clear_request_context
from .validators import InputValidator
from .preprocessor import ImagePreprocessor
from .inference import InferenceEngine, Prediction
from .exceptions import ServiceException


@dataclass
class PredictionResponse:
    """Structured prediction response."""
    request_id: str
    predictions: list
    metadata: dict


class PredictionService:
    """Main service orchestrating prediction pipeline."""
    
    def __init__(self, model_path: str):
        """
        Initialize prediction service.
        
        Args:
            model_path: Path to model weights file
        """
        self.validator = InputValidator()
        self.preprocessor = ImagePreprocessor()
        self.inference_engine = InferenceEngine(model_path)
        
        logger.info(
            "prediction_service_initialized",
            model_path=model_path,
            version=config.version
        )
    
    def predict(
        self,
        image_base64: str,
        request_id: str = None,
        options: dict = None
    ) -> Dict[str, Any]:
        """
        Predict digit from base64-encoded image.
        
        Args:
            image_base64: Base64-encoded image string
            request_id: Optional request ID for tracking
            options: Optional request options (top_k, min_confidence)
            
        Returns:
            Prediction response dictionary
            
        Raises:
            ServiceException: If any stage fails
        """
        # Generate request ID if not provided
        if request_id is None:
            request_id = str(uuid.uuid4())
        
        # Set logging context
        set_request_context(request_id)
        
        start_time = time.time()
        
        try:
            logger.info("prediction_request_received")
            
            # Validate and normalize options
            options = options or {}
            normalized_options = self.validator.validate_request_options(options)
            top_k = normalized_options["top_k"]
            min_confidence = normalized_options["min_confidence"]
            
            # Stage 1: Validate and decode image
            logger.info("stage_validation_started")
            image_bytes, image_hash = self.validator.validate_and_decode_image(
                image_base64
            )
            logger.info("stage_validation_completed", image_hash=image_hash[:16])
            
            # Stage 2: Preprocess image
            logger.info("stage_preprocessing_started")
            features, preprocessing_metadata = self.preprocessor.preprocess(
                image_bytes
            )
            logger.info("stage_preprocessing_completed")
            
            # Stage 3: Run inference
            logger.info("stage_inference_started")
            predictions = self.inference_engine.predict(features, top_k)
            logger.info("stage_inference_completed")
            
            # Filter by min_confidence
            filtered_predictions = [
                p for p in predictions
                if p.confidence >= min_confidence
            ]
            
            if not filtered_predictions:
                logger.warning(
                    "no_predictions_above_threshold",
                    min_confidence=min_confidence,
                    max_confidence=predictions[0].confidence if predictions else 0
                )
                filtered_predictions = predictions[:1]  # Return at least one
            
            # Build response
            total_latency_ms = (time.time() - start_time) * 1000
            
            response = {
                "request_id": request_id,
                "predictions": [
                    {"digit": p.digit, "confidence": round(p.confidence, 6)}
                    for p in filtered_predictions
                ],
                "metadata": {
                    "model_version": config.version,
                    "inference_time_ms": round(total_latency_ms, 2),
                    "image_hash": f"sha256:{image_hash[:16]}...",
                    "preprocessing": {
                        "normalized": preprocessing_metadata.get("normalized", False),
                        "pixel_range": [
                            preprocessing_metadata.get("pixel_min", 0),
                            preprocessing_metadata.get("pixel_max", 0)
                        ]
                    }
                }
            }
            
            logger.info(
                "prediction_request_completed",
                total_latency_ms=round(total_latency_ms, 2),
                top_prediction=filtered_predictions[0].digit,
                top_confidence=filtered_predictions[0].confidence
            )
            
            return response
            
        except ServiceException as e:
            logger.error(
                "prediction_request_failed",
                error_code=e.code,
                error_message=e.message,
                error=e
            )
            
            # Build error response
            error_response = {
                "request_id": request_id,
                "error": {
                    "code": e.code,
                    "message": e.message,
                    "details": e.details
                },
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            }
            
            return error_response
            
        finally:
            clear_request_context()
