"""
Unit tests for individual components.
"""

import base64
import sys
from pathlib import Path

import pytest
import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.validators import InputValidator
from src.preprocessor import ImagePreprocessor
from src.exceptions import ValidationError, ImageDecodingError


class TestInputValidator:
    """Unit tests for InputValidator."""
    
    def setup_method(self):
        self.validator = InputValidator()
    
    def test_valid_base64_decodes_successfully(self):
        """Test that valid base64 image decodes successfully."""
        # Create a simple 28x28 PNG (MNIST size)
        from PIL import Image
        import io
        
        # Create minimal MNIST-sized image
        img = Image.new('L', (28, 28), color=0)
        img_bytes_io = io.BytesIO()
        img.save(img_bytes_io, format='PNG')
        png_bytes = img_bytes_io.getvalue()
        
        base64_str = base64.b64encode(png_bytes).decode('utf-8')
        
        image_bytes, image_hash = self.validator.validate_and_decode_image(base64_str)
        
        assert isinstance(image_bytes, bytes)
        assert isinstance(image_hash, str)
        assert len(image_hash) == 64  # SHA256 hash length in hex (truncated to 16 in logs)
    
    def test_invalid_base64_raises_error(self):
        """Test that invalid base64 raises ImageDecodingError."""
        with pytest.raises(ImageDecodingError):
            self.validator.validate_and_decode_image("NOT_VALID_BASE64!!!")
    
    def test_empty_string_raises_error(self):
        """Test that empty string raises ValidationError."""
        with pytest.raises(ValidationError):
            self.validator.validate_and_decode_image("")
    
    def test_non_string_input_raises_error(self):
        """Test that non-string input raises ValidationError."""
        with pytest.raises(ValidationError):
            self.validator.validate_and_decode_image(12345)
    
    def test_options_validation_top_k(self):
        """Test top_k option validation."""
        # Valid top_k
        result = self.validator.validate_request_options({"top_k": 5})
        assert result["top_k"] == 5
        
        # Invalid top_k (too large)
        with pytest.raises(ValidationError):
            self.validator.validate_request_options({"top_k": 20})
        
        # Invalid top_k (negative)
        with pytest.raises(ValidationError):
            self.validator.validate_request_options({"top_k": 0})
    
    def test_options_validation_min_confidence(self):
        """Test min_confidence option validation."""
        # Valid min_confidence
        result = self.validator.validate_request_options({"min_confidence": 0.5})
        assert result["min_confidence"] == 0.5
        
        # Invalid min_confidence (too large)
        with pytest.raises(ValidationError):
            self.validator.validate_request_options({"min_confidence": 1.5})
        
        # Invalid min_confidence (negative)
        with pytest.raises(ValidationError):
            self.validator.validate_request_options({"min_confidence": -0.1})


class TestImagePreprocessor:
    """Unit tests for ImagePreprocessor."""
    
    def setup_method(self):
        self.preprocessor = ImagePreprocessor()
    
    def test_preprocessing_normalizes_pixels(self):
        """Test that preprocessing normalizes pixel values to [0, 1]."""
        # Create a simple 28x28 test image (all white)
        from PIL import Image
        from io import BytesIO
        
        img = Image.new('L', (28, 28), color=255)
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes = img_bytes.getvalue()
        
        features, metadata = self.preprocessor.preprocess(img_bytes)
        
        # Verify shape
        assert features.shape == (784,)
        
        # Verify normalization
        assert metadata["normalized"] is True
        assert metadata["pixel_max"] <= 1.0
        assert metadata["pixel_min"] >= 0.0
        
        # For all-white image, should be close to 1.0
        assert features.max() > 0.99
    
    def test_preprocessing_handles_different_sizes(self):
        """Test that images of different sizes are resized correctly."""
        from PIL import Image
        from io import BytesIO
        
        # Create 100x100 image
        img = Image.new('L', (100, 100), color=128)
        img_bytes = BytesIO()
        img.save(img_bytes, format='PNG')
        img_bytes = img_bytes.getvalue()
        
        features, metadata = self.preprocessor.preprocess(img_bytes)
        
        # Should be resized to 28x28 = 784 pixels
        assert features.shape == (784,)
        assert metadata["target_size"] == (28, 28)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
