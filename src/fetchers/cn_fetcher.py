"""
China A-share market data fetcher using AKShare.
"""
from typing import Optional, Dict, List
import pandas as pd
import akshare as ak
from loguru import logger

from .base import BaseFetcher


class CNFetcher(BaseFetcher):
    """China A-share market data fetcher using AKShare."""
    
    # Column mappings for standardization
    STOCK_COLUMN_MAP = {
        "日期": "date",
        "开盘": "open",
        "最高": "high",
        "最低": "low",
        "收盘": "close",
        "成交量": "volume",
        "成交额": "amount",
        "涨跌幅": "pct_change",
        "涨跌额": "change",
        "换手率": "turnover",
    }
    
    INDEX_COLUMN_MAP = {
        "date": "date",
        "open": "open",
        "high": "high",
        "low": "low",
        "close": "close",
        "volume": "volume",
    }
    
    ETF_COLUMN_MAP = {
        "日期": "date",
        "开盘": "open",
        "最高": "high",
        "最低": "low",
        "收盘": "close",
        "成交量": "volume",
        "成交额": "amount",
        "换手率": "turnover",
    }
    
    def fetch_stock_daily(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch daily stock data from AKShare.
        
        Args:
            symbol: Stock code (e.g., '000001', '600000')
            
        Returns:
            Standardized DataFrame
        """
        try:
            logger.info(f"Fetching CN stock daily data for {symbol}")
            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=self.start_date.replace("-", ""),
                end_date=self.end_date.replace("-", ""),
                adjust="qfq"  # 前复权
            )
            
            if df is None or df.empty:
                logger.warning(f"No data returned for stock {symbol}")
                return None
            
            df = self.standardize_columns(df, self.STOCK_COLUMN_MAP)
            df["symbol"] = symbol
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values("date").reset_index(drop=True)
            
            logger.info(f"Fetched {len(df)} rows for stock {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch stock {symbol}: {e}")
            return None
    
    def fetch_index_daily(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch daily index data from AKShare.
        
        Args:
            symbol: Index code (e.g., '000001', '000300')
            
        Returns:
            Standardized DataFrame
        """
        try:
            logger.info(f"Fetching CN index daily data for {symbol}")
            df = ak.stock_zh_index_daily(symbol=f"sh{symbol}" if symbol.startswith("0") else f"sz{symbol}")
            
            if df is None or df.empty:
                logger.warning(f"No data returned for index {symbol}")
                return None
            
            df = self.standardize_columns(df, self.INDEX_COLUMN_MAP)
            df["date"] = pd.to_datetime(df["date"])
            
            # Filter by date range
            df = df[(df["date"] >= self.start_date) & (df["date"] <= self.end_date)]
            df["symbol"] = symbol
            df = df.sort_values("date").reset_index(drop=True)
            
            logger.info(f"Fetched {len(df)} rows for index {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch index {symbol}: {e}")
            return None
    
    def fetch_etf_daily(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch daily ETF data from AKShare.
        
        Args:
            symbol: ETF code (e.g., '510050', '510300')
            
        Returns:
            Standardized DataFrame
        """
        try:
            logger.info(f"Fetching CN ETF daily data for {symbol}")
            df = ak.fund_etf_hist_em(
                symbol=symbol,
                period="daily",
                start_date=self.start_date.replace("-", ""),
                end_date=self.end_date.replace("-", ""),
                adjust="qfq"
            )
            
            if df is None or df.empty:
                logger.warning(f"No data returned for ETF {symbol}")
                return None
            
            df = self.standardize_columns(df, self.ETF_COLUMN_MAP)
            df["symbol"] = symbol
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values("date").reset_index(drop=True)
            
            logger.info(f"Fetched {len(df)} rows for ETF {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch ETF {symbol}: {e}")
            return None
    
    def fetch_option_chain(self, underlying: str) -> Optional[Dict[str, pd.DataFrame]]:
        """
        Fetch option chain for a given underlying (50ETF, 300ETF).
        
        Args:
            underlying: Underlying code (e.g., '510050')
            
        Returns:
            Dictionary with option data
        """
        try:
            logger.info(f"Fetching CN option chain for underlying {underlying}")
            
            # Map underlying to exchange
            if underlying in ["510050", "510300"]:
                exchange = "SSE"  # Shanghai
            elif underlying in ["159919"]:
                exchange = "SZSE"  # Shenzhen
            else:
                logger.warning(f"Unknown underlying for options: {underlying}")
                return None
            
            # Get option list
            option_codes = ak.option_sse_list_sina(symbol=f"{underlying}", exchange="null")
            
            if option_codes is None or option_codes.empty:
                logger.warning(f"No option codes returned for {underlying}")
                return None
            
            all_options = []
            
            # Fetch data for each option contract
            for code in option_codes["合约交易代码"].tolist()[:50]:  # Limit to avoid rate limiting
                try:
                    df = ak.option_sse_daily_sina(symbol=code)
                    if df is not None and not df.empty:
                        df["contract_code"] = code
                        df["underlying"] = underlying
                        all_options.append(df)
                except Exception as e:
                    logger.debug(f"Failed to fetch option {code}: {e}")
                    continue
            
            if not all_options:
                logger.warning(f"No option data fetched for {underlying}")
                return None
            
            result_df = pd.concat(all_options, ignore_index=True)
            
            # Separate calls and puts
            calls = result_df[result_df["contract_code"].str.contains("C", na=False)]
            puts = result_df[result_df["contract_code"].str.contains("P", na=False)]
            
            logger.info(f"Fetched {len(calls)} calls and {len(puts)} puts for {underlying}")
            return {
                "calls": calls,
                "puts": puts,
                "all": result_df
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch option chain for {underlying}: {e}")
            return None
    
    def get_stock_list(self) -> Optional[pd.DataFrame]:
        """
        Get list of all A-share stocks.
        
        Returns:
            DataFrame with symbol and name
        """
        try:
            logger.info("Fetching CN stock list")
            df = ak.stock_zh_a_spot_em()
            
            if df is None or df.empty:
                logger.warning("No stock list returned")
                return None
            
            result = df[["代码", "名称"]].copy()
            result.columns = ["symbol", "name"]
            
            logger.info(f"Fetched {len(result)} stocks")
            return result
            
        except Exception as e:
            logger.error(f"Failed to fetch stock list: {e}")
            return None
    
    def get_hs300_constituents(self) -> Optional[List[str]]:
        """
        Get constituent stocks of CSI 300 index.
        
        Returns:
            List of stock symbols
        """
        try:
            logger.info("Fetching HS300 constituents")
            df = ak.index_stock_cons(symbol="000300")
            
            if df is None or df.empty:
                return None
            
            symbols = df["品种代码"].tolist()
            logger.info(f"Fetched {len(symbols)} HS300 constituents")
            return symbols
            
        except Exception as e:
            logger.error(f"Failed to fetch HS300 constituents: {e}")
            return None
    
    def get_zz500_constituents(self) -> Optional[List[str]]:
        """
        Get constituent stocks of CSI 500 index.
        
        Returns:
            List of stock symbols
        """
        try:
            logger.info("Fetching ZZ500 constituents")
            df = ak.index_stock_cons(symbol="000905")
            
            if df is None or df.empty:
                return None
            
            symbols = df["品种代码"].tolist()
            logger.info(f"Fetched {len(symbols)} ZZ500 constituents")
            return symbols
            
        except Exception as e:
            logger.error(f"Failed to fetch ZZ500 constituents: {e}")
            return None
