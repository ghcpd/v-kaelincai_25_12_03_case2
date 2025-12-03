# 项目结构总览

```
issue_project/
│
├── README.md                      # 项目主文档（快速入门、使用说明）
├── KNOWN_ISSUE.md                 # 详细问题分析和修复指南
├── requirements.txt               # Python 依赖列表
├── pytest.ini                     # Pytest 配置
├── .gitignore                     # Git 忽略规则
│
├── run_demo.bat                   # Windows 批处理启动脚本
├── run_demo.ps1                   # PowerShell 启动脚本
├── generate_test_data.py          # 生成模型和测试图片的工具
│
├── src/                           # 源代码目录
│   ├── __init__.py
│   └── mnist_classifier.py        # ⚠️ 核心分类器（含回归 bug）
│
├── tests/                         # 测试目录
│   ├── __init__.py
│   └── test_regression.py         # 回归测试套件（7 个测试）
│
├── models/                        # 模型文件目录（运行后生成）
│   └── mnist_model.npy            # Mock 模型权重
│
└── data/                          # 测试数据目录（运行后生成）
    ├── test_digit_7.png           # 测试图片：数字 7
    └── test_digit_3.png           # 测试图片：数字 3
```

## 📂 核心文件说明

### 源码文件

- **`src/mnist_classifier.py`**  
  MNIST 分类器实现，v1.1 版本故意移除了像素归一化（第 45-48 行），导致预测失效。

### 测试文件

- **`tests/test_regression.py`**  
  包含 7 个测试用例：
  - 5 个失败测试（暴露回归 bug）
  - 2 个通过测试（模型加载和版本检查）

### 配置文件

- **`requirements.txt`**: `numpy`, `Pillow`, `pytest`
- **`pytest.ini`**: Pytest 配置，设置测试路径和命名规则

### 文档文件

- **`README.md`**: 快速入门、项目结构、运行指南
- **`KNOWN_ISSUE.md`**: 详细问题分析、根因、修复思路

### 工具脚本

- **`generate_test_data.py`**: 生成模拟模型和测试图片
- **`run_demo.bat`** / **`run_demo.ps1`**: 一键运行演示脚本

## 🔍 Bug 位置

**文件**: `src/mnist_classifier.py`  
**方法**: `MNISTClassifier.preprocess_image()`  
**行号**: 约 45-48 行

```python
# 当前（v1.1，有 bug）
img = np.array(img)
# 缺失：img = img / 255.0  ← BUG 在这里！
img = img.flatten()
```

## 🧪 测试失败详情

运行 `pytest tests/test_regression.py -v` 后：

```
FAILED test_predict_digit_7_with_confidence    # 置信度过低 (0.32 < 0.5)
FAILED test_preprocessing_output_range         # 输出范围错误 (255 vs 1.0)
FAILED test_predict_digit_3_basic              # 预测错误 (0 vs 3)
PASSED test_predict_digit_7_basic              # 意外通过（模型偏置巧合）
PASSED test_batch_prediction_consistency       # 一致性通过
PASSED test_model_loads_successfully           # 模型加载正常
PASSED test_version_is_v1_1                    # 版本验证正常
```

## 📊 文件大小

- 源码：~4 KB
- 测试：~6 KB
- 文档：~15 KB (README + KNOWN_ISSUE)
- 模型：~330 KB (.npy 文件)
- 图片：~1 KB × 2

**总计**: 约 360 KB（含生成文件）

## 🎯 关键特点

✅ **最小化**: 仅核心功能，无冗余依赖  
✅ **可运行**: 一条命令即可测试  
✅ **清晰**: 问题点明确标注，易于定位  
✅ **可测**: 7 个测试用例覆盖多个场景  
✅ **有文档**: README + KNOWN_ISSUE 详细说明

## 💡 下一步

1. **理解问题**: 阅读 `KNOWN_ISSUE.md`
2. **查看代码**: 检查 `src/mnist_classifier.py` 第 45-48 行
3. **运行测试**: `pytest tests/test_regression.py -v`
4. **修复 bug**: 添加归一化代码
5. **验证修复**: 重新运行测试，确保全部通过
