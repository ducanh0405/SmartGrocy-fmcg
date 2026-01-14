"""
Data Schema Module
==================

Provides configurable data schema mapping for multi-client support.
Instead of hardcoding column names, the pipeline reads mappings from config.

Example usage:
    from src.core.config.schema import DataSchema, get_schema
    
    schema = get_schema()
    df[schema.target_column]  # Instead of df['units_sold']
"""

from dataclasses import dataclass, field
from typing import Dict, Optional, Any
from pathlib import Path
import yaml


@dataclass
class DataSchema:
    """
    Configurable data schema mapping for multi-client support.
    
    All column names have sensible defaults matching the FMCG dataset.
    Override via config YAML or constructor parameters.
    """
    
    # Core identifiers (required)
    date_column: str = "date"
    store_id_column: str = "store_id"
    sku_id_column: str = "sku_id"
    
    # Target variable (required)
    target_column: str = "units_sold"
    
    # Categorical columns
    category_column: str = "category"
    subcategory_column: str = "subcategory"
    brand_column: str = "brand"
    channel_column: str = "channel"
    country_column: str = "country"
    city_column: str = "city"
    supplier_column: str = "supplier_id"
    sku_name_column: str = "sku_name"
    
    # Numeric columns
    price_column: str = "list_price"
    cost_column: str = "purchase_cost"
    stock_column: str = "stock_on_hand"
    discount_column: str = "discount_pct"
    gross_sales_column: str = "gross_sales"
    net_sales_column: str = "net_sales"
    margin_column: str = "margin_pct"
    lead_time_column: str = "lead_time_days"
    
    # Boolean/flag indicators
    weekend_column: str = "is_weekend"
    holiday_column: str = "is_holiday"
    promo_column: str = "promo_flag"
    stockout_column: str = "stock_out_flag"
    
    # External data columns (optional)
    temperature_column: str = "temperature"
    rain_column: str = "rain_mm"
    latitude_column: str = "latitude"
    longitude_column: str = "longitude"
    
    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> "DataSchema":
        """
        Create DataSchema from a dictionary (e.g., from YAML config).
        
        Args:
            config_dict: Dictionary with column mappings
            
        Returns:
            DataSchema instance with configured mappings
        """
        # Filter to only valid field names
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in config_dict.items() if k in valid_fields}
        return cls(**filtered)
    
    @classmethod
    def from_config(cls, config) -> "DataSchema":
        """
        Create DataSchema from config object.
        
        Args:
            config: Config object with data_schema attribute
            
        Returns:
            DataSchema instance
        """
        if hasattr(config, 'data_schema'):
            schema_dict = config.data_schema
            if isinstance(schema_dict, dict):
                return cls.from_dict(schema_dict)
            elif hasattr(schema_dict, '__dict__'):
                return cls.from_dict(vars(schema_dict))
        return cls()  # Return defaults
    
    @classmethod
    def from_yaml(cls, yaml_path: str) -> "DataSchema":
        """
        Load DataSchema directly from YAML file.
        
        Args:
            yaml_path: Path to YAML config file
            
        Returns:
            DataSchema instance
        """
        with open(yaml_path, 'r') as f:
            config = yaml.safe_load(f)
        
        if 'data_schema' in config:
            return cls.from_dict(config['data_schema'])
        return cls()
    
    def get_key_columns(self) -> list:
        """Get list of key identifier columns."""
        return [self.date_column, self.store_id_column, self.sku_id_column]
    
    def get_categorical_columns(self) -> list:
        """Get list of categorical columns."""
        return [
            self.category_column,
            self.subcategory_column,
            self.brand_column,
            self.channel_column,
            self.country_column,
            self.city_column,
            self.supplier_column,
            self.sku_name_column,
        ]
    
    def get_numeric_columns(self) -> list:
        """Get list of numeric columns."""
        return [
            self.target_column,
            self.price_column,
            self.cost_column,
            self.stock_column,
            self.discount_column,
            self.gross_sales_column,
            self.net_sales_column,
            self.margin_column,
            self.lead_time_column,
        ]
    
    def get_boolean_columns(self) -> list:
        """Get list of boolean/flag columns."""
        return [
            self.weekend_column,
            self.holiday_column,
            self.promo_column,
            self.stockout_column,
        ]
    
    def to_dict(self) -> Dict[str, str]:
        """Export schema as dictionary."""
        return {
            field.name: getattr(self, field.name)
            for field in self.__dataclass_fields__.values()
        }


# Module-level cached schema instance
_cached_schema: Optional[DataSchema] = None


def get_schema(config=None, force_reload: bool = False) -> DataSchema:
    """
    Get DataSchema instance (with caching).
    
    Args:
        config: Optional config object to load from
        force_reload: If True, ignore cache and reload
        
    Returns:
        DataSchema instance
    """
    global _cached_schema
    
    if _cached_schema is None or force_reload:
        if config is not None:
            _cached_schema = DataSchema.from_config(config)
        else:
            # Try to load from default config path
            default_config_path = Path(__file__).parent.parent.parent.parent / "configs" / "production_config.yaml"
            if default_config_path.exists():
                _cached_schema = DataSchema.from_yaml(str(default_config_path))
            else:
                _cached_schema = DataSchema()  # Use defaults
    
    return _cached_schema


def reset_schema_cache():
    """Reset the cached schema (useful for testing)."""
    global _cached_schema
    _cached_schema = None
