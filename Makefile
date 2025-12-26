# Datastorm FMCG Sales Forecasting Pipeline
# Production-ready Makefile for easy management

.PHONY: help install clean test validate train full-pipeline docker-build docker-run

# Default target
help: ## Show this help message
	@echo "Datastorm FMCG Sales Forecasting Pipeline"
	@echo ""
	@echo "Available commands:"
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  %-15s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

# Installation
install: ## Install dependencies
	pip install -r requirements.txt

install-dev: ## Install development dependencies
	pip install -r requirements.txt
	pip install pytest black flake8 mypy

# Cleaning
clean: ## Clean cache files and temporary data
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.pyd" -delete

clean-data: ## Clean generated data files (CAUTION: removes all processed data)
	rm -rf data/1_parquet/ data/2_cleaned/ data/3_features/ data/4_predictions/ data/5_business/
	rm -rf models/lightgbm_quantile/
	rm -rf reports/

# Testing
test: ## Run all tests
	pytest tests/ -v

test-integration: ## Run integration tests
	pytest tests/integration/ -v

test-performance: ## Run performance tests
	pytest tests/performance/ -v

# Pipeline operations
validate: ## Run data validation only
	python pipeline.py --mode validate

train: ## Run model training only
	python pipeline.py --mode full --skip-validation

full-pipeline: ## Run complete pipeline
	python pipeline.py --mode full

full-pipeline-force: ## Run complete pipeline with force rebuild
	python pipeline.py --mode full --force

# Docker operations
docker-build: ## Build Docker image
	docker build -t datastorm-fmcg .

docker-run: ## Run Docker container
	docker run --rm -p 8000:8000 datastorm-fmcg

docker-compose-up: ## Start all services with docker-compose
	docker-compose up -d

docker-compose-down: ## Stop all services
	docker-compose down

# Development
format: ## Format code with black
	black src/ tests/ scripts/

lint: ## Lint code with flake8
	flake8 src/ tests/ scripts/

type-check: ## Type check with mypy
	mypy src/ --ignore-missing-imports

# Production deployment
deploy-prod: ## Deploy to production (requires proper setup)
	@echo "Production deployment requires:"
	@echo "1. Configure production_config.yaml"
	@echo "2. Set up production database"
	@echo "3. Configure monitoring and logging"
	@echo "4. Run: make docker-build && make docker-run"

# Monitoring
logs: ## Show recent logs
	tail -f logs/*.log

status: ## Show pipeline status
	@echo "=== Pipeline Status ==="
	@if [ -f data/3_features/final_selected_features.parquet ]; then echo "✅ Features ready"; else echo "❌ Features not ready"; fi
	@if [ -d models/lightgbm_quantile/ ]; then echo "✅ Models ready"; else echo "❌ Models not ready"; fi
	@if [ -f data/4_predictions/evaluation_metrics.json ]; then echo "✅ Predictions ready"; else echo "❌ Predictions not ready"; fi

# Quality checks
quality: format lint type-check test ## Run all quality checks