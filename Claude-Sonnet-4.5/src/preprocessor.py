"""
Image preprocessing pipeline with CRITICAL normalization fix.
"""

import time
from io import BytesIO
from typing import Tuple

import numpy as np
from PIL import Image

from .config import preprocessing_config
from .exceptions import PreprocessingError
from .logger import logger


class ImagePreprocessor:
    """
    Preprocesses images for MNIST model inference.
    
    CRITICAL FIX: This implementation includes pixel normalization
    that was missing in the legacy system (v1.1).
    """
    
    def __init__(self):
        self.config = preprocessing_config
    
    def preprocess(self, image_bytes: bytes) -> Tuple[np.ndarray, dict]:
        """
        Preprocess image bytes into model input format.
        
        Args:
            image_bytes: Raw image bytes
            
        Returns:
            Tuple of (preprocessed_array, metadata)
            
        Raises:
            PreprocessingError: If preprocessing fails
        """
        start_time = time.time()
        
        try:
            # Load image from bytes
            img = Image.open(BytesIO(image_bytes))
            original_size = img.size
            original_mode = img.mode
            
            logger.debug(
                "image_loaded",
                original_size=f"{original_size[0]}x{original_size[1]}",
                original_mode=original_mode
            )
            
            # Convert to grayscale
            if img.mode != self.config.color_mode:
                img = img.convert(self.config.color_mode)
                logger.debug("image_converted_to_grayscale")
            
            # Resize to target size
            if img.size != self.config.target_size:
                img = img.resize(self.config.target_size, Image.Resampling.LANCZOS)
                logger.debug(
                    "image_resized",
                    target_size=f"{self.config.target_size[0]}x{self.config.target_size[1]}"
                )
            
            # Convert to numpy array
            img_array = np.array(img, dtype=np.float32)
            
            # CRITICAL FIX: Normalize pixel values to [0, 1] range
            # This was MISSING in legacy v1.1, causing all predictions to fail
            if self.config.normalize:
                img_array = img_array / self.config.normalization_factor
                logger.debug(
                    "image_normalized",
                    normalization_factor=self.config.normalization_factor,
                    pixel_range=f"[{img_array.min():.2f}, {img_array.max():.2f}]"
                )
            
            # Validate normalized range
            if self.config.normalize:
                if img_array.min() < self.config.expected_pixel_range[0] or \
                   img_array.max() > self.config.expected_pixel_range[1]:
                    raise PreprocessingError(
                        "Normalized pixel values out of expected range",
                        {
                            "expected_range": self.config.expected_pixel_range,
                            "actual_range": (float(img_array.min()), float(img_array.max()))
                        }
                    )
            
            # Flatten to 1D array
            img_flat = img_array.flatten()
            
            # Validate shape
            if img_flat.shape[0] != 784:  # 28x28 = 784
                raise PreprocessingError(
                    "Unexpected flattened array shape",
                    {
                        "expected_shape": (784,),
                        "actual_shape": img_flat.shape
                    }
                )
            
            preprocessing_time_ms = (time.time() - start_time) * 1000
            
            metadata = {
                "original_size": original_size,
                "target_size": self.config.target_size,
                "normalized": self.config.normalize,
                "pixel_min": float(img_flat.min()),
                "pixel_max": float(img_flat.max()),
                "pixel_mean": float(img_flat.mean()),
                "preprocessing_time_ms": round(preprocessing_time_ms, 2)
            }
            
            logger.info("preprocessing_completed", **metadata)
            
            return img_flat, metadata
            
        except PreprocessingError:
            raise
        except Exception as e:
            logger.error("preprocessing_failed", error=e)
            raise PreprocessingError(
                f"Unexpected error during preprocessing: {str(e)}",
                {"error_type": type(e).__name__}
            )
