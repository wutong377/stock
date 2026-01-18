"""
Data consistency validator.
"""
from typing import Dict, List
import pandas as pd
import numpy as np
from loguru import logger


class ConsistencyValidator:
    """Validates data consistency and logical correctness."""
    
    def __init__(self, market: str = "cn"):
        """
        Initialize validator.
        
        Args:
            market: 'cn' or 'us'
        """
        self.market = market
        # A-share price limits (10% for main board, 20% for ChiNext/STAR)
        self.cn_limit_pct = 0.10
        self.cn_limit_pct_chinext = 0.20
    
    def check_ohlc_logic(self, df: pd.DataFrame) -> Dict:
        """
        Check OHLC logical consistency:
        - High >= Low
        - High >= Open and High >= Close
        - Low <= Open and Low <= Close
        
        Args:
            df: DataFrame with OHLC columns
            
        Returns:
            Dictionary with validation results
        """
        if df is None or df.empty:
            return {"valid": False, "error": "Empty DataFrame", "violations": []}
        
        violations = []
        
        # High >= Low
        mask = df["high"] < df["low"]
        if mask.any():
            bad_rows = df[mask][["date", "high", "low"]].to_dict("records")
            violations.append({
                "rule": "high >= low",
                "count": int(mask.sum()),
                "examples": bad_rows[:5]
            })
        
        # High >= Open
        mask = df["high"] < df["open"]
        if mask.any():
            violations.append({
                "rule": "high >= open",
                "count": int(mask.sum())
            })
        
        # High >= Close
        mask = df["high"] < df["close"]
        if mask.any():
            violations.append({
                "rule": "high >= close",
                "count": int(mask.sum())
            })
        
        # Low <= Open
        mask = df["low"] > df["open"]
        if mask.any():
            violations.append({
                "rule": "low <= open",
                "count": int(mask.sum())
            })
        
        # Low <= Close
        mask = df["low"] > df["close"]
        if mask.any():
            violations.append({
                "rule": "low <= close",
                "count": int(mask.sum())
            })
        
        return {
            "valid": len(violations) == 0,
            "error": f"Found {len(violations)} OHLC logic violations" if violations else None,
            "violations": violations
        }
    
    def check_price_limits(self, df: pd.DataFrame, limit_pct: float = None) -> Dict:
        """
        Check if price changes exceed limits (for A-shares).
        
        Args:
            df: DataFrame with close prices
            limit_pct: Price limit percentage (default: 30% to be lenient)
            
        Returns:
            Dictionary with validation results
        """
        if df is None or df.empty or len(df) < 2:
            return {"valid": True, "error": None, "violations": []}
        
        # Default to 30% to be lenient (indices and some stocks can move more)
        if limit_pct is None:
            limit_pct = 0.30
        
        if limit_pct >= 1.0:
            return {"valid": True, "error": None, "violations": []}
        
        df = df.sort_values("date").reset_index(drop=True)
        df["pct_change"] = df["close"].pct_change()
        
        # Allow slightly more than limit for edge cases
        threshold = limit_pct + 0.01
        violations = df[df["pct_change"].abs() > threshold][["date", "close", "pct_change"]].to_dict("records")
        
        return {
            "valid": len(violations) == 0,
            "error": f"Found {len(violations)} price limit violations" if violations else None,
            "violations": violations[:10]  # Limit examples
        }
    
    def check_volume_non_negative(self, df: pd.DataFrame) -> Dict:
        """
        Check that volume is non-negative.
        
        Args:
            df: DataFrame with volume column
            
        Returns:
            Dictionary with validation results
        """
        if df is None or df.empty:
            return {"valid": False, "error": "Empty DataFrame", "violations": []}
        
        if "volume" not in df.columns:
            return {"valid": True, "error": None, "violations": []}
        
        mask = df["volume"] < 0
        violations = df[mask][["date", "volume"]].to_dict("records") if mask.any() else []
        
        return {
            "valid": not mask.any(),
            "error": f"Found {len(violations)} negative volume values" if violations else None,
            "violations": violations[:10]
        }
    
    def check_duplicate_dates(self, df: pd.DataFrame) -> Dict:
        """
        Check for duplicate dates.
        
        Args:
            df: DataFrame with date column
            
        Returns:
            Dictionary with validation results
        """
        if df is None or df.empty:
            return {"valid": False, "error": "Empty DataFrame", "duplicates": []}
        
        duplicates = df[df.duplicated(subset=["date"], keep=False)]
        dup_dates = duplicates["date"].unique().tolist() if len(duplicates) > 0 else []
        
        return {
            "valid": len(dup_dates) == 0,
            "error": f"Found {len(dup_dates)} duplicate dates" if dup_dates else None,
            "duplicates": [str(d) for d in dup_dates[:10]]
        }
    
    def check_chronological_order(self, df: pd.DataFrame) -> Dict:
        """
        Check that dates are in chronological order.
        
        Args:
            df: DataFrame with date column
            
        Returns:
            Dictionary with validation results
        """
        if df is None or df.empty:
            return {"valid": True, "error": None}
        
        df["date"] = pd.to_datetime(df["date"])
        is_sorted = df["date"].is_monotonic_increasing
        
        return {
            "valid": is_sorted,
            "error": "Dates are not in chronological order" if not is_sorted else None
        }
    
    def validate(self, df: pd.DataFrame) -> Dict:
        """
        Run all consistency checks.
        
        Args:
            df: DataFrame to validate
            
        Returns:
            Dictionary with all validation results
        """
        results = {
            "overall_valid": True,
            "checks": {}
        }
        
        checks = [
            ("ohlc_logic", self.check_ohlc_logic),
            ("price_limits", self.check_price_limits),
            ("volume_non_negative", self.check_volume_non_negative),
            ("duplicate_dates", self.check_duplicate_dates),
            ("chronological_order", self.check_chronological_order),
        ]
        
        for name, check_func in checks:
            result = check_func(df)
            results["checks"][name] = result
            if not result["valid"]:
                results["overall_valid"] = False
        
        return results
