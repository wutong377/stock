"""
US market fundamental data fetcher using yfinance.
Includes: valuation, financials, shareholders, dividends.
"""
from typing import Optional, Dict, List
from datetime import datetime
import pandas as pd
import yfinance as yf
from loguru import logger


class USFundamentalFetcher:
    """US market fundamental data fetcher."""
    
    def __init__(self):
        logger.info("Initialized USFundamentalFetcher")
    
    # ==================== 估值指标 ====================
    
    def fetch_valuation(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch current valuation metrics.
        
        Args:
            symbol: Stock ticker
            
        Returns:
            DataFrame with valuation metrics
        """
        try:
            logger.info(f"Fetching valuation for {symbol}")
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            if not info:
                logger.warning(f"No info for {symbol}")
                return None
            
            valuation = {
                "symbol": symbol,
                "date": datetime.now().strftime("%Y-%m-%d"),
                "pe_trailing": info.get("trailingPE"),
                "pe_forward": info.get("forwardPE"),
                "peg_ratio": info.get("pegRatio"),
                "pb": info.get("priceToBook"),
                "ps_trailing": info.get("priceToSalesTrailing12Months"),
                "enterprise_value": info.get("enterpriseValue"),
                "ev_to_revenue": info.get("enterpriseToRevenue"),
                "ev_to_ebitda": info.get("enterpriseToEbitda"),
                "market_cap": info.get("marketCap"),
                "beta": info.get("beta"),
                "52w_high": info.get("fiftyTwoWeekHigh"),
                "52w_low": info.get("fiftyTwoWeekLow"),
            }
            
            df = pd.DataFrame([valuation])
            logger.info(f"Fetched valuation for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch valuation for {symbol}: {e}")
            return None
    
    # ==================== 财务报表 ====================
    
    def fetch_income_statement(self, symbol: str, quarterly: bool = True) -> Optional[pd.DataFrame]:
        """
        Fetch income statement.
        
        Args:
            symbol: Stock ticker
            quarterly: True for quarterly, False for annual
            
        Returns:
            DataFrame with income statement
        """
        try:
            logger.info(f"Fetching income statement for {symbol}")
            ticker = yf.Ticker(symbol)
            
            if quarterly:
                df = ticker.quarterly_income_stmt
            else:
                df = ticker.income_stmt
            
            if df is None or df.empty:
                logger.warning(f"No income statement for {symbol}")
                return None
            
            df = df.T.reset_index()
            df = df.rename(columns={"index": "date"})
            df["symbol"] = symbol
            df["period"] = "quarterly" if quarterly else "annual"
            
            logger.info(f"Fetched {len(df)} income statement records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch income statement for {symbol}: {e}")
            return None
    
    def fetch_balance_sheet(self, symbol: str, quarterly: bool = True) -> Optional[pd.DataFrame]:
        """
        Fetch balance sheet.
        
        Args:
            symbol: Stock ticker
            quarterly: True for quarterly, False for annual
            
        Returns:
            DataFrame with balance sheet
        """
        try:
            logger.info(f"Fetching balance sheet for {symbol}")
            ticker = yf.Ticker(symbol)
            
            if quarterly:
                df = ticker.quarterly_balance_sheet
            else:
                df = ticker.balance_sheet
            
            if df is None or df.empty:
                logger.warning(f"No balance sheet for {symbol}")
                return None
            
            df = df.T.reset_index()
            df = df.rename(columns={"index": "date"})
            df["symbol"] = symbol
            df["period"] = "quarterly" if quarterly else "annual"
            
            logger.info(f"Fetched {len(df)} balance sheet records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch balance sheet for {symbol}: {e}")
            return None
    
    def fetch_cashflow(self, symbol: str, quarterly: bool = True) -> Optional[pd.DataFrame]:
        """
        Fetch cash flow statement.
        
        Args:
            symbol: Stock ticker
            quarterly: True for quarterly, False for annual
            
        Returns:
            DataFrame with cash flow
        """
        try:
            logger.info(f"Fetching cash flow for {symbol}")
            ticker = yf.Ticker(symbol)
            
            if quarterly:
                df = ticker.quarterly_cashflow
            else:
                df = ticker.cashflow
            
            if df is None or df.empty:
                logger.warning(f"No cash flow for {symbol}")
                return None
            
            df = df.T.reset_index()
            df = df.rename(columns={"index": "date"})
            df["symbol"] = symbol
            df["period"] = "quarterly" if quarterly else "annual"
            
            logger.info(f"Fetched {len(df)} cash flow records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch cash flow for {symbol}: {e}")
            return None
    
    # ==================== 股东信息 ====================
    
    def fetch_institutional_holders(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch institutional holders.
        
        Args:
            symbol: Stock ticker
            
        Returns:
            DataFrame with institutional holders
        """
        try:
            logger.info(f"Fetching institutional holders for {symbol}")
            ticker = yf.Ticker(symbol)
            df = ticker.institutional_holders
            
            if df is None or df.empty:
                logger.warning(f"No institutional holders for {symbol}")
                return None
            
            df["symbol"] = symbol
            df["date"] = datetime.now().strftime("%Y-%m-%d")
            
            logger.info(f"Fetched {len(df)} institutional holders for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch institutional holders for {symbol}: {e}")
            return None
    
    def fetch_major_holders(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch major holders breakdown.
        
        Args:
            symbol: Stock ticker
            
        Returns:
            DataFrame with major holders
        """
        try:
            logger.info(f"Fetching major holders for {symbol}")
            ticker = yf.Ticker(symbol)
            df = ticker.major_holders
            
            if df is None or df.empty:
                logger.warning(f"No major holders for {symbol}")
                return None
            
            df["symbol"] = symbol
            df["date"] = datetime.now().strftime("%Y-%m-%d")
            
            logger.info(f"Fetched major holders for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch major holders for {symbol}: {e}")
            return None
    
    def fetch_insider_transactions(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch insider transactions.
        
        Args:
            symbol: Stock ticker
            
        Returns:
            DataFrame with insider transactions
        """
        try:
            logger.info(f"Fetching insider transactions for {symbol}")
            ticker = yf.Ticker(symbol)
            df = ticker.insider_transactions
            
            if df is None or df.empty:
                return None
            
            df["symbol"] = symbol
            logger.info(f"Fetched {len(df)} insider transactions for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch insider transactions for {symbol}: {e}")
            return None
    
    # ==================== 分红与拆股 ====================
    
    def fetch_dividends(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch dividend history.
        
        Args:
            symbol: Stock ticker
            
        Returns:
            DataFrame with dividends
        """
        try:
            logger.info(f"Fetching dividends for {symbol}")
            ticker = yf.Ticker(symbol)
            dividends = ticker.dividends
            
            if dividends is None or dividends.empty:
                logger.warning(f"No dividend data for {symbol}")
                return None
            
            df = dividends.reset_index()
            df.columns = ["date", "dividend"]
            df["symbol"] = symbol
            df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
            
            logger.info(f"Fetched {len(df)} dividend records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch dividends for {symbol}: {e}")
            return None
    
    def fetch_splits(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch stock split history.
        
        Args:
            symbol: Stock ticker
            
        Returns:
            DataFrame with splits
        """
        try:
            logger.info(f"Fetching splits for {symbol}")
            ticker = yf.Ticker(symbol)
            splits = ticker.splits
            
            if splits is None or splits.empty:
                return None
            
            df = splits.reset_index()
            df.columns = ["date", "split_ratio"]
            df["symbol"] = symbol
            df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None)
            
            logger.info(f"Fetched {len(df)} split records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch splits for {symbol}: {e}")
            return None
    
    # ==================== 综合基本面 ====================
    
    def fetch_all_fundamentals(self, symbol: str) -> Optional[Dict[str, pd.DataFrame]]:
        """
        Fetch all fundamental data for a symbol.
        
        Args:
            symbol: Stock ticker
            
        Returns:
            Dictionary with all fundamental data
        """
        result = {}
        
        # Valuation
        val = self.fetch_valuation(symbol)
        if val is not None:
            result["valuation"] = val
        
        # Income statement
        income = self.fetch_income_statement(symbol)
        if income is not None:
            result["income_statement"] = income
        
        # Balance sheet
        balance = self.fetch_balance_sheet(symbol)
        if balance is not None:
            result["balance_sheet"] = balance
        
        # Cash flow
        cashflow = self.fetch_cashflow(symbol)
        if cashflow is not None:
            result["cashflow"] = cashflow
        
        # Institutional holders
        inst = self.fetch_institutional_holders(symbol)
        if inst is not None:
            result["institutional_holders"] = inst
        
        # Dividends
        div = self.fetch_dividends(symbol)
        if div is not None:
            result["dividends"] = div
        
        return result if result else None
