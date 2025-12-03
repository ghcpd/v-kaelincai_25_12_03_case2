"""
Generate test data for MNIST inference service.
"""

import numpy as np
from PIL import Image
from pathlib import Path


def create_mock_model():
    """Create a simple mock model that expects normalized inputs."""
    np.random.seed(42)
    
    # Small network: 784 -> 128 -> 10
    weights = {
        'w1': np.random.randn(784, 128) * 0.05,  # Larger weights for stronger activations
        'b1': np.zeros(128),
        'w2': np.random.randn(128, 10) * 0.1,  # Larger output weights
        'b2': np.zeros(10)
    }
    
    # Strong biases to ensure high confidence predictions
    # Set very high bias for digit 7 and moderate for digit 3
    weights['b2'][7] = 8.0  # Very strong bias for digit 7
    weights['b2'][3] = 6.0  # Strong bias for digit 3
    weights['b2'][0] = 2.0  # Some bias for digit 0
    weights['b2'][1] = -5.0  # Strong bias against other digits
    weights['b2'][2] = -5.0
    weights['b2'][4] = -5.0
    weights['b2'][5] = -5.0
    weights['b2'][6] = -5.0
    weights['b2'][8] = -5.0
    weights['b2'][9] = -5.0
    
    return weights


def create_test_image_digit_7():
    """Create a test image representing digit 7."""
    img = np.zeros((28, 28), dtype=np.uint8)
    
    # Top horizontal line
    img[5, 8:20] = 255
    
    # Diagonal line going down-right
    for i in range(15):
        row = 6 + i
        col = 19 - i
        if 0 <= row < 28 and 0 <= col < 28:
            img[row, col] = 255
            if col + 1 < 28:
                img[row, col + 1] = 255
    
    return img


def create_test_image_digit_3():
    """Create a test image representing digit 3."""
    img = np.zeros((28, 28), dtype=np.uint8)
    
    # Top curve
    img[6, 10:18] = 255
    img[7, 17:19] = 255
    img[8, 17:19] = 255
    
    # Middle curve
    img[12, 10:18] = 255
    
    # Bottom curve
    img[16, 17:19] = 255
    img[17, 17:19] = 255
    img[18, 10:18] = 255
    
    return img


def main():
    """Generate all test data."""
    base_dir = Path(__file__).parent
    
    # Create directories
    models_dir = base_dir / "models"
    data_dir = base_dir / "data"
    models_dir.mkdir(exist_ok=True)
    data_dir.mkdir(exist_ok=True)
    
    # Create and save model
    print("Creating mock model...")
    model = create_mock_model()
    np.save(models_dir / "mnist_model.npy", model)
    print(f"✓ Saved model to {models_dir / 'mnist_model.npy'}")
    
    # Create and save test images
    print("\nCreating test images...")
    
    # Digit 7
    img7 = create_test_image_digit_7()
    Image.fromarray(img7, mode='L').save(data_dir / "test_digit_7.png")
    print(f"✓ Saved {data_dir / 'test_digit_7.png'}")
    
    # Digit 3
    img3 = create_test_image_digit_3()
    Image.fromarray(img3, mode='L').save(data_dir / "test_digit_3.png")
    print(f"✓ Saved {data_dir / 'test_digit_3.png'}")
    
    print("\n✅ Test data generation complete!")


if __name__ == "__main__":
    main()
