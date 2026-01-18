"""
Date utility functions.
"""
from datetime import datetime, timedelta
from typing import List, Optional
import pandas as pd
from loguru import logger


def get_trading_days(start_date: str, end_date: str, market: str = "cn") -> List[str]:
    """
    Get list of trading days between start and end date.
    
    Args:
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        market: 'cn' or 'us'
        
    Returns:
        List of trading day strings in YYYY-MM-DD format
    """
    try:
        if market == "cn":
            import akshare as ak
            # Get A-share trading calendar
            df = ak.tool_trade_date_hist_sina()
            df["trade_date"] = pd.to_datetime(df["trade_date"])
            mask = (df["trade_date"] >= start_date) & (df["trade_date"] <= end_date)
            trading_days = df.loc[mask, "trade_date"].dt.strftime("%Y-%m-%d").tolist()
        else:
            # For US market, use pandas business day calendar
            # This is approximate - doesn't account for US holidays
            dates = pd.bdate_range(start=start_date, end=end_date)
            trading_days = dates.strftime("%Y-%m-%d").tolist()
        
        return trading_days
        
    except Exception as e:
        logger.error(f"Failed to get trading days: {e}")
        return []


def is_trading_day(date_str: str, market: str = "cn") -> bool:
    """
    Check if a date is a trading day.
    
    Args:
        date_str: Date in YYYY-MM-DD format
        market: 'cn' or 'us'
        
    Returns:
        True if trading day
    """
    trading_days = get_trading_days(date_str, date_str, market)
    return len(trading_days) > 0


def get_last_n_trading_days(n: int, end_date: Optional[str] = None, market: str = "cn") -> List[str]:
    """
    Get the last N trading days.
    
    Args:
        n: Number of trading days
        end_date: End date (default: today)
        market: 'cn' or 'us'
        
    Returns:
        List of trading day strings
    """
    if end_date is None:
        end_date = datetime.now().strftime("%Y-%m-%d")
    
    # Look back further than needed to ensure we get enough trading days
    start_date = (datetime.strptime(end_date, "%Y-%m-%d") - timedelta(days=n * 2)).strftime("%Y-%m-%d")
    
    trading_days = get_trading_days(start_date, end_date, market)
    return trading_days[-n:] if len(trading_days) >= n else trading_days


def parse_date(date_input) -> Optional[datetime]:
    """
    Parse various date formats to datetime.
    
    Args:
        date_input: Date in various formats (str, datetime, Timestamp)
        
    Returns:
        datetime object or None
    """
    if date_input is None:
        return None
    
    if isinstance(date_input, datetime):
        return date_input
    
    if isinstance(date_input, pd.Timestamp):
        return date_input.to_pydatetime()
    
    if isinstance(date_input, str):
        for fmt in ["%Y-%m-%d", "%Y%m%d", "%Y/%m/%d"]:
            try:
                return datetime.strptime(date_input, fmt)
            except ValueError:
                continue
    
    return None
