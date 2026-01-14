---
description: Quy tắc viết code và coding standards cho dự án DataStorm
---

# DataStorm Coding Standards

Đây là các quy tắc bắt buộc khi viết code cho dự án DataStorm.

## 1. Python Version & Type Hints

- **Python version**: `>=3.10`
- **Type hints BẮT BUỘC** cho tất cả functions và methods:
  ```python
  # ✅ ĐÚNG
  def process_data(df: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
      ...
  
  # ❌ SAI - thiếu type hints
  def process_data(df, config):
      ...
  ```

## 2. Code Formatting với Ruff

// turbo
```bash
# Format toàn bộ project
python -m ruff format .
```

// turbo
```bash
# Kiểm tra linting
python -m ruff check . --fix
```

**Cấu hình Ruff:**
- `line-length`: 88 (chuẩn công nghiệp)
- `quote-style`: double quotes (`"`)
- `indent-style`: spaces
- **Lint rules**: E (Errors), F (Pyflakes), I (Isort), B (Bugbear), N (Naming)

**Ignored rules (Data Science conventions):**
- `N806`: Uppercase vars như `X_train`, `Q1`, `IQR`
- `N803`: Uppercase args như `X`, `y`
- `N802`: Lowercase function names

## 3. Type Checking với MyPy

// turbo
```bash
# Kiểm tra types
python -m mypy src/
```

**Cấu hình MyPy (Strict Mode):**
- `disallow_untyped_defs = true`: Bắt buộc type hints
- `disallow_incomplete_defs = true`: Không chấp nhận type hints nửa vời
- `check_untyped_defs = true`: Kiểm tra cả code chưa có types

## 4. Testing với Pytest

// turbo
```bash
# Chạy tất cả tests
python -m pytest
```

// turbo
```bash
# Chạy chỉ unit tests
python -m pytest -m unit
```

// turbo
```bash
# Chạy với coverage
python -m pytest --cov=src --cov-report=term-missing
```

**Quy tắc testing:**
- Test files đặt trong thư mục `tests/`
- Coverage tối thiểu: **80%**
- Markers: `@pytest.mark.unit` (fast), `@pytest.mark.integration` (slow)

## 5. Data Validation với Pydantic

Tất cả data models phải dùng Pydantic:
```python
from pydantic import BaseModel, Field

class ForecastConfig(BaseModel):
    store_id: str = Field(..., description="Store identifier")
    horizon_days: int = Field(default=7, ge=1, le=30)
    confidence_level: float = Field(default=0.95, ge=0.5, le=0.99)
```

## 6. Logging Standards

Sử dụng logging thay vì print:
```python
import logging

logger = logging.getLogger(__name__)

def process_data(df: pd.DataFrame) -> pd.DataFrame:
    logger.info(f"Processing {len(df)} rows")
    # ...
    logger.debug(f"Completed processing in {elapsed:.2f}s")
```

## 7. Docstrings (Google Style)

```python
def calculate_metrics(
    predictions: np.ndarray,
    actuals: np.ndarray,
) -> dict[str, float]:
    """Calculate forecast evaluation metrics.

    Args:
        predictions: Array of predicted values.
        actuals: Array of actual values.

    Returns:
        Dictionary containing MAPE, RMSE, and R² scores.

    Raises:
        ValueError: If arrays have different lengths.
    """
```

## 8. Import Order (Auto-sorted by Ruff)

```python
# 1. Standard library
import logging
from pathlib import Path
from typing import Any

# 2. Third-party packages
import numpy as np
import pandas as pd
from pydantic import BaseModel

# 3. Local imports
from src.core.config import settings
from src.pipeline_steps import step1_ingest
```

## 9. Pre-commit Workflow

Trước khi commit, chạy:

// turbo
```bash
python -m ruff format .
```

// turbo
```bash
python -m ruff check . --fix
```

// turbo
```bash
python -m mypy src/
```

// turbo
```bash
python -m pytest -m unit
```

## 10. API Development (FastAPI)

Nếu phát triển API endpoints:
```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="DataStorm API")

class ForecastRequest(BaseModel):
    store_id: str
    sku_ids: list[str]

@app.post("/forecast")
async def create_forecast(request: ForecastRequest) -> dict[str, Any]:
    ...
```

// turbo
```bash
# Chạy dev server
python -m uvicorn src.api.main:app --reload --port 8000
```
