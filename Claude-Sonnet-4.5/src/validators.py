"""
Input validation for MNIST Inference Service.
"""

import base64
import hashlib
from io import BytesIO
from typing import Tuple

from PIL import Image

from .config import config, preprocessing_config
from .exceptions import ValidationError, ImageDecodingError
from .logger import logger


class InputValidator:
    """Validates incoming prediction requests."""
    
    @staticmethod
    def validate_and_decode_image(image_base64: str) -> Tuple[bytes, str]:
        """
        Validate and decode base64 image.
        
        Args:
            image_base64: Base64-encoded image string
            
        Returns:
            Tuple of (image_bytes, image_hash)
            
        Raises:
            ValidationError: If validation fails
            ImageDecodingError: If decoding fails
        """
        # Validate input type
        if not isinstance(image_base64, str):
            raise ValidationError(
                "Image must be a base64-encoded string",
                {"received_type": type(image_base64).__name__}
            )
        
        # Validate not empty
        if not image_base64.strip():
            raise ValidationError("Image string is empty")
        
        # Decode base64
        try:
            image_bytes = base64.b64decode(image_base64)
        except Exception as e:
            logger.error("base64_decode_failed", error=e)
            raise ImageDecodingError(
                "Failed to decode base64 image",
                {"error": str(e)}
            )
        
        # Validate size
        size_bytes = len(image_bytes)
        if size_bytes > config.max_image_size_bytes:
            raise ValidationError(
                f"Image size exceeds maximum allowed size",
                {
                    "size_bytes": size_bytes,
                    "max_size_bytes": config.max_image_size_bytes
                }
            )
        
        # Validate minimum size
        if size_bytes < 50:  # Minimum for small test images (e.g., 28x28 PNGs)
            raise ValidationError(
                "Image size too small to be a valid image",
                {"size_bytes": size_bytes}
            )
        
        # Try to open as image to validate format
        try:
            img = Image.open(BytesIO(image_bytes))
            img_format = img.format
            
            # Validate format
            if img_format not in config.allowed_image_formats:
                raise ValidationError(
                    f"Unsupported image format: {img_format}",
                    {
                        "received_format": img_format,
                        "allowed_formats": list(config.allowed_image_formats)
                    }
                )
            
            # Validate dimensions
            width, height = img.size
            if width < preprocessing_config.min_image_dimension or \
               height < preprocessing_config.min_image_dimension:
                raise ValidationError(
                    "Image dimensions too small",
                    {
                        "width": width,
                        "height": height,
                        "min_dimension": preprocessing_config.min_image_dimension
                    }
                )
            
            if width > preprocessing_config.max_image_dimension or \
               height > preprocessing_config.max_image_dimension:
                raise ValidationError(
                    "Image dimensions too large",
                    {
                        "width": width,
                        "height": height,
                        "max_dimension": preprocessing_config.max_image_dimension
                    }
                )
            
        except ValidationError:
            raise
        except Exception as e:
            logger.error("image_validation_failed", error=e)
            raise ImageDecodingError(
                "Failed to validate image format",
                {"error": str(e)}
            )
        
        # Generate hash for idempotency/caching
        image_hash = hashlib.sha256(image_bytes).hexdigest()
        
        logger.info(
            "image_validated",
            size_bytes=size_bytes,
            image_hash=image_hash[:16],  # Truncate for readability
            format=img_format,
            dimensions=f"{width}x{height}"
        )
        
        return image_bytes, image_hash
    
    @staticmethod
    def validate_request_options(options: dict) -> dict:
        """
        Validate and normalize request options.
        
        Args:
            options: Request options dict
            
        Returns:
            Normalized options dict
            
        Raises:
            ValidationError: If validation fails
        """
        normalized = {}
        
        # Validate top_k
        if "top_k" in options:
            top_k = options["top_k"]
            if not isinstance(top_k, int):
                raise ValidationError(
                    "top_k must be an integer",
                    {"received_type": type(top_k).__name__}
                )
            if top_k < 1 or top_k > 10:
                raise ValidationError(
                    "top_k must be between 1 and 10",
                    {"received_value": top_k}
                )
            normalized["top_k"] = top_k
        else:
            normalized["top_k"] = 1  # Default
        
        # Validate min_confidence
        if "min_confidence" in options:
            min_conf = options["min_confidence"]
            if not isinstance(min_conf, (int, float)):
                raise ValidationError(
                    "min_confidence must be a number",
                    {"received_type": type(min_conf).__name__}
                )
            if min_conf < 0.0 or min_conf > 1.0:
                raise ValidationError(
                    "min_confidence must be between 0.0 and 1.0",
                    {"received_value": min_conf}
                )
            normalized["min_confidence"] = float(min_conf)
        else:
            normalized["min_confidence"] = 0.0  # Default
        
        return normalized
