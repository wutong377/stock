"""
Parquet storage management.
"""
from pathlib import Path
from typing import Optional, List, Tuple
from datetime import datetime
import pandas as pd
from loguru import logger


class ParquetStore:
    """Parquet file storage manager."""
    
    def __init__(self, data_dir: Path):
        """
        Initialize the store.
        
        Args:
            data_dir: Root directory for data storage
        """
        self.data_dir = Path(data_dir)
        self._ensure_directories()
        logger.info(f"Initialized ParquetStore at {self.data_dir}")
    
    def _ensure_directories(self):
        """Create directory structure if not exists."""
        # Market data types
        market_types = ["stock", "index", "etf", "option"]
        # Fundamental data types
        cn_fundamental_types = ["valuation", "financial", "shareholder", "dividend", "industry", "constituents"]
        us_fundamental_types = ["fundamentals"]
        
        for market in ["cn", "us"]:
            for asset_type in market_types:
                path = self.data_dir / market / asset_type
                path.mkdir(parents=True, exist_ok=True)
        
        # CN fundamental directories
        for asset_type in cn_fundamental_types:
            path = self.data_dir / "cn" / asset_type
            path.mkdir(parents=True, exist_ok=True)
        
        # US fundamental directories
        for asset_type in us_fundamental_types:
            path = self.data_dir / "us" / asset_type
            path.mkdir(parents=True, exist_ok=True)
    
    def _get_path(self, market: str, asset_type: str, symbol: str) -> Path:
        """
        Get file path for a symbol.
        
        Args:
            market: 'cn' or 'us'
            asset_type: 'stock', 'index', 'etf', or 'option'
            symbol: Symbol/ticker
            
        Returns:
            Full file path
        """
        # Clean symbol for filename (handle special characters like ^GSPC)
        clean_symbol = symbol.replace("^", "").replace("-", "_")
        return self.data_dir / market / asset_type / f"{clean_symbol}.parquet"
    
    def save(self, df: pd.DataFrame, market: str, asset_type: str, symbol: str) -> bool:
        """
        Save DataFrame to Parquet file.
        
        Args:
            df: DataFrame to save
            market: 'cn' or 'us'
            asset_type: 'stock', 'index', 'etf', or 'option'
            symbol: Symbol/ticker
            
        Returns:
            True if successful
        """
        try:
            if df is None or df.empty:
                logger.warning(f"Empty DataFrame, not saving {symbol}")
                return False
            
            path = self._get_path(market, asset_type, symbol)
            # Ensure directory exists
            path.parent.mkdir(parents=True, exist_ok=True)
            
            df.to_parquet(path, index=False, compression="snappy")
            logger.info(f"Saved {len(df)} rows to {path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save {symbol}: {e}")
            return False
    
    def load(self, market: str, asset_type: str, symbol: str) -> Optional[pd.DataFrame]:
        """
        Load DataFrame from Parquet file.
        
        Args:
            market: 'cn' or 'us'
            asset_type: 'stock', 'index', 'etf', or 'option'
            symbol: Symbol/ticker
            
        Returns:
            DataFrame or None if not found
        """
        try:
            path = self._get_path(market, asset_type, symbol)
            
            if not path.exists():
                logger.warning(f"File not found: {path}")
                return None
            
            df = pd.read_parquet(path)
            logger.info(f"Loaded {len(df)} rows from {path}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to load {symbol}: {e}")
            return None
    
    def append(self, df: pd.DataFrame, market: str, asset_type: str, symbol: str,
               date_column: str = "date") -> bool:
        """
        Append data to existing Parquet file (deduplicating by date).
        
        Args:
            df: New DataFrame to append
            market: 'cn' or 'us'
            asset_type: 'stock', 'index', 'etf', or 'option'
            symbol: Symbol/ticker
            date_column: Column to use for deduplication
            
        Returns:
            True if successful
        """
        try:
            existing = self.load(market, asset_type, symbol)
            
            if existing is not None and not existing.empty:
                # Combine and deduplicate
                combined = pd.concat([existing, df], ignore_index=True)
                combined = combined.drop_duplicates(subset=[date_column], keep="last")
                combined = combined.sort_values(date_column).reset_index(drop=True)
                return self.save(combined, market, asset_type, symbol)
            else:
                return self.save(df, market, asset_type, symbol)
                
        except Exception as e:
            logger.error(f"Failed to append to {symbol}: {e}")
            return False
    
    def list_symbols(self, market: str, asset_type: str) -> List[str]:
        """
        List all symbols with stored data.
        
        Args:
            market: 'cn' or 'us'
            asset_type: 'stock', 'index', 'etf', or 'option'
            
        Returns:
            List of symbols
        """
        path = self.data_dir / market / asset_type
        
        if not path.exists():
            return []
        
        symbols = [f.stem for f in path.glob("*.parquet")]
        return sorted(symbols)
    
    def get_date_range(self, market: str, asset_type: str, symbol: str,
                       date_column: str = "date") -> Optional[Tuple[datetime, datetime]]:
        """
        Get date range of stored data.
        
        Args:
            market: 'cn' or 'us'
            asset_type: 'stock', 'index', 'etf', or 'option'
            symbol: Symbol/ticker
            date_column: Date column name
            
        Returns:
            Tuple of (min_date, max_date) or None
        """
        df = self.load(market, asset_type, symbol)
        
        if df is None or df.empty or date_column not in df.columns:
            return None
        
        df[date_column] = pd.to_datetime(df[date_column])
        return (df[date_column].min(), df[date_column].max())
    
    def get_stats(self) -> pd.DataFrame:
        """
        Get statistics of all stored data.
        
        Returns:
            DataFrame with storage statistics
        """
        stats = []
        
        for market in ["cn", "us"]:
            for asset_type in ["stock", "index", "etf", "option"]:
                symbols = self.list_symbols(market, asset_type)
                
                for symbol in symbols:
                    path = self._get_path(market, asset_type, symbol)
                    date_range = self.get_date_range(market, asset_type, symbol)
                    
                    df = self.load(market, asset_type, symbol)
                    rows = len(df) if df is not None else 0
                    
                    stats.append({
                        "market": market,
                        "asset_type": asset_type,
                        "symbol": symbol,
                        "rows": rows,
                        "file_size_kb": path.stat().st_size / 1024 if path.exists() else 0,
                        "start_date": date_range[0] if date_range else None,
                        "end_date": date_range[1] if date_range else None,
                    })
        
        return pd.DataFrame(stats)
    
    def delete(self, market: str, asset_type: str, symbol: str) -> bool:
        """
        Delete stored data for a symbol.
        
        Args:
            market: 'cn' or 'us'
            asset_type: 'stock', 'index', 'etf', or 'option'
            symbol: Symbol/ticker
            
        Returns:
            True if deleted, False if not found
        """
        path = self._get_path(market, asset_type, symbol)
        
        if path.exists():
            path.unlink()
            logger.info(f"Deleted {path}")
            return True
        
        return False
