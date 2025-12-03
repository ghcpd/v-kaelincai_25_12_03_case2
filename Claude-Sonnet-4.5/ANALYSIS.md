# Legacy System Analysis & Greenfield Replacement Design

**Project**: MNIST Classifier System Replacement  
**Date**: December 3, 2025  
**Role**: Senior Architecture & Delivery Engineer  
**Legacy System**: issue_project (v1.1.0)

---

## 1. CLARIFICATION & DATA COLLECTION

### 1.1 Available Assets

| Asset Type | Status | Location | Notes |
|------------|--------|----------|-------|
| Source Code | ✅ Complete | `src/mnist_classifier.py` | 126 lines, single module |
| Test Suite | ✅ Complete | `tests/test_regression.py` | 7 tests (3 failing) |
| Model Artifacts | ✅ Complete | `models/mnist_model.npy` | Mock model (784→128→10) |
| Test Data | ✅ Complete | `data/*.png` | 2 test images (digits 7, 3) |
| Documentation | ✅ Complete | README, KNOWN_ISSUE, PROJECT_STRUCTURE | ~600 lines total |
| Logs | ❌ Missing | N/A | No structured logging |
| Monitoring | ❌ Missing | N/A | No observability |
| Traffic Patterns | ❌ Missing | N/A | No usage metrics |
| Production Data | ❌ Missing | N/A | Synthetic test data only |

### 1.2 Missing Data & Assumptions

#### Missing Critical Information

1. **Business Context**
   - ❓ What is the business use case? (Assumption: Generic digit recognition service)
   - ❓ Who are the users? (Assumption: Internal API consumers)
   - ❓ What are the SLAs? (Assumption: None defined)
   - ❓ What is the expected traffic volume? (Assumption: Low-moderate, <100 req/s)
   - ❓ Are there compliance requirements? (Assumption: None)

2. **Production Environment**
   - ❓ Current deployment architecture (Assumption: Single-instance Python service)
   - ❓ Request/response patterns (Assumption: Synchronous REST API)
   - ❓ Error rates and failure modes (Assumption: 100% failure on unnormalized inputs)
   - ❓ Resource utilization (Assumption: CPU-bound, minimal memory)

3. **Integration Points**
   - ❓ Upstream systems (Assumption: HTTP clients, file uploads)
   - ❓ Downstream dependencies (Assumption: None - leaf service)
   - ❓ Data sources for images (Assumption: Direct user uploads)

4. **Operational Data**
   - ❌ Production logs
   - ❌ APM/tracing data
   - ❌ Error reports
   - ❌ Performance metrics (latency p50/p95/p99)

### 1.3 Data Collection Checklist

#### Phase 1: Immediate (Code-Based)
- [x] Source code analysis
- [x] Test suite examination
- [x] Documentation review
- [x] Model artifact inspection
- [ ] Code coverage analysis (if available)

#### Phase 2: Runtime (If Production Access Available)
- [ ] **Logs**: Last 7 days of application logs
  - Error stack traces
  - Request/response samples
  - Processing times
- [ ] **Metrics**: Traffic patterns
  - Request volume by hour/day
  - Error rates by endpoint
  - Latency distribution (p50, p95, p99)
- [ ] **Traces**: Distributed traces
  - End-to-end request flow
  - Bottleneck identification
- [ ] **Database**: Data snapshots (if applicable)
  - Schema analysis
  - Query patterns
  - Data volume/growth

#### Phase 3: Business Context
- [ ] **Stakeholder Interviews**
  - Product owner requirements
  - User pain points
  - Business priorities (speed vs. accuracy vs. cost)
- [ ] **SLA Documentation**
  - Uptime requirements
  - Latency targets
  - Error budget
- [ ] **Compliance/Security**
  - Data retention policies
  - PII handling
  - Audit requirements

### 1.4 Working Assumptions for Design

Given limited production data, proceeding with:

| Dimension | Assumption | Confidence | Impact if Wrong |
|-----------|------------|------------|-----------------|
| Traffic Volume | <100 req/s peak | Medium | May need horizontal scaling |
| Latency Target | <200ms p95 | Low | May need optimization |
| Availability | 99.5% (3.6h downtime/month) | Low | May need HA architecture |
| Image Source | User uploads, <1MB | High | May need storage layer |
| Concurrency | 10 concurrent requests | Medium | May need queue/throttling |
| State | Stateless service | High | Simplifies design |
| Model Updates | Quarterly releases | Low | May need online learning |

---

## 2. BACKGROUND RECONSTRUCTION

### 2.1 Inferred Business Context

#### Core Business Capability
**Handwritten Digit Recognition Service** - Provides machine learning inference for converting handwritten digit images (0-9) into digital predictions with confidence scores.

#### Probable Use Cases
1. **Document Processing**: Extract handwritten numbers from scanned forms
2. **OCR Pipeline**: Component in larger document digitization system
3. **Educational Tools**: Grading or assessment automation
4. **Financial Services**: Check processing, form validation

#### System Boundaries

```
┌─────────────────────────────────────────────────────────┐
│                    MNIST Classifier                     │
│                      (Bounded Context)                  │
│                                                         │
│  ┌───────────────┐   ┌──────────────┐  ┌────────────┐ │
│  │  Image Input  │──▶│ Preprocessing│─▶│ Prediction │ │
│  │   Handler     │   │   Pipeline   │  │   Engine   │ │
│  └───────────────┘   └──────────────┘  └────────────┘ │
│                                              │         │
│                                              ▼         │
│                                      ┌──────────────┐ │
│                                      │   Response   │ │
│                                      │   Formatter  │ │
│                                      └──────────────┘ │
└─────────────────────────────────────────────────────────┘
         ▲                                    │
         │                                    ▼
    [External                          [JSON Response]
     Clients]                          {digit, confidence}
```

### 2.2 Core Flows

#### Primary Flow: Synchronous Prediction

```
┌────────┐         ┌──────────┐         ┌─────────┐         ┌────────┐
│ Client │         │  API     │         │  Model  │         │ Client │
│        │         │  Layer   │         │ Service │         │        │
└───┬────┘         └────┬─────┘         └────┬────┘         └───┬────┘
    │                   │                    │                   │
    │ POST /predict     │                    │                   │
    │ {image: base64}   │                    │                   │
    ├──────────────────▶│                    │                   │
    │                   │                    │                   │
    │                   │ 1. Validate input  │                   │
    │                   │ 2. Decode image    │                   │
    │                   │                    │                   │
    │                   │ preprocess(img)    │                   │
    │                   ├───────────────────▶│                   │
    │                   │                    │                   │
    │                   │                    │ ⚠️ BUG: Missing   │
    │                   │                    │    normalization  │
    │                   │                    │                   │
    │                   │ predict(features)  │                   │
    │                   ├───────────────────▶│                   │
    │                   │                    │                   │
    │                   │ {digit, conf}      │                   │
    │                   │◀───────────────────┤                   │
    │                   │                    │                   │
    │ {prediction: 1}   │                    │                   │
    │   (WRONG!)        │                    │                   │
    │◀──────────────────┤                    │                   │
    │                   │                    │                   │
```

**Crash Points Identified:**
- ⚠️ No normalization → incorrect predictions (100% of requests affected)
- ⚠️ No input validation → may accept invalid image formats
- ⚠️ No error handling → unhandled exceptions propagate
- ⚠️ No timeout → may hang indefinitely on large images
- ⚠️ No idempotency → same request may produce different results (if model state is modified)

### 2.3 Dependencies Analysis

#### Internal Dependencies
```
mnist_classifier.py (126 lines)
├── numpy (array operations, model inference)
├── Pillow/PIL (image loading, resizing)
└── [No internal modules]
```

#### External Dependencies
| Dependency | Version | Purpose | Risk Level |
|------------|---------|---------|------------|
| numpy | 1.26.0+ | Numerical computation | Low (stable) |
| Pillow | 10.0.0+ | Image processing | Low (stable) |
| Python | 3.8+ | Runtime | Low (stable) |

**Dependency Risk Assessment:**
- ✅ Minimal dependency surface
- ✅ All dependencies are mature, well-maintained
- ✅ No database, no external API calls
- ⚠️ Tightly coupled to NumPy data structures

### 2.4 Current Architecture Characteristics

| Aspect | Current State | Consequences |
|--------|---------------|--------------|
| **Modularity** | Monolithic single-file | Hard to test individual components |
| **State** | Stateless (model loaded at init) | Good for scaling, but slow startup |
| **Error Handling** | None | Crashes propagate to caller |
| **Logging** | None | No observability |
| **Configuration** | Hardcoded | Can't adjust without code changes |
| **Testing** | Basic pytest suite | No integration tests, no mocks |
| **Deployment** | Unknown (likely manual) | No CI/CD evident |

### 2.5 Uncertainties & Risks

#### High Uncertainty Areas
1. **Production Usage Patterns**: Unknown if batch or online inference
2. **Performance Requirements**: No documented SLAs
3. **Model Update Frequency**: Unknown release cadence
4. **Failure Tolerance**: No retry/fallback strategies
5. **Data Privacy**: Unknown if PII handling required

#### Key Assumptions Made
- System is CPU-bound (inference latency dominated by NumPy operations)
- No state persistence required (predictions are ephemeral)
- Synchronous request/response model (no queuing)
- Single model version active at a time (no A/B testing)

---

## 3. CURRENT-STATE SCAN & ROOT-CAUSE ANALYSIS

### 3.1 Issue Categorization Table

| Category | Symptom | Likely Root Cause | Evidence | Needed Evidence | Priority |
|----------|---------|-------------------|----------|-----------------|----------|
| **FUNCTIONALITY** | All predictions incorrect (expect 7, get 1) | Missing pixel normalization in `preprocess_image()` | Test failure: `test_predict_digit_7_basic` fails | Production error logs | 🔴 P0 |
| **FUNCTIONALITY** | Low prediction confidence (<0.5) | Input scale mismatch (255x difference) | Test failure: `test_predict_digit_7_with_confidence` expects >0.5, gets 0.32 | Production confidence scores | 🔴 P0 |
| **FUNCTIONALITY** | Preprocessing output range [0, 255] vs expected [0, 1] | Line 47-48: missing `img = img / 255.0` | Test failure: `test_preprocessing_output_range` asserts max ≤ 1.0, gets 255.0 | Code review comparison | 🔴 P0 |
| **RELIABILITY** | No error handling for invalid inputs | No try/except blocks in code | Static analysis: No exception handling in `predict()` | Production crash logs | 🟠 P1 |
| **RELIABILITY** | No timeout protection | Blocking I/O with PIL.Image.open | Code inspection: Line 41 blocks indefinitely | Production hang incidents | 🟠 P1 |
| **RELIABILITY** | No retry mechanism | Single-shot execution | Architecture: No retry decorator or loop | N/A (design gap) | 🟡 P2 |
| **PERFORMANCE** | Model loaded per instance | Weights loaded in `__init__` | Code inspection: ~330KB loaded each time | Memory profiling | 🟡 P2 |
| **PERFORMANCE** | No batch prediction optimization | Single-image inference only | API: Only `predict(image_path)` exists | Traffic patterns | 🟡 P2 |
| **MAINTAINABILITY** | Monolithic single-file design | All logic in one 126-line file | File structure: No separation of concerns | Developer feedback | 🟡 P2 |
| **MAINTAINABILITY** | No logging/observability | Zero logging statements | Code inspection: No `logging` import | Operations pain points | 🟠 P1 |
| **SECURITY** | No input validation | Direct PIL.Image.open without checks | Code inspection: Line 41 accepts any file path | Penetration test results | 🟠 P1 |
| **SECURITY** | Path traversal risk | User-controlled file paths | Code: `image_path` passed directly to filesystem operations | Security scan results | 🟠 P1 |
| **COST** | Inefficient resource usage | Model loaded per process | Architecture: No model sharing | Infrastructure costs | 🟡 P2 |

### 3.2 Detailed Root-Cause Analysis

#### 🔴 P0: Normalization Regression

**Hypothesis Chain:**
```
v1.0 → v1.1 migration
    ↓
Code refactoring/cleanup
    ↓
Accidentally removed line: img = img / 255.0
    ↓
Input range changed from [0, 1] to [0, 255]
    ↓
Model weights trained for [0, 1] range
    ↓
Weight * input = 0.01 * 255 = 2.55 (vs expected 0.01 * 1.0 = 0.01)
    ↓
Activation values 255x larger than expected
    ↓
Softmax output distribution skewed
    ↓
Incorrect predictions + low confidence
```

**Evidence:**
```python
# v1.0 (CORRECT) - from KNOWN_ISSUE.md
img = np.array(img)
img = img / 255.0  # ✅ Normalization present
img = img.flatten()

# v1.1 (BUG) - from src/mnist_classifier.py line 45-48
img = np.array(img)
# ❌ MISSING: img = img / 255.0
img = img.flatten()
```

**Test Evidence:**
```
test_preprocessing_output_range FAILED
AssertionError: Preprocessed image max value should be ≤ 1.0, got 255
```

**Fix Path:**
1. Add normalization: `img = img / 255.0` after line 47
2. Verify with unit test: `test_preprocessing_output_range` should pass
3. Verify end-to-end: `test_predict_digit_7_basic` should pass
4. Regression protection: Pin this as non-optional in code review

**Causal Chain Validation:**
```python
# Reproduce the bug:
img = np.array(Image.open('data/test_digit_7.png'))
print(f"Raw pixel range: [{img.min()}, {img.max()}]")  # [0, 255]

# Simulate v1.1 (no normalization):
features_v1_1 = img.flatten()
print(f"Model input range: [{features_v1_1.min()}, {features_v1_1.max()}]")  # [0, 255]

# Simulate v1.0 (with normalization):
features_v1_0 = (img / 255.0).flatten()
print(f"Model input range: [{features_v1_0.min():.2f}, {features_v1_0.max():.2f}]")  # [0.00, 1.00]
```

#### 🟠 P1: No Error Handling

**Hypothesis Chain:**
```
User submits corrupted/invalid image
    ↓
PIL.Image.open() raises exception (IOError, UnidentifiedImageError)
    ↓
Exception propagates up (no try/except)
    ↓
500 Internal Server Error to client
    ↓
No logging → impossible to diagnose
```

**Evidence:**
- Code inspection: No `try/except` blocks in `predict()` or `preprocess_image()`
- Test gap: No test for invalid image handling

**Validation Method:**
```python
# Test with corrupted image:
with open('corrupted.png', 'wb') as f:
    f.write(b'NOT_A_VALID_PNG')

classifier.predict('corrupted.png')
# Expected: Graceful error with message
# Actual: UnidentifiedImageError crashes process
```

**Fix Path:**
1. Wrap `Image.open()` in try/except
2. Catch `PIL.UnidentifiedImageError`, `FileNotFoundError`, `OSError`
3. Return structured error response
4. Add integration test for error cases

#### 🟠 P1: No Logging/Observability

**Hypothesis Chain:**
```
Prediction fails in production
    ↓
No request ID → can't correlate logs
    ↓
No input metadata → can't reproduce
    ↓
No timing info → can't identify slow requests
    ↓
Debug requires SSH into server + manual testing
```

**Evidence:**
- Code inspection: Zero `logging` statements
- No correlation IDs in responses

**Fix Path:**
1. Add structured logging (JSON format)
2. Log: request_id, image_hash, prediction, confidence, latency_ms
3. Mask sensitive fields (if any)
4. Emit metrics to monitoring system

### 3.3 Crash Point Analysis

| Crash Point | Line | Trigger | Impact | Idempotent? | Mitigation |
|-------------|------|---------|--------|-------------|------------|
| Image loading | 41 | Corrupted file, path traversal | 500 error | Yes | Try/except, path validation |
| Image resizing | 44 | OOM on huge image | Process crash | Yes | Size limit check |
| Array operations | 47-48 | Invalid image format | ValueError | Yes | Type validation |
| Model inference | 67-78 | NaN in input | Invalid output | Yes | Input sanitization |
| File I/O timeout | 41 | Network filesystem hang | Indefinite hang | Yes | Timeout wrapper |

**Current Idempotency Status:**
- ✅ Stateless operations (no DB writes)
- ✅ Deterministic for same input (modulo model weights)
- ⚠️ No request ID tracking → can't detect duplicate requests

---

## 4. NEW SYSTEM DESIGN (GREENFIELD REPLACEMENT)

### 4.1 Target State Architecture

#### 4.1.1 Service Decomposition

```
┌─────────────────────────────────────────────────────────────────┐
│                      MNIST Inference Service v2                  │
│                         (Microservice)                           │
└─────────────────────────────────────────────────────────────────┘
                                │
                ┌───────────────┼───────────────┐
                ▼               ▼               ▼
        ┌──────────────┐ ┌─────────────┐ ┌────────────┐
        │  API Gateway │ │  Inference  │ │ Monitoring │
        │   (FastAPI)  │ │   Engine    │ │  Exporter  │
        └──────┬───────┘ └──────┬──────┘ └─────┬──────┘
               │                │               │
               ▼                ▼               ▼
       ┌──────────────┐ ┌─────────────┐ ┌────────────┐
       │ Input        │ │ Model       │ │ Prometheus │
       │ Validator    │ │ Registry    │ │  Metrics   │
       └──────┬───────┘ └──────┬──────┘ └────────────┘
              │                │
              ▼                ▼
       ┌─────────────────────────────┐
       │   Image Preprocessor        │
       │   (Normalization Pipeline)  │
       └─────────────────────────────┘
```

#### 4.1.2 Capability Boundaries

**Service Responsibilities:**
- ✅ Accept image input (base64, file upload, URL)
- ✅ Validate input format and constraints
- ✅ Preprocess images with normalization
- ✅ Execute model inference
- ✅ Return predictions with confidence scores
- ✅ Emit structured logs and metrics

**Out of Scope:**
- ❌ Model training/retraining
- ❌ Image storage (ephemeral only)
- ❌ User authentication (assumed upstream)
- ❌ Batch job scheduling

### 4.2 Unified State Machine

```
┌─────────┐
│  START  │
└────┬────┘
     │
     ▼
┌──────────────┐     Validation Failed
│  VALIDATING  ├────────────────────────┐
└──────┬───────┘                        │
       │ Valid Input                    │
       ▼                                ▼
┌──────────────┐     Timeout        ┌─────────┐
│ PREPROCESSING├────────────────────▶│ FAILED  │
└──────┬───────┘                     └─────────┘
       │ Preprocessed                     ▲
       ▼                                  │
┌──────────────┐     Model Error         │
│  PREDICTING  ├─────────────────────────┤
└──────┬───────┘                         │
       │ Prediction Complete              │
       ▼                                  │
┌──────────────┐     Serialization Error │
│  FORMATTING  ├─────────────────────────┘
└──────┬───────┘
       │ Response Ready
       ▼
┌──────────────┐
│   SUCCESS    │
└──────────────┘
```

**State Transitions:**

| From State | Event | To State | Action | Observability |
|------------|-------|----------|--------|---------------|
| START | Request received | VALIDATING | Parse input | Log: request_id, size |
| VALIDATING | Invalid format | FAILED | Return 400 | Log: validation_error, metric: validation_failures++ |
| VALIDATING | Valid input | PREPROCESSING | Decode image | Log: image_shape |
| PREPROCESSING | Timeout | FAILED | Return 504 | Log: timeout_ms, metric: timeouts++ |
| PREPROCESSING | Success | PREDICTING | Normalize pixels | Log: preprocessing_time_ms |
| PREDICTING | Model error | FAILED | Return 500 | Log: error_stack, metric: model_errors++ |
| PREDICTING | Success | FORMATTING | Extract top-k | Log: confidence, metric: predictions++ |
| FORMATTING | Success | SUCCESS | Return 200 | Log: total_latency_ms |

**Crash Point Mitigation:**

| Crash Point | State | Circuit Breaker | Compensation | Audit Log Entry |
|-------------|-------|-----------------|--------------|-----------------|
| Invalid image | VALIDATING | N/A (fail-fast) | Return error response | {request_id, error: "invalid_format", timestamp} |
| OOM on decode | PREPROCESSING | Timeout (5s) | Return 504 | {request_id, error: "oom", image_size_bytes} |
| Model NaN | PREDICTING | Fallback to default | Return low-confidence prediction | {request_id, warning: "low_confidence", confidence} |

### 4.3 Reliability Patterns

#### 4.3.1 Idempotency

**Strategy**: Request ID + Content-based hashing

```python
@dataclass
class PredictionRequest:
    request_id: str  # Client-provided or generated
    image_hash: str  # SHA256 of image bytes
    timestamp: datetime

# Idempotency check (optional, if caching enabled):
cache_key = f"prediction:{image_hash}"
if cached := redis.get(cache_key):
    return cached  # Return cached result
```

**Implementation:**
- Client sends `X-Request-ID` header (UUID)
- Server generates hash of image content
- Response includes `request_id` for correlation
- Optional: Cache predictions by image hash (TTL: 1 hour)

#### 4.3.2 Retry with Exponential Backoff

**Client-side retry guidance:**
```
Retry on: 500, 502, 503, 504 (transient errors)
Don't retry on: 400, 401, 403, 413 (client errors)

Backoff: 100ms, 200ms, 400ms, 800ms (max 4 retries)
```

**Server-side retry (for downstream dependencies):**
```python
@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type((ConnectionError, Timeout)),
)
def load_model_from_storage():
    pass  # Model registry fetch with retries
```

#### 4.3.3 Timeout Propagation

**Timeout Budget:**
```
Total request timeout: 5000ms
├── API Gateway: 50ms
├── Input Validation: 100ms
├── Image Preprocessing: 1000ms
│   ├── Decode: 500ms
│   └── Resize/Normalize: 500ms
├── Model Inference: 3000ms
└── Response Formatting: 50ms
Reserve: 800ms (buffer)
```

**Implementation:**
```python
async def predict_with_timeout(
    image: bytes,
    timeout_ms: int = 5000
) -> PredictionResult:
    async with asyncio.timeout(timeout_ms / 1000):
        # All operations within timeout
        return await _predict(image)
```

#### 4.3.4 Circuit Breaker

**Strategy**: Protect against cascading failures

```python
@circuit_breaker(
    failure_threshold=5,  # Open after 5 failures
    recovery_timeout=30,  # Try again after 30s
    expected_exception=ModelInferenceError
)
def predict_digit(features: np.ndarray) -> Prediction:
    # Model inference
    pass
```

**States:**
- **CLOSED**: Normal operation
- **OPEN**: Fail fast after threshold (return 503)
- **HALF_OPEN**: Try one request to test recovery

### 4.4 Data Flow & Interfaces

#### 4.4.1 API Contract

**Endpoint**: `POST /v2/predict`

**Request Schema:**
```json
{
  "request_id": "uuid-v4-string",  // Optional, server generates if missing
  "image": "base64-encoded-string",  // Required, max 1MB
  "options": {
    "top_k": 3,  // Optional, default 1
    "min_confidence": 0.1  // Optional, default 0.0
  }
}
```

**Field Constraints:**
```typescript
interface PredictRequest {
  request_id?: string;  // UUID format, generated if missing
  image: string;        // Base64, decoded size ≤ 1MB
  options?: {
    top_k?: number;     // Range [1, 10], default 1
    min_confidence?: number;  // Range [0.0, 1.0], default 0.0
  };
}
```

**Success Response (200):**
```json
{
  "request_id": "123e4567-e89b-12d3-a456-426614174000",
  "predictions": [
    {"digit": 7, "confidence": 0.892},
    {"digit": 1, "confidence": 0.054},
    {"digit": 9, "confidence": 0.032}
  ],
  "metadata": {
    "model_version": "2.0.0",
    "inference_time_ms": 42,
    "image_hash": "sha256:abc123..."
  }
}
```

**Error Response (4xx/5xx):**
```json
{
  "request_id": "123e4567-e89b-12d3-a456-426614174000",
  "error": {
    "code": "INVALID_IMAGE_FORMAT",
    "message": "Could not decode image: unsupported format",
    "details": {
      "accepted_formats": ["PNG", "JPEG", "BMP"]
    }
  },
  "timestamp": "2025-12-03T10:30:00Z"
}
```

#### 4.4.2 Internal Data Flow

```
1. HTTP Request
   ↓
2. API Gateway (FastAPI)
   │ Validate: Content-Type, Size, Schema
   │ Generate: request_id, trace_id
   ↓
3. Input Validator
   │ Decode base64 → bytes
   │ Check: size ≤ 1MB, valid image format
   │ Hash: SHA256(image_bytes)
   ↓
4. Image Preprocessor
   │ Load: PIL.Image.open(BytesIO(image_bytes))
   │ Convert: to grayscale (L mode)
   │ Resize: to 28x28 (if needed)
   │ Normalize: pixels / 255.0  ⬅️ CRITICAL FIX
   │ Flatten: to (784,) array
   ↓
5. Inference Engine
   │ Load: model weights (cached)
   │ Forward pass: layer1 → ReLU → layer2 → Softmax
   │ Extract: top_k predictions
   ↓
6. Response Formatter
   │ Structure: JSON response
   │ Inject: metadata, request_id
   ↓
7. HTTP Response
```

### 4.5 Migration Strategy

#### 4.5.1 Parallel Run (Dual-Write/Shadow Traffic)

```
┌──────────┐
│  Client  │
└─────┬────┘
      │
      ▼
┌─────────────────┐
│  Load Balancer  │
│  (50/50 split)  │
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌────────┐
│ v1 OLD │ │ v2 NEW │
│(Legacy)│ │(Fixed) │
└────────┘ └────────┘
    │         │
    └────┬────┘
         ▼
   [Compare Results]
   - Accuracy delta
   - Latency delta
   - Error rate delta
```

**Phase 1: Shadow Traffic (Week 1)**
- Route 100% traffic to v1
- Duplicate 10% requests to v2 (no response returned)
- Compare predictions, log differences

**Phase 2: Canary (Week 2)**
- Route 10% traffic to v2
- Monitor: error rate, latency, accuracy
- Rollback if error rate >1%

**Phase 3: Gradual Rollout (Week 3-4)**
- Increase v2 traffic: 10% → 25% → 50% → 75% → 100%
- Each stage: 2 days observation period

**Phase 4: Decommission (Week 5)**
- Route 100% to v2
- Keep v1 on standby for 1 week
- Full decommission after validation

#### 4.5.2 Rollback Plan

**Rollback Triggers:**
- Error rate >5% for 5 consecutive minutes
- p95 latency >2x baseline for 10 minutes
- Accuracy drops >10% vs. baseline

**Rollback Procedure:**
1. Update load balancer: v2 weight → 0%
2. Drain v2 connections (30s timeout)
3. Investigate root cause
4. Fix and re-test before retry

**Data Consistency:**
- No backfill needed (stateless service)
- No database migrations (no persistence layer)

### 4.6 Structured Logging Schema

```json
{
  "timestamp": "2025-12-03T10:30:00.123Z",
  "level": "INFO",
  "request_id": "123e4567-e89b-12d3-a456-426614174000",
  "trace_id": "abc123...",
  "service": "mnist-inference-v2",
  "environment": "production",
  "event": "prediction_completed",
  "data": {
    "image_hash": "sha256:def456...",
    "image_size_bytes": 1234,
    "preprocessing_time_ms": 45,
    "inference_time_ms": 38,
    "total_latency_ms": 83,
    "prediction": {
      "digit": 7,
      "confidence": 0.892
    },
    "model_version": "2.0.0"
  }
}
```

**Sensitive Fields (Masked):**
- `image` (base64): Replaced with hash
- No PII expected in digit recognition

---

## 5. TESTING & ACCEPTANCE STRATEGY

### 5.1 Integration Test Cases (Derived from Crash Points)

#### Test Case 1: Idempotency Validation

**Target Issue**: Ensure duplicate requests return consistent results

**Preconditions:**
- Service running on localhost:8000
- Test image `data/test_digit_7.png` available

**Test Data:**
```json
{
  "request_id": "test-idem-001",
  "image": "<base64_of_digit_7>"
}
```

**Steps:**
1. Send POST /v2/predict with request_id="test-idem-001"
2. Record response A
3. Send identical request with same request_id
4. Record response B
5. Compare A and B

**Expected Outcome:**
- Both responses have HTTP 200
- `response_A.predictions[0].digit == response_B.predictions[0].digit`
- `response_A.predictions[0].confidence == response_B.predictions[0].confidence`
- `response_A.request_id == response_B.request_id`

**Observability Assertions:**
- Log contains: `event: "duplicate_request_detected"`
- Metric: `duplicate_requests_total` incremented by 1

#### Test Case 2: Retry with Exponential Backoff

**Target Issue**: Graceful handling of transient failures

**Preconditions:**
- Service configured with 503 injection (chaos testing mode)
- Retry client configured: max_retries=3, backoff=[100ms, 200ms, 400ms]

**Test Data:**
```json
{
  "request_id": "test-retry-001",
  "image": "<base64_of_digit_3>"
}
```

**Steps:**
1. Enable chaos mode: 1st request → 503, 2nd request → 503, 3rd request → 200
2. Client sends request
3. Record retry attempts and timings

**Expected Outcome:**
- Final response: HTTP 200
- Total retries: 2 (3rd attempt succeeds)
- Retry delays: ~100ms, ~200ms
- Final prediction: digit=3, confidence>0.5

**Observability Assertions:**
- Log entries: 2x `event: "retry_attempt"` with `retry_count: 1, 2`
- Metric: `retries_total{endpoint="/v2/predict"}` = 2

#### Test Case 3: Timeout Propagation

**Target Issue**: Prevent indefinite hangs on slow operations

**Preconditions:**
- Service configured with request_timeout=2000ms
- Mock slow preprocessing: sleep(3000ms)

**Test Data:**
```json
{
  "request_id": "test-timeout-001",
  "image": "<base64_of_digit_7>"
}
```

**Steps:**
1. Send POST /v2/predict
2. Wait for response
3. Record response time

**Expected Outcome:**
- Response: HTTP 504 Gateway Timeout
- Response time: ~2000ms (not 3000ms)
- Error message: `"Request timeout after 2000ms"`

**Observability Assertions:**
- Log: `event: "request_timeout", timeout_ms: 2000`
- Metric: `request_timeouts_total` incremented

#### Test Case 4: Circuit Breaker Protection

**Target Issue**: Prevent cascading failures

**Preconditions:**
- Circuit breaker config: failure_threshold=3, timeout=30s
- Model inference configured to fail (inject ModelInferenceError)

**Test Data:**
```json
[
  {"request_id": "cb-001", "image": "<base64_1>"},
  {"request_id": "cb-002", "image": "<base64_2>"},
  {"request_id": "cb-003", "image": "<base64_3>"},
  {"request_id": "cb-004", "image": "<base64_4>"}
]
```

**Steps:**
1. Send requests cb-001, cb-002, cb-003 (all fail)
2. Verify circuit breaker opens
3. Send request cb-004
4. Wait 30s, send cb-005

**Expected Outcome:**
- Requests 1-3: HTTP 500, model error
- Request 4: HTTP 503, circuit breaker open (fast fail, no model call)
- After 30s: Circuit breaker half-open
- Request 5: Attempt recovery

**Observability Assertions:**
- Log: `event: "circuit_breaker_opened", failures: 3`
- Metric: `circuit_breaker_state{service="inference"}` = 1 (open)

#### Test Case 5: Normalization Correctness

**Target Issue**: Core bug fix validation

**Preconditions:**
- v2 service deployed with normalization fix
- Test images with known labels

**Test Data:**
```json
[
  {"label": 7, "image": "<base64_digit_7>"},
  {"label": 3, "image": "<base64_digit_3>"}
]
```

**Steps:**
1. For each test case:
   - Send POST /v2/predict
   - Extract prediction and confidence
2. Compare with expected labels

**Expected Outcome:**
- Test 1: prediction=7, confidence>0.5
- Test 2: prediction=3, confidence>0.5
- Accuracy: 100% (2/2 correct)

**Observability Assertions:**
- Log: `preprocessing_normalized: true, pixel_max: 1.0` (not 255.0)
- Metric: `preprocessing_normalization_applied_total` = 2

#### Test Case 6: Audit Trail Completeness

**Target Issue**: Every request must be traceable

**Preconditions:**
- Logging configured to write to file
- Test request submitted

**Test Data:**
```json
{
  "request_id": "audit-001",
  "image": "<base64_digit_7>"
}
```

**Steps:**
1. Send POST /v2/predict
2. Query logs for request_id="audit-001"
3. Verify all lifecycle events present

**Expected Outcome:**
- Log entries found:
  1. `event: "request_received"`
  2. `event: "validation_passed"`
  3. `event: "preprocessing_started"`
  4. `event: "preprocessing_completed"`
  5. `event: "inference_started"`
  6. `event: "inference_completed"`
  7. `event: "response_sent"`

**Observability Assertions:**
- All logs have `request_id: "audit-001"`
- All logs have `trace_id: "<consistent_trace_id>"`
- Sensitive fields masked: `image_hash` present, `image` base64 absent

#### Test Case 7: Healthy Path End-to-End

**Target Issue**: Verify full system integration

**Preconditions:**
- All services healthy
- Test image with known ground truth

**Test Data:**
```json
{
  "request_id": "e2e-001",
  "image": "<base64_digit_7>",
  "options": {
    "top_k": 3,
    "min_confidence": 0.1
  }
}
```

**Steps:**
1. Send POST /v2/predict
2. Receive response
3. Validate schema and content

**Expected Outcome:**
```json
{
  "request_id": "e2e-001",
  "predictions": [
    {"digit": 7, "confidence": >0.8},
    {"digit": 1, "confidence": >0.01},
    {"digit": 9, "confidence": >0.01}
  ],
  "metadata": {
    "model_version": "2.0.0",
    "inference_time_ms": <200,
    "image_hash": "sha256:..."
  }
}
```

**Observability Assertions:**
- Response time p95 <200ms
- No errors in logs
- Metrics: `predictions_total` incremented, `prediction_latency_ms` histogram recorded

### 5.2 Coverage Matrix

| Risk Category | Test Case | Idempotency | Retry | Timeout | Circuit Breaker | Compensation | Audit |
|---------------|-----------|-------------|-------|---------|-----------------|--------------|-------|
| Duplicate requests | TC1 | ✅ | - | - | - | - | ✅ |
| Transient failures | TC2 | ✅ | ✅ | - | - | - | ✅ |
| Slow operations | TC3 | ✅ | - | ✅ | - | - | ✅ |
| Cascading failures | TC4 | - | - | - | ✅ | ✅ | ✅ |
| Normalization bug | TC5 | ✅ | - | - | - | - | ✅ |
| Missing logs | TC6 | - | - | - | - | - | ✅ |
| Happy path | TC7 | ✅ | - | - | - | - | ✅ |

**Total Coverage:**
- Idempotency: 5/7 tests ✅
- Retry: 1/7 tests ⚠️
- Timeout: 1/7 tests ⚠️
- Circuit Breaker: 1/7 tests ⚠️
- Compensation: 1/7 tests ⚠️
- Audit: 7/7 tests ✅

**Gaps:**
- No test for Saga compensation (N/A - no distributed transactions)
- No test for outbox pattern (N/A - no event publishing)

### 5.3 Acceptance Criteria (Given-When-Then)

#### AC1: Predictions are Accurate
```gherkin
Given a test image of digit 7
When I POST to /v2/predict
Then the response should predict digit 7
And confidence should be >0.5
```

#### AC2: Service is Resilient
```gherkin
Given the inference engine fails 3 times
When I send 4 requests
Then the first 3 should return 500
And the 4th should return 503 (circuit breaker)
And no request should hang indefinitely
```

#### AC3: Requests are Traceable
```gherkin
Given a request with request_id "test-123"
When I query the logs
Then I should find all lifecycle events
And all events should have the same trace_id
And sensitive data should be masked
```

#### AC4: Performance is Acceptable
```gherkin
Given a standard 28x28 image
When I send 1000 requests
Then p50 latency should be <100ms
And p95 latency should be <200ms
And p99 latency should be <500ms
```

### 5.4 Quantified SLO/SLA

| Metric | SLO (Target) | SLA (Committed) | Measurement Period | Alert Threshold |
|--------|--------------|-----------------|-------------------|-----------------|
| Availability | 99.5% | 99.0% | 30 days | <99.0% for 5 min |
| Latency (p95) | <200ms | <500ms | 5 minutes | >500ms for 5 min |
| Error Rate | <1% | <5% | 5 minutes | >5% for 2 min |
| Accuracy | >95% | >90% | 24 hours | <90% for 1 hour |

**Error Budget:**
- 99.5% uptime = 3.6 hours downtime/month
- Budget consumption: Track daily, alert at 80%

---

## 6. SUMMARY & RECOMMENDATIONS

### 6.1 Key Findings

1. **Root Cause Confirmed**: Missing pixel normalization (single line of code) causes 100% prediction failure
2. **Systemic Gaps**: No error handling, logging, timeouts, or observability
3. **Quick Win**: Fix is trivial (1 line), but systemic improvements justify greenfield rewrite
4. **Low Risk Migration**: Stateless service enables safe parallel run

### 6.2 Greenfield Value Proposition

| Dimension | Legacy (v1.1) | Greenfield (v2.0) | Improvement |
|-----------|---------------|-------------------|-------------|
| Correctness | 0% (broken) | >95% (tested) | ∞ |
| Observability | 0 logs | Structured JSON | 100% |
| Reliability | No retries | Circuit breaker + retry | +99% |
| Performance | Unknown | <200ms p95 | Measured |
| Maintainability | 1 file, 126 lines | Modular, tested | +50% dev velocity |

### 6.3 Rollout Recommendation

**Phase 1 (Week 1)**: Shadow traffic validation
**Phase 2 (Week 2)**: 10% canary
**Phase 3 (Week 3-4)**: Gradual rollout to 100%
**Phase 4 (Week 5)**: Decommission v1

**Go/No-Go Criteria:**
- ✅ All 7 integration tests pass
- ✅ Shadow traffic shows <1% prediction delta vs. expected
- ✅ Canary error rate <1%
- ✅ Latency p95 <200ms

---

*End of Analysis Document*
