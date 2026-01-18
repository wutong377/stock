"""
Anomaly detection for market data.
"""
from typing import Dict, List
import pandas as pd
import numpy as np
from loguru import logger


class AnomalyDetector:
    """Detects statistical anomalies in market data."""
    
    def __init__(self, z_threshold: float = 3.0, iqr_multiplier: float = 1.5):
        """
        Initialize detector.
        
        Args:
            z_threshold: Z-score threshold for anomaly detection
            iqr_multiplier: IQR multiplier for outlier detection
        """
        self.z_threshold = z_threshold
        self.iqr_multiplier = iqr_multiplier
    
    def detect_price_anomalies_zscore(self, df: pd.DataFrame, column: str = "close") -> Dict:
        """
        Detect price anomalies using Z-score method.
        
        Args:
            df: DataFrame with price data
            column: Column to analyze
            
        Returns:
            Dictionary with anomaly information
        """
        if df is None or df.empty or column not in df.columns:
            return {"valid": True, "anomalies": []}
        
        df = df.copy()
        df["returns"] = df[column].pct_change()
        
        mean_ret = df["returns"].mean()
        std_ret = df["returns"].std()
        
        if std_ret == 0 or pd.isna(std_ret):
            return {"valid": True, "anomalies": []}
        
        df["z_score"] = (df["returns"] - mean_ret) / std_ret
        anomalies = df[df["z_score"].abs() > self.z_threshold]
        
        anomaly_list = []
        for _, row in anomalies.iterrows():
            anomaly_list.append({
                "date": str(row["date"]) if "date" in row else None,
                "price": float(row[column]),
                "return": float(row["returns"]) if not pd.isna(row["returns"]) else None,
                "z_score": float(row["z_score"]) if not pd.isna(row["z_score"]) else None
            })
        
        return {
            "valid": len(anomaly_list) == 0,
            "method": "z_score",
            "threshold": self.z_threshold,
            "anomaly_count": len(anomaly_list),
            "anomalies": anomaly_list[:20]  # Limit examples
        }
    
    def detect_volume_anomalies_iqr(self, df: pd.DataFrame) -> Dict:
        """
        Detect volume anomalies using IQR method.
        
        Args:
            df: DataFrame with volume data
            
        Returns:
            Dictionary with anomaly information
        """
        if df is None or df.empty or "volume" not in df.columns:
            return {"valid": True, "anomalies": []}
        
        df = df.copy()
        Q1 = df["volume"].quantile(0.25)
        Q3 = df["volume"].quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - self.iqr_multiplier * IQR
        upper_bound = Q3 + self.iqr_multiplier * IQR
        
        anomalies = df[(df["volume"] < lower_bound) | (df["volume"] > upper_bound)]
        
        anomaly_list = []
        for _, row in anomalies.iterrows():
            anomaly_list.append({
                "date": str(row["date"]) if "date" in row else None,
                "volume": int(row["volume"]),
                "type": "high" if row["volume"] > upper_bound else "low"
            })
        
        return {
            "valid": len(anomaly_list) == 0,
            "method": "iqr",
            "bounds": [float(lower_bound), float(upper_bound)],
            "anomaly_count": len(anomaly_list),
            "anomalies": anomaly_list[:20]
        }
    
    def detect_frozen_data(self, df: pd.DataFrame, column: str = "close", 
                           consecutive_days: int = 5) -> Dict:
        """
        Detect periods where data appears frozen (identical values).
        
        Args:
            df: DataFrame with price data
            column: Column to analyze
            consecutive_days: Min consecutive identical values to flag
            
        Returns:
            Dictionary with frozen period information
        """
        if df is None or df.empty or column not in df.columns:
            return {"valid": True, "frozen_periods": []}
        
        df = df.sort_values("date").reset_index(drop=True)
        
        # Find consecutive identical values
        df["value_changed"] = df[column] != df[column].shift(1)
        df["group"] = df["value_changed"].cumsum()
        
        group_counts = df.groupby("group").agg({
            "date": ["first", "last", "count"],
            column: "first"
        })
        group_counts.columns = ["start_date", "end_date", "count", "value"]
        
        frozen = group_counts[group_counts["count"] >= consecutive_days]
        
        frozen_periods = []
        for _, row in frozen.iterrows():
            frozen_periods.append({
                "start_date": str(row["start_date"]),
                "end_date": str(row["end_date"]),
                "days": int(row["count"]),
                "value": float(row["value"])
            })
        
        return {
            "valid": len(frozen_periods) == 0,
            "threshold_days": consecutive_days,
            "frozen_period_count": len(frozen_periods),
            "frozen_periods": frozen_periods
        }
    
    def detect_gap_anomalies(self, df: pd.DataFrame, gap_threshold: float = 0.05) -> Dict:
        """
        Detect abnormal price gaps (overnight gaps).
        
        Args:
            df: DataFrame with OHLC data
            gap_threshold: Minimum gap percentage to flag
            
        Returns:
            Dictionary with gap information
        """
        if df is None or df.empty:
            return {"valid": True, "gaps": []}
        
        required = ["open", "close", "date"]
        if not all(col in df.columns for col in required):
            return {"valid": True, "gaps": []}
        
        df = df.sort_values("date").reset_index(drop=True)
        df["prev_close"] = df["close"].shift(1)
        df["gap_pct"] = (df["open"] - df["prev_close"]) / df["prev_close"]
        
        # Find significant gaps
        gaps = df[df["gap_pct"].abs() > gap_threshold].dropna()
        
        gap_list = []
        for _, row in gaps.iterrows():
            gap_list.append({
                "date": str(row["date"]),
                "prev_close": float(row["prev_close"]),
                "open": float(row["open"]),
                "gap_pct": float(row["gap_pct"])
            })
        
        return {
            "valid": True,  # Gaps are not necessarily errors
            "gap_threshold": gap_threshold,
            "gap_count": len(gap_list),
            "gaps": gap_list[:20]
        }
    
    def detect_all(self, df: pd.DataFrame) -> Dict:
        """
        Run all anomaly detection methods.
        
        Args:
            df: DataFrame to analyze
            
        Returns:
            Dictionary with all detection results
        """
        results = {
            "overall_clean": True,
            "detections": {}
        }
        
        # Price anomalies (Z-score)
        price_result = self.detect_price_anomalies_zscore(df)
        results["detections"]["price_zscore"] = price_result
        if not price_result["valid"]:
            results["overall_clean"] = False
        
        # Volume anomalies (IQR)
        volume_result = self.detect_volume_anomalies_iqr(df)
        results["detections"]["volume_iqr"] = volume_result
        # Don't mark as invalid for volume anomalies (common on earnings days)
        
        # Frozen data
        frozen_result = self.detect_frozen_data(df)
        results["detections"]["frozen_data"] = frozen_result
        if not frozen_result["valid"]:
            results["overall_clean"] = False
        
        # Gaps (informational)
        gap_result = self.detect_gap_anomalies(df)
        results["detections"]["gaps"] = gap_result
        
        return results
