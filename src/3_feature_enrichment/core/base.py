"""Base classes and interfaces for feature engineering workstreams."""

from abc import ABC, abstractmethod
from typing import Dict, List, Tuple, Any
import pandas as pd
import numpy as np
from datetime import datetime


class BaseWorkstream(ABC):
    """Abstract base class for all feature engineering workstreams.
    
    All workstreams must inherit from this class and implement:
    - execute(): Main feature engineering logic
    - validate(): Validation of created features
    """
    
    def __init__(self, name: str, priority: int = 0, description: str = ""):
        """
        Initialize workstream.
        
        Args:
            name: Workstream identifier (e.g., 'WS1_Temporal')
            priority: Execution priority (lower = execute first)
            description: Workstream description
        """
        self.name = name
        self.priority = priority
        self.description = description
        self.created_features: List[str] = []
        self.validation_results: Dict[str, Any] = {}
        self.execution_time: float = 0.0
        self.start_time: datetime = None
    
    @abstractmethod
    def execute(self, df: pd.DataFrame) -> pd.DataFrame:
        """Execute workstream and create features.
        
        Args:
            df: Input dataframe
            
        Returns:
            DataFrame with new features added
        """
        pass
    
    @abstractmethod
    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate workstream output.
        
        Args:
            df: Dataframe with created features
            
        Returns:
            Dictionary with validation results
        """
        pass
    
    def get_feature_count(self) -> int:
        """Get number of features created."""
        return len(self.created_features)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get workstream summary."""
        return {
            'name': self.name,
            'priority': self.priority,
            'description': self.description,
            'features_created': self.get_feature_count(),
            'feature_list': self.created_features,
            'validation_results': self.validation_results,
            'execution_time': self.execution_time
        }
    
    def _log(self, message: str, level: str = 'INFO'):
        """Log message with workstream prefix."""
        prefix = f"[{self.name}]"
        if level == 'ERROR':
            print(f"{prefix} ❌ {message}")
        elif level == 'SUCCESS':
            print(f"{prefix} ✅ {message}")
        elif level == 'WARNING':
            print(f"{prefix} ⚠️  {message}")
        else:
            print(f"{prefix} {message}")


class FeatureValidator:
    """Utility class for feature validation."""
    
    @staticmethod
    def check_missing_values(df: pd.DataFrame, features: List[str], 
                            threshold: float = 0.5) -> Dict[str, Any]:
        """Check missing values in features.
        
        Args:
            df: Input dataframe
            features: Feature columns to check
            threshold: Maximum acceptable missing percentage
            
        Returns:
            Validation result dictionary
        """
        if not features:
            return {'status': 'pass', 'violations': {}}
        
        missing_pct = df[features].isnull().sum() / len(df) * 100
        violations = missing_pct[missing_pct > threshold * 100]
        
        return {
            'status': 'pass' if len(violations) == 0 else 'fail',
            'threshold': threshold * 100,
            'violations': violations.to_dict() if len(violations) > 0 else {}
        }
    
    @staticmethod
    def check_variance(df: pd.DataFrame, features: List[str], 
                      min_variance: float = 0.01) -> Dict[str, Any]:
        """Check feature variance.
        
        Args:
            df: Input dataframe
            features: Feature columns to check
            min_variance: Minimum acceptable variance
            
        Returns:
            Validation result dictionary
        """
        if not features:
            return {'status': 'pass', 'violations': {}}
        
        variance = df[features].var()
        violations = variance[variance < min_variance]
        
        return {
            'status': 'pass' if len(violations) == 0 else 'fail',
            'min_variance': min_variance,
            'violations': violations.to_dict() if len(violations) > 0 else {}
        }
    
    @staticmethod
    def check_correlation(df: pd.DataFrame, features: List[str], 
                         target: str, min_abs_corr: float = 0.01) -> Dict[str, Any]:
        """Check feature correlation with target.
        
        Args:
            df: Input dataframe
            features: Feature columns to check
            target: Target column name
            min_abs_corr: Minimum acceptable absolute correlation
            
        Returns:
            Validation result dictionary with correlations
        """
        if target not in df.columns or not features:
            return {'status': 'skip', 'reason': 'Target or features not found'}
        
        correlations = {}
        weak_features = []
        
        for feature in features:
            if feature in df.columns:
                corr = df[[feature, target]].corr().iloc[0, 1]
                correlations[feature] = float(corr)
                if abs(corr) < min_abs_corr:
                    weak_features.append(feature)
        
        return {
            'status': 'pass',
            'min_correlation': min_abs_corr,
            'correlations': correlations,
            'weak_features': weak_features,
            'avg_correlation': float(np.mean([abs(c) for c in correlations.values()])) if correlations else 0
        }
    
    @staticmethod
    def check_duplicates(df: pd.DataFrame, subset: List[str] = None) -> Dict[str, Any]:
        """Check for duplicate rows.
        
        Args:
            df: Input dataframe
            subset: Columns to consider for duplicate detection
            
        Returns:
            Validation result dictionary
        """
        if subset:
            duplicates = df.duplicated(subset=subset).sum()
        else:
            duplicates = df.duplicated().sum()
        
        return {
            'status': 'pass' if duplicates == 0 else 'warning',
            'duplicate_count': duplicates,
            'duplicate_percentage': (duplicates / len(df) * 100) if len(df) > 0 else 0
        }
    
    @staticmethod
    def check_data_types(df: pd.DataFrame, features: List[str], 
                        expected_types: Dict[str, str] = None) -> Dict[str, Any]:
        """Check data types of features.
        
        Args:
            df: Input dataframe
            features: Feature columns to check
            expected_types: Dictionary of feature -> expected dtype
            
        Returns:
            Validation result dictionary
        """
        if not features:
            return {'status': 'pass', 'violations': {}}
        
        violations = {}
        actual_types = {}
        
        for feature in features:
            if feature in df.columns:
                actual_type = str(df[feature].dtype)
                actual_types[feature] = actual_type
                
                if expected_types and feature in expected_types:
                    if actual_type != expected_types[feature]:
                        violations[feature] = {
                            'expected': expected_types[feature],
                            'actual': actual_type
                        }
        
        return {
            'status': 'pass' if len(violations) == 0 else 'fail',
            'actual_types': actual_types,
            'violations': violations
        }


class WorkstreamResult:
    """Container for workstream execution results."""
    
    def __init__(self, workstream: BaseWorkstream, df: pd.DataFrame):
        """Initialize result container.
        
        Args:
            workstream: Executed workstream
            df: Resulting dataframe
        """
        self.workstream = workstream
        self.dataframe = df
        self.summary = workstream.get_summary()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'workstream': self.summary,
            'dataframe_shape': self.dataframe.shape,
            'memory_mb': float(self.dataframe.memory_usage(deep=True).sum() / 1024**2)
        }
