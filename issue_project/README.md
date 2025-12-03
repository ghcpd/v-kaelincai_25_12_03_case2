# MNIST Classifier - Regression Bug Project

## 🎯 项目概述

这是一个**故意植入简单回归问题**的 MNIST 手写数字分类项目，用于演示预处理回归导致的模型失效。

**场景**：MNIST 手写数字分类脚本从 v1.0 升级到 v1.1 时，意外移除了像素归一化步骤（`img = img / 255.0`），导致原本工作正常的预测功能失败。

---

## 📁 项目结构

```
issue_project/
├── src/
│   ├── __init__.py
│   └── mnist_classifier.py        # 核心分类器（v1.1 含回归 bug）
├── tests/
│   ├── __init__.py
│   └── test_regression.py         # 回归测试（当前全部失败）
├── models/
│   └── mnist_model.npy            # 预训练模型权重（期望归一化输入）
├── data/
│   ├── test_digit_7.png           # 测试图片：数字 7
│   └── test_digit_3.png           # 测试图片：数字 3
├── generate_test_data.py          # 生成测试数据脚本
├── requirements.txt               # Python 依赖
├── pytest.ini                     # Pytest 配置
├── README.md                      # 本文件
└── KNOWN_ISSUE.md                 # 问题详细说明
```

---

## 🚀 快速开始

### 前置条件
- Python 3.8+
- Windows 11
- PowerShell

### 一键运行

```powershell
# 1. 安装依赖
pip install -r requirements.txt

# 2. 生成测试数据（模型和测试图片）
python generate_test_data.py

# 3. 运行测试（将看到失败的测试）
pytest tests/test_regression.py -v
```

---

## 🐛 问题点说明

### 问题类型
**预处理回归 (Preprocessing Regression)** - 缺失数据归一化

### 触发条件
- 使用 v1.1 版本的 `MNISTClassifier`
- 对任何测试图片执行 `predict()` 或 `predict_with_confidence()`

### 预期 vs. 实际行为

| 场景 | v1.0 (正常) | v1.1 (回归) |
|------|-------------|-------------|
| 预测 `test_digit_7.png` | ✅ 输出 `7` | ❌ 输出 `1` 或其他错误数字 |
| 预处理输出范围 | ✅ `[0.0, 1.0]` | ❌ `[0, 255]` |
| 预测置信度 | ✅ 高置信度 (>0.5) | ❌ 低置信度或错误 |

### 根因分析
- **涉及文件**：`src/mnist_classifier.py`
- **涉及函数**：`MNISTClassifier.preprocess_image()`
- **问题行号**：约第 45-48 行
- **根本原因**：
  ```python
  # v1.0 (正确)
  img = np.array(img)
  img = img / 255.0  # 归一化到 [0, 1]
  img = img.flatten()
  
  # v1.1 (BUG)
  img = np.array(img)
  # 缺失归一化！
  img = img.flatten()
  ```

---

## 🧪 测试说明

项目包含 **7 个自动化测试**，当前全部失败：

### 失败的测试
1. ❌ `test_predict_digit_7_basic` - 基础预测测试
2. ❌ `test_predict_digit_7_with_confidence` - 置信度测试
3. ❌ `test_preprocessing_output_range` - 预处理范围验证（单元测试）
4. ❌ `test_batch_prediction_consistency` - 批量预测一致性
5. ❌ `test_predict_digit_3_basic` - 数字 3 预测测试
6. ✅ `test_model_loads_successfully` - 模型加载正常（通过）
7. ✅ `test_version_is_v1_1` - 版本验证（通过）

### 运行测试

```powershell
# 运行所有测试
pytest tests/test_regression.py -v

# 运行单个测试
pytest tests/test_regression.py::TestDigitPredictionRegression::test_predict_digit_7_basic -v

# 查看详细输出
pytest tests/test_regression.py -v --tb=long
```

---

## 📊 复现步骤

### 方式 1：通过测试复现
```powershell
pytest tests/test_regression.py -v
```

### 方式 2：手动命令行复现
```powershell
# 预测数字 7（应该输出 7，但会输出错误值）
python src/mnist_classifier.py models/mnist_model.npy data/test_digit_7.png
```

### 方式 3：Python 脚本复现
```python
from src.mnist_classifier import MNISTClassifier

classifier = MNISTClassifier('models/mnist_model.npy')
prediction = classifier.predict('data/test_digit_7.png')
print(f"Predicted: {prediction}")  # 预期: 7, 实际: 1 或其他
```

---

## 🔧 修复提示

**不要直接提供修复代码**，但问题可通过以下思路解决：

1. 检查 `preprocess_image()` 方法
2. 对比 v1.0 和 v1.1 的差异
3. 确保像素值被正确归一化到 `[0, 1]` 范围
4. 重新运行测试验证修复

详见 `KNOWN_ISSUE.md`。

---

## 📚 技术栈

- **语言**：Python 3.8+
- **依赖**：
  - `numpy==1.24.3` - 数值计算
  - `Pillow==10.0.0` - 图像处理
  - `pytest==7.4.0` - 测试框架
- **平台**：Windows 11

---

## 🎓 学习价值

此项目演示了：
- ✅ 预处理回归的实际影响
- ✅ 如何用单元测试捕获回归
- ✅ 输入数据尺度对深度学习的重要性
- ✅ 测试驱动的 bug 修复流程

---

## 📝 版本历史

- **v1.1.0** (当前) - ⚠️ 回归：移除了像素归一化
- **v1.0.0** - ✅ 初始版本，预测正常

---

## 📞 问题排查

如遇到问题：

1. **测试数据缺失**：运行 `python generate_test_data.py`
2. **导入错误**：确保从项目根目录运行命令
3. **依赖问题**：`pip install -r requirements.txt --upgrade`

---

## 📖 延伸阅读

- `KNOWN_ISSUE.md` - 详细问题分析和修复思路
- `tests/test_regression.py` - 完整测试套件
- `src/mnist_classifier.py` - 源代码（含注释说明 bug 位置）
