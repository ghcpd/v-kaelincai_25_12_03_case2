# Known Issue - v1.1 Preprocessing Regression

## 🐛 问题总结

**问题类型**：预处理回归 (Preprocessing Regression)  
**严重程度**：高 - 导致所有预测失效  
**影响范围**：`MNISTClassifier` 的所有 `predict()` 和 `predict_with_confidence()` 调用  
**引入版本**：v1.1.0  
**状态**：🔴 待修复

---

## 📋 问题描述

在 v1.0 到 v1.1 的升级过程中，`preprocess_image()` 方法中**意外移除了像素归一化步骤**，导致输入到神经网络的图像像素值范围从 `[0, 1]` 变为 `[0, 255]`，这与模型训练时的输入尺度不匹配。

### 代码对比

#### ✅ v1.0 (正确实现)
```python
def preprocess_image(self, image_path):
    img = Image.open(image_path).convert('L')
    if img.size != (28, 28):
        img = img.resize((28, 28), Image.Resampling.LANCZOS)
    
    img = np.array(img)
    img = img / 255.0  # ✅ 归一化到 [0, 1]
    img = img.flatten()
    
    return img
```

#### ❌ v1.1 (回归 bug)
```python
def preprocess_image(self, image_path):
    img = Image.open(image_path).convert('L')
    if img.size != (28, 28):
        img = img.resize((28, 28), Image.Resampling.LANCZOS)
    
    img = np.array(img)
    # ❌ 缺失：img = img / 255.0
    img = img.flatten()
    
    return img
```

---

## 🔍 根因分析

### 1. 技术根因
- **模型期望**：训练时使用归一化的像素值 `[0, 1]`
- **实际输入**：v1.1 提供未归一化的像素值 `[0, 255]`
- **输入尺度差异**：255 倍偏差
- **影响**：
  - 神经网络激活值异常
  - Softmax 输出分布失真
  - 预测结果完全错误

### 2. 数值影响示例

假设某个像素值在训练时为 `1.0`（白色）：

```python
# 正确（v1.0）
pixel_value = 255 / 255.0 = 1.0
weight = 0.01
activation = pixel_value * weight = 0.01  # 正常范围

# 错误（v1.1）
pixel_value = 255  # 未归一化
weight = 0.01
activation = pixel_value * weight = 2.55  # 放大 255 倍！
```

### 3. 涉及位置
- **文件**：`src/mnist_classifier.py`
- **类**：`MNISTClassifier`
- **方法**：`preprocess_image()`
- **行号**：约第 45-48 行（`np.array(img)` 之后）

---

## 📊 问题影响

### 测试失败情况

| 测试名称 | 失败原因 | 预期 | 实际 |
|---------|---------|------|------|
| `test_predict_digit_7_basic` | 预测错误 | `7` | `1` 或其他 |
| `test_predict_digit_7_with_confidence` | 置信度异常 | 高置信度 | 低/错误置信度 |
| `test_preprocessing_output_range` | 输出范围错误 | `max ≤ 1.0` | `max = 255.0` |
| `test_batch_prediction_consistency` | 预测不稳定 | 一致预测 | 错误预测 |
| `test_predict_digit_3_basic` | 预测错误 | `3` | 其他数字 |

### 实际表现
```
预测 test_digit_7.png (真实标签: 7)
├─ v1.0: ✅ 输出 7 (置信度 0.89)
└─ v1.1: ❌ 输出 1 (置信度 0.23) - REGRESSION!
```

---

## 🧪 复现方法

### 最小复现脚本
```python
import numpy as np
from src.mnist_classifier import MNISTClassifier

classifier = MNISTClassifier('models/mnist_model.npy')

# 测试预处理输出范围
preprocessed = classifier.preprocess_image('data/test_digit_7.png')
print(f"Max pixel value: {np.max(preprocessed)}")
# 预期: 1.0
# 实际: 255.0 ❌

# 测试预测
prediction = classifier.predict('data/test_digit_7.png')
print(f"Prediction: {prediction}")
# 预期: 7
# 实际: 1 或其他 ❌
```

### 自动化测试复现
```powershell
pytest tests/test_regression.py::TestDigitPredictionRegression::test_preprocessing_output_range -v
```

---

## 🔧 修复思路

### 修复方案
1. **定位代码**：打开 `src/mnist_classifier.py`，找到 `preprocess_image()` 方法
2. **添加归一化**：在 `img = np.array(img)` 之后、`img.flatten()` 之前添加一行：
   ```python
   img = img / 255.0
   ```
3. **验证修复**：运行测试套件，确保所有测试通过：
   ```powershell
   pytest tests/test_regression.py -v
   ```

### 预期结果（修复后）
```
tests/test_regression.py::TestDigitPredictionRegression::test_predict_digit_7_basic PASSED
tests/test_regression.py::TestDigitPredictionRegression::test_predict_digit_7_with_confidence PASSED
tests/test_regression.py::TestDigitPredictionRegression::test_preprocessing_output_range PASSED
tests/test_regression.py::TestDigitPredictionRegression::test_batch_prediction_consistency PASSED
tests/test_regression.py::TestDigitPredictionRegression::test_predict_digit_3_basic PASSED
```

---

## ⚠️ 防范措施

### 为什么会发生？
- 重构/清理代码时误删关键行
- 缺少单元测试覆盖预处理步骤
- Code review 未捕获到变更

### 未来预防
1. **测试覆盖**：
   - ✅ 为预处理函数添加单元测试
   - ✅ 验证输出值的范围和分布
   
2. **代码审查**：
   - 🔍 重点检查数据预处理相关代码
   - 🔍 标注关键归一化步骤（添加注释）

3. **文档**：
   - 📝 在代码中明确注释归一化的必要性
   - 📝 在文档中说明模型对输入的期望

### 改进建议
```python
def preprocess_image(self, image_path):
    """Load and preprocess image for prediction.
    
    CRITICAL: Model was trained on normalized [0, 1] pixel values.
    Always divide by 255.0 before feeding to the network.
    """
    img = Image.open(image_path).convert('L')
    if img.size != (28, 28):
        img = img.resize((28, 28), Image.Resampling.LANCZOS)
    
    img = np.array(img)
    
    # REQUIRED: Normalize to [0, 1] range (model expects this)
    img = img / 255.0
    
    img = img.flatten()
    return img
```

---

## 📈 影响评估

### 严重程度：🔴 高
- **功能性**：所有预测功能完全失效
- **数据**：无数据丢失
- **安全性**：无安全风险
- **用户体验**：严重 - 所有用户受影响

### 波及范围
- ✅ 仅影响 v1.1.0
- ✅ v1.0.0 不受影响
- ✅ 模型文件无需变更
- ✅ 仅需修改一行代码

---

## 🎯 总结

这是一个**简单但影响重大**的回归 bug，由单行代码缺失引起。

**关键教训**：
1. 数据预处理是深度学习流程中的关键环节
2. 输入尺度必须与模型训练时保持一致
3. 预处理逻辑应有充分的单元测试覆盖
4. 看似简单的代码清理可能引入严重回归

**修复难度**：⭐ 极低（添加一行代码）  
**复现难度**：⭐ 极低（运行测试即可）  
**测试充分性**：⭐⭐⭐⭐⭐ 充分（7 个测试覆盖多个场景）

---

*最后更新：2025-12-02*  
*问题追踪：本地项目 - v1.1 预处理回归*
