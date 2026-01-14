"""
Pipeline Steps Module
=====================

This module contains the individual pipeline steps and orchestrators.

Steps (in execution order):
    1. step1_ingestion: Data loading and CSV-to-Parquet conversion
    1b. step1b_postgres_raw: Load RAW data to PostgreSQL (optional)
    2. step2_processing: Data cleaning and preprocessing  
    3. step3_feature_eng: Feature engineering and memory optimization
    4. step4_training: Model training and evaluation
    5. step5_business_opt: Business optimization and insights generation
    6. step6_etl_neo4j: ETL processing and Neo4j loading
    7. step7_validation: Data quality validation

Orchestrators:
    - TrainingPipeline: End-to-end training orchestrator
    - InferencePipeline: Production inference orchestrator
"""

# Step 1: Data Ingestion
from .step1_ingestion import run_data_ingestion

# Step 1b: PostgreSQL Raw Data Loading (optional, after ingestion)
from .step1b_postgres_raw import run_postgres_loading, run_postgres_raw_loading

# Step 2: Data Processing
from .step2_processing import run_data_processing

# Step 3: Feature Engineering
from .step3_feature_eng import run_feature_engineering, run_memory_optimization

# Step 4: Model Training
from .step4_training import run_model_training

# Step 5: Business Optimization
from .step5_business_opt import run_business_optimization

# Step 6: Neo4j Loading
from .step6_etl_neo4j import run_etl_processing, run_neo4j_loading

# Step 7: Validation
from .step7_validation import run_data_validation

# Orchestrators
from .training_pipeline import TrainingPipeline
from .inference_pipeline import InferencePipeline

__all__ = [
    # Steps (in order)
    "run_data_ingestion",         # Step 1
    "run_postgres_loading",        # Step 1b
    "run_postgres_raw_loading",    # Step 1b (raw only)
    "run_data_processing",         # Step 2
    "run_feature_engineering",     # Step 3
    "run_memory_optimization",     # Step 3
    "run_model_training",          # Step 4
    "run_business_optimization",   # Step 5
    "run_etl_processing",          # Step 6
    "run_neo4j_loading",           # Step 6
    "run_data_validation",         # Step 7
    # Orchestrators
    "TrainingPipeline",
    "InferencePipeline",
]
