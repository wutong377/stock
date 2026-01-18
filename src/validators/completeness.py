"""
Data completeness validator.
"""
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import pandas as pd
from loguru import logger

from ..utils.date_utils import get_trading_days


class CompletenessValidator:
    """Validates data completeness against trading calendar."""
    
    # Core required columns (OHLCV without amount, as indices may not have it)
    REQUIRED_COLUMNS = ["date", "open", "high", "low", "close", "volume"]
    
    def __init__(self, market: str = "cn"):
        """
        Initialize validator.
        
        Args:
            market: 'cn' or 'us'
        """
        self.market = market
    
    def check_trading_days(self, df: pd.DataFrame, start_date: str, end_date: str) -> Dict:
        """
        Check if data covers all trading days.
        
        Args:
            df: DataFrame with 'date' column
            start_date: Expected start date
            end_date: Expected end date
            
        Returns:
            Dictionary with validation results
        """
        if df is None or df.empty:
            return {
                "valid": False,
                "error": "Empty DataFrame",
                "missing_days": [],
                "coverage_rate": 0.0
            }
        
        # Get expected trading days
        expected_days = set(get_trading_days(start_date, end_date, self.market))
        
        if not expected_days:
            return {
                "valid": True,
                "error": None,
                "missing_days": [],
                "coverage_rate": 1.0
            }
        
        # Get actual dates in data
        df["date"] = pd.to_datetime(df["date"])
        actual_days = set(df["date"].dt.strftime("%Y-%m-%d").tolist())
        
        # Find missing days
        missing_days = sorted(expected_days - actual_days)
        coverage_rate = len(actual_days & expected_days) / len(expected_days) if expected_days else 1.0
        
        return {
            "valid": len(missing_days) == 0,
            "error": f"Missing {len(missing_days)} trading days" if missing_days else None,
            "missing_days": missing_days,
            "coverage_rate": coverage_rate,
            "expected_count": len(expected_days),
            "actual_count": len(actual_days & expected_days)
        }
    
    def check_required_columns(self, df: pd.DataFrame) -> Dict:
        """
        Check if DataFrame has all required columns.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Dictionary with validation results
        """
        if df is None or df.empty:
            return {
                "valid": False,
                "error": "Empty DataFrame",
                "missing_columns": self.REQUIRED_COLUMNS
            }
        
        missing = [col for col in self.REQUIRED_COLUMNS if col not in df.columns]
        
        return {
            "valid": len(missing) == 0,
            "error": f"Missing columns: {missing}" if missing else None,
            "missing_columns": missing
        }
    
    def check_null_values(self, df: pd.DataFrame) -> Dict:
        """
        Check for null values in critical columns.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Dictionary with validation results
        """
        if df is None or df.empty:
            return {
                "valid": False,
                "error": "Empty DataFrame",
                "null_counts": {}
            }
        
        null_counts = {}
        for col in self.REQUIRED_COLUMNS:
            if col in df.columns:
                null_count = df[col].isnull().sum()
                if null_count > 0:
                    null_counts[col] = int(null_count)
        
        return {
            "valid": len(null_counts) == 0,
            "error": f"Null values found: {null_counts}" if null_counts else None,
            "null_counts": null_counts
        }
    
    def validate(self, df: pd.DataFrame, start_date: str = None, end_date: str = None) -> Dict:
        """
        Run all completeness checks.
        
        Args:
            df: DataFrame to validate
            start_date: Optional expected start date
            end_date: Optional expected end date
            
        Returns:
            Dictionary with all validation results
        """
        results = {
            "overall_valid": True,
            "checks": {}
        }
        
        # Check required columns
        col_check = self.check_required_columns(df)
        results["checks"]["required_columns"] = col_check
        if not col_check["valid"]:
            results["overall_valid"] = False
        
        # Check null values
        null_check = self.check_null_values(df)
        results["checks"]["null_values"] = null_check
        if not null_check["valid"]:
            results["overall_valid"] = False
        
        # Check trading days if dates provided
        if start_date and end_date:
            days_check = self.check_trading_days(df, start_date, end_date)
            results["checks"]["trading_days"] = days_check
            # Only mark as invalid if coverage is very low
            if days_check["coverage_rate"] < 0.9:
                results["overall_valid"] = False
        
        return results
