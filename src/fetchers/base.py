"""
Base fetcher abstract class.
"""
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
import pandas as pd
from loguru import logger


class BaseFetcher(ABC):
    """Abstract base class for data fetchers."""
    
    def __init__(self, start_date: str, end_date: str):
        """
        Initialize the fetcher.
        
        Args:
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
        """
        self.start_date = start_date
        self.end_date = end_date
        logger.info(f"Initialized {self.__class__.__name__} with date range: {start_date} to {end_date}")
    
    @abstractmethod
    def fetch_stock_daily(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch daily stock data.
        
        Args:
            symbol: Stock symbol (e.g., '000001' for A-shares, 'AAPL' for US)
            
        Returns:
            DataFrame with columns: date, open, high, low, close, volume, amount
            Returns None if fetch fails.
        """
        pass
    
    @abstractmethod
    def fetch_index_daily(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch daily index data.
        
        Args:
            symbol: Index symbol
            
        Returns:
            DataFrame with columns: date, open, high, low, close, volume
        """
        pass
    
    @abstractmethod
    def fetch_etf_daily(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch daily ETF data.
        
        Args:
            symbol: ETF symbol
            
        Returns:
            DataFrame with columns: date, open, high, low, close, volume, amount
        """
        pass
    
    @abstractmethod
    def fetch_option_chain(self, underlying: str) -> Optional[Dict[str, pd.DataFrame]]:
        """
        Fetch option chain for a given underlying.
        
        Args:
            underlying: Underlying asset symbol
            
        Returns:
            Dictionary with 'calls' and 'puts' DataFrames
        """
        pass
    
    @abstractmethod
    def get_stock_list(self) -> Optional[pd.DataFrame]:
        """
        Get list of available stocks.
        
        Returns:
            DataFrame with columns: symbol, name
        """
        pass
    
    def standardize_columns(self, df: pd.DataFrame, column_map: Dict[str, str]) -> pd.DataFrame:
        """
        Standardize column names.
        
        Args:
            df: Input DataFrame
            column_map: Mapping from source column names to standard names
            
        Returns:
            DataFrame with standardized column names
        """
        df = df.copy()
        df.rename(columns=column_map, inplace=True)
        return df
    
    def validate_dataframe(self, df: pd.DataFrame, required_columns: List[str]) -> bool:
        """
        Validate that DataFrame has required columns.
        
        Args:
            df: DataFrame to validate
            required_columns: List of required column names
            
        Returns:
            True if valid, False otherwise
        """
        if df is None or df.empty:
            return False
        missing = set(required_columns) - set(df.columns)
        if missing:
            logger.warning(f"Missing columns: {missing}")
            return False
        return True
