# Contributing to Datastorm FMCG Sales Forecasting

## Development Setup

### Prerequisites
- Python 3.10+
- Docker & Docker Compose (for Neo4j and deployment)
- Git

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd datastorm
```

2. Install dependencies:
```bash
make install
# or
pip install -r requirements.txt
```

3. For development:
```bash
make install-dev
```

## Development Workflow

### Code Quality

Before committing, ensure code quality:

```bash
# Format code
make format

# Lint code
make lint

# Type check
make type-check

# Run all quality checks
make quality
```

### Testing

```bash
# Run all tests
make test

# Run integration tests
make test-integration

# Run performance tests
make test-performance
```

### Pipeline Operations

```bash
# Validate data quality
make validate

# Train models
make train

# Run full pipeline
make full-pipeline

# Force rebuild everything
make full-pipeline-force
```

## Project Structure

```
datastorm/
├── configs/              # Configuration files
├── src/                  # Source code
│   ├── 1_data_ingestion/ # Data loading and ingestion
│   ├── 2_data_processing/# Data cleaning and preprocessing
│   ├── 3_feature_enrichment/  # Feature engineering workstreams
│   ├── 4_data_validation/# Data quality validation
│   └── 5_model/          # Model training and evaluation
├── scripts/              # Utility scripts
├── tests/               # Test suites
├── data/                # Data directory (not committed)
├── models/              # Trained models (not committed)
├── reports/             # Generated reports (not committed)
├── docker-compose.yml   # Docker services
├── Dockerfile          # Container definition
├── requirements.txt    # Python dependencies
└── pipeline.py         # Main pipeline orchestrator
```

## Code Standards

### Python Style
- Follow PEP 8
- Use type hints for all function parameters and return values
- Use Google-style docstrings
- Maximum line length: 100 characters

### Commit Messages
- Use conventional commits format
- Example: `feat: add quantile-specific model training`
- Example: `fix: resolve NaN values in feature engineering`

### Branch Naming
- `feature/feature-name` for new features
- `bugfix/bug-description` for bug fixes
- `hotfix/critical-fix` for critical fixes

## Adding New Features

### 1. Feature Engineering Workstreams

When adding new workstreams to `src/3_feature_enrichment/`:

1. Create new file `WS{n}.py`
2. Inherit from `BaseWorkstream`
3. Implement required methods:
   - `_process_impl(self, df)`: Core feature logic
   - `validate(self, df)`: Feature validation
4. Add to `pipeline_orchestrator.py`

### 2. Model Improvements

When adding new models to `src/5_model/`:

1. Create new trainer class inheriting from base trainer
2. Implement quantile-specific training if needed
3. Add comprehensive evaluation metrics
4. Update validation tests

### 3. Data Validation Rules

When adding validation rules to `src/4_data_validation/`:

1. Add to `comprehensive_data_evaluation.py`
2. Include clear pass/fail criteria
3. Provide actionable error messages
4. Update test expectations

## Testing Strategy

### Unit Tests
- Test individual functions and classes
- Mock external dependencies
- Focus on edge cases and error handling

### Integration Tests
- Test component interactions
- Use realistic data subsets
- Validate end-to-end workflows

### Performance Tests
- Memory usage validation
- Training time benchmarks
- Scalability testing

## Deployment

### Local Development
```bash
# Start services
make docker-compose-up

# Run pipeline
make full-pipeline

# Stop services
make docker-compose-down
```

### Production Deployment
```bash
# Build production image
make docker-build

# Deploy
make deploy-prod
```

## Troubleshooting

### Common Issues

1. **Neo4j Connection Failed**
   - Ensure Docker services are running: `make docker-compose-up`
   - Check connection string in config files

2. **Memory Issues**
   - Reduce chunk sizes in configuration
   - Use smaller datasets for testing
   - Monitor with `make status`

3. **Feature Engineering Errors**
   - Check input data format
   - Validate column names and types
   - Run individual workstreams for debugging

### Getting Help

1. Check existing issues and documentation
2. Run `make status` for system diagnostics
3. Check logs in `logs/` directory
4. Create detailed issue reports with:
   - Error messages
   - Pipeline output
   - System information
   - Steps to reproduce

## Performance Benchmarks

Target performance metrics:
- **Data Loading**: < 30 seconds
- **Feature Engineering**: < 10 minutes
- **Model Training**: < 5 minutes per quantile
- **Memory Usage**: < 500MB for validation
- **Validation Score**: ≥ 90%

Monitor performance with:
```bash
make status
# Check reports/pipeline_performance_*.json
```