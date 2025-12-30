# Configuration Management

This directory contains all configuration files for the DataStorm platform.

## 📁 Configuration Files

### Environment-Specific Configs

```
configs/
├── development_config.yaml    # Development settings
├── production_config.yaml     # Production settings
└── vn_holidays.yaml           # Vietnam holiday calendar
```

### Development Config (`development_config.yaml`)

**Purpose**: Local development settings

**Key Settings**:
- Database: Local Neo4j instance
- Logging: DEBUG level
- Data: Sample datasets (1% of data)
- Performance: Single-threaded for debugging

**Usage**:
```python
from src.core.config import load_config
config = load_config('development')
```

### Production Config (`production_config.yaml`)

**Purpose**: Production deployment settings

**Key Settings**:
- Database: Production Neo4j cluster
- Logging: INFO level
- Data: Full datasets
- Performance: Multi-threaded, optimized

**Usage**:
```python
from src.core.config import load_config
config = load_config('production')
```

### Vietnam Holidays (`vn_holidays.yaml`)

**Purpose**: Vietnamese public holidays for feature engineering

**Usage**: Automatically loaded by WS1 (temporal features)

**Format**:
```yaml
2024:
  - date: "2024-01-01"
    name: "Tết Dương lịch"
  - date: "2024-02-10"
    name: "Tết Nguyên Đán"
...
```

---

## 🔧 Configuration Loading

### Primary Method (Recommended)

```python
from src.core.config import get_config

# Load default (checks ENV variable DATASTORM_ENV)
config = get_config()

# Load specific environment
config = get_config(env='production')
```

### Direct YAML Loading

```python
import yaml
from pathlib import Path

config_path = Path('configs/production_config.yaml')
with open(config_path) as f:
    config = yaml.safe_load(f)
```

---

## 📝 Configuration Schema

### Required Fields

All config files must include:

```yaml
environment: development|production

database:
  neo4j:
    uri: "bolt://localhost:7687"
    user: "neo4j"
    password: "${NEO4J_PASSWORD}"  # From .env

paths:
  data_root: "./data"
  models: "./models"
  reports: "./reports"

model:
  xgboost:
    n_jobs: 6
    num_boost_round: 1000
  
logging:
  level: INFO
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
```

### Environment Variables

Configuration can reference environment variables using `${VAR_NAME}` syntax:

```yaml
api_keys:
  google: "${GOOGLE_API_KEY}"
  openai: "${OPENAI_API_KEY}"
```

Make sure to define these in `.env`:

```bash
# .env
GOOGLE_API_KEY=your_key_here
OPENAI_API_KEY=your_key_here
```

---

## 🔐 Security Best Practices

### DO ✅

1. **Use environment variables** for sensitive data
2. **Keep `.env` in `.gitignore`**
3. **Provide `.env.template`** with placeholders
4. **Document required** environment variables

### DON'T ❌

1. **Never commit** actual API keys or passwords
2. **Don't hardcode** database credentials
3. **Avoid storing** secrets in YAML files

---

## 🚀 Adding New Configuration

### Step 1: Add to YAML

```yaml
# configs/production_config.yaml
new_feature:
  enabled: true
  api_endpoint: "https://api.example.com"
  timeout_seconds: 30
```

### Step 2: Update Config Loader

```python
# src/core/config.py
class Config:
    def __init__(self, config_dict):
        # ...
        self.new_feature = config_dict.get('new_feature', {})
```

### Step 3: Document

Update this README with the new configuration section.

---

## 📊 Configuration Priority

Configuration values are loaded in this order (later overrides earlier):

1. **Default values** (hardcoded in `src/core/config.py`)
2. **YAML config file** (`configs/*.yaml`)
3. **Environment variables** (`.env` file)
4. **Runtime parameters** (command-line arguments)

---

## 🔍 Troubleshooting

### Config not loading

**Check**:
1. YAML syntax is valid
2. File permissions allow reading
3. Environment variables are set (if referenced)

**Debug**:
```python
import yaml
config = yaml.safe_load(open('configs/production_config.yaml'))
print(config)  # Inspect loaded config
```

### Environment variable not resolved

**Solution**: Ensure `.env` file exists and contains the variable:

```bash
# Check if variable is set
python -c "import os; print(os.getenv('GOOGLE_API_KEY'))"
```

---

## 📚 Related Documentation

- [.env.template](../.env.template) - Environment variable template
- [src/core/config.py](../src/core/config.py) - Config loader implementation
- [DEPLOYMENT_GUIDE.md](../DEPLOYMENT_GUIDE.md) - Production deployment

---

*Last updated: December 30, 2024*
