"""
US market data fetcher using yfinance.
"""
from typing import Optional, Dict, List
from datetime import datetime
import pandas as pd
import yfinance as yf
from loguru import logger

from .base import BaseFetcher


class USFetcher(BaseFetcher):
    """US market data fetcher using yfinance."""
    
    def fetch_stock_daily(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch daily stock data from yfinance.
        
        Args:
            symbol: Stock ticker (e.g., 'AAPL', 'MSFT')
            
        Returns:
            Standardized DataFrame
        """
        try:
            logger.info(f"Fetching US stock daily data for {symbol}")
            ticker = yf.Ticker(symbol)
            df = ticker.history(start=self.start_date, end=self.end_date, auto_adjust=True)
            
            if df is None or df.empty:
                logger.warning(f"No data returned for stock {symbol}")
                return None
            
            df = df.reset_index()
            df = df.rename(columns={
                "Date": "date",
                "Open": "open",
                "High": "high",
                "Low": "low",
                "Close": "close",
                "Volume": "volume",
            })
            
            df["symbol"] = symbol
            df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
            df = df[["date", "symbol", "open", "high", "low", "close", "volume"]]
            df = df.sort_values("date").reset_index(drop=True)
            
            logger.info(f"Fetched {len(df)} rows for stock {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch stock {symbol}: {e}")
            return None
    
    def fetch_index_daily(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch daily index data from yfinance.
        
        Args:
            symbol: Index ticker (e.g., '^GSPC' for S&P 500)
            
        Returns:
            Standardized DataFrame
        """
        try:
            logger.info(f"Fetching US index daily data for {symbol}")
            ticker = yf.Ticker(symbol)
            df = ticker.history(start=self.start_date, end=self.end_date, auto_adjust=True)
            
            if df is None or df.empty:
                logger.warning(f"No data returned for index {symbol}")
                return None
            
            df = df.reset_index()
            df = df.rename(columns={
                "Date": "date",
                "Open": "open",
                "High": "high",
                "Low": "low",
                "Close": "close",
                "Volume": "volume",
            })
            
            df["symbol"] = symbol
            df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
            df = df[["date", "symbol", "open", "high", "low", "close", "volume"]]
            df = df.sort_values("date").reset_index(drop=True)
            
            logger.info(f"Fetched {len(df)} rows for index {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch index {symbol}: {e}")
            return None
    
    def fetch_etf_daily(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch daily ETF data from yfinance.
        
        Args:
            symbol: ETF ticker (e.g., 'SPY', 'QQQ')
            
        Returns:
            Standardized DataFrame
        """
        # ETF data uses the same method as stocks in yfinance
        return self.fetch_stock_daily(symbol)
    
    def fetch_option_chain(self, underlying: str) -> Optional[Dict[str, pd.DataFrame]]:
        """
        Fetch option chain for a given underlying.
        
        Args:
            underlying: Underlying ticker (e.g., 'AAPL', 'SPY')
            
        Returns:
            Dictionary with 'calls' and 'puts' DataFrames
        """
        try:
            logger.info(f"Fetching US option chain for underlying {underlying}")
            ticker = yf.Ticker(underlying)
            
            # Get available expiration dates
            expirations = ticker.options
            
            if not expirations:
                logger.warning(f"No option expirations found for {underlying}")
                return None
            
            all_calls = []
            all_puts = []
            
            # Fetch options for each expiration (limit to next 6 expirations)
            for exp_date in expirations[:6]:
                try:
                    opt_chain = ticker.option_chain(exp_date)
                    
                    if opt_chain.calls is not None and not opt_chain.calls.empty:
                        calls = opt_chain.calls.copy()
                        calls["expiration"] = exp_date
                        calls["underlying"] = underlying
                        all_calls.append(calls)
                    
                    if opt_chain.puts is not None and not opt_chain.puts.empty:
                        puts = opt_chain.puts.copy()
                        puts["expiration"] = exp_date
                        puts["underlying"] = underlying
                        all_puts.append(puts)
                        
                except Exception as e:
                    logger.debug(f"Failed to fetch options for {underlying} exp {exp_date}: {e}")
                    continue
            
            if not all_calls and not all_puts:
                logger.warning(f"No option data fetched for {underlying}")
                return None
            
            result = {
                "calls": pd.concat(all_calls, ignore_index=True) if all_calls else pd.DataFrame(),
                "puts": pd.concat(all_puts, ignore_index=True) if all_puts else pd.DataFrame(),
                "expirations": list(expirations)
            }
            
            logger.info(f"Fetched {len(result['calls'])} calls and {len(result['puts'])} puts for {underlying}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to fetch option chain for {underlying}: {e}")
            return None
    
    def get_stock_list(self) -> Optional[pd.DataFrame]:
        """
        Get list of predefined US stocks.
        
        Note: yfinance doesn't have a stock list API, so we return predefined symbols.
        
        Returns:
            DataFrame with symbol and name
        """
        # Predefined list of major US stocks
        stocks = [
            ("AAPL", "Apple Inc."),
            ("MSFT", "Microsoft Corporation"),
            ("GOOGL", "Alphabet Inc."),
            ("AMZN", "Amazon.com Inc."),
            ("NVDA", "NVIDIA Corporation"),
            ("META", "Meta Platforms Inc."),
            ("TSLA", "Tesla Inc."),
            ("JPM", "JPMorgan Chase & Co."),
            ("BAC", "Bank of America Corporation"),
            ("GS", "Goldman Sachs Group Inc."),
            ("MS", "Morgan Stanley"),
            ("WFC", "Wells Fargo & Company"),
            ("BRK-B", "Berkshire Hathaway Inc."),
            ("JNJ", "Johnson & Johnson"),
            ("V", "Visa Inc."),
            ("PG", "Procter & Gamble Company"),
            ("HD", "Home Depot Inc."),
            ("MA", "Mastercard Incorporated"),
            ("UNH", "UnitedHealth Group Incorporated"),
            ("XOM", "Exxon Mobil Corporation"),
            ("CVX", "Chevron Corporation"),
        ]
        
        df = pd.DataFrame(stocks, columns=["symbol", "name"])
        logger.info(f"Returning {len(df)} predefined US stocks")
        return df
    
    def fetch_stock_info(self, symbol: str) -> Optional[Dict]:
        """
        Fetch stock information/metadata.
        
        Args:
            symbol: Stock ticker
            
        Returns:
            Dictionary with stock info
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return info
        except Exception as e:
            logger.error(f"Failed to fetch info for {symbol}: {e}")
            return None
