# Archive Directory

This directory contains deprecated code that has been replaced by newer implementations.

## 📁 Contents

### Replaced Modules

#### `demand_optimizer.py`
**Status**: Deprecated (2024-12-28)  
**Replaced by**: `src/modules/demand_forecasting/`  
**Reason**: Refactored into modular architecture with better separation of concerns

#### `inventory_manager.py`
**Status**: Deprecated (2024-12-28)  
**Replaced by**: `src/modules/inventory_management/`  
**Reason**: Split into ABC/EOQ/XYZ analyzers for better modularity

#### `metrics_validator.py`
**Status**: Deprecated (2024-12-27)  
**Replaced by**: `src/4_data_validation/comprehensive_data_evaluation.py`  
**Reason**: Integrated into comprehensive validation framework

### Debugging Scripts

#### `check_target_scale.py`
**Purpose**: Verify target variable scaling  
**Date**: 2024-12-27  
**Note**: One-time validation, kept for reference

#### `optimize_rounding.py`
**Purpose**: Test rounding strategies for integer predictions  
**Date**: 2024-12-27  
**Note**: Final strategy implemented in `src/5_model/post_processing.py`

#### `verify_coverage_fix.py`
**Purpose**: Validate coverage calibration  
**Date**: 2024-12-27  
**Note**: Testing CQR implementation

#### `verify_mape.py`
**Purpose**: Cross-check MAPE calculations  
**Date**: 2024-12-28  
**Note**: Confirmed accuracy, kept for audit trail

### Testing Scripts

#### `quick_train.py`
**Purpose**: Fast model training for development  
**Date**: 2024-12-26  
**Note**: Superseded by `pipeline.py` with config options

#### `test_sample.py`
**Purpose**: Sample data validation  
**Date**: 2024-12-26  
**Note**: Replaced by pytest suite in `src/4_data_validation/tests/`

---

## ⚠️ Important Note

**DO NOT DELETE** these files without team consensus. They serve as:
1. **Reference** for implementation decisions
2. **Audit trail** for debugging
3. **Historical context** for refactoring choices

---

## 📝 Archival Process

When moving code to archive:

1. **Document replacement** in this README
2. **Add deprecation date**
3. **Link to new implementation**
4. **Explain reason** for change

---

*Last updated: December 30, 2024*
