"""
China A-share fundamental data fetcher using AKShare.
Includes: valuation, financials, shareholders, dividends, industry.
"""
from typing import Optional, Dict, List
from datetime import datetime
import pandas as pd
import akshare as ak
from loguru import logger


class CNFundamentalFetcher:
    """China A-share fundamental data fetcher."""
    
    def __init__(self):
        logger.info("Initialized CNFundamentalFetcher")
    
    # ==================== 指数成分股 ====================
    
    def fetch_index_constituents(self, index_code: str) -> Optional[pd.DataFrame]:
        """
        Fetch index constituent stocks.
        
        Args:
            index_code: Index code (e.g., '000300' for HS300)
            
        Returns:
            DataFrame with columns: symbol, name, weight
        """
        try:
            logger.info(f"Fetching constituents for index {index_code}")
            df = ak.index_stock_cons(symbol=index_code)
            
            if df is None or df.empty:
                logger.warning(f"No constituents found for {index_code}")
                return None
            
            # Standardize columns
            df = df.rename(columns={
                "品种代码": "symbol",
                "品种名称": "name",
            })
            df["index_code"] = index_code
            df["date"] = datetime.now().strftime("%Y-%m-%d")
            
            logger.info(f"Fetched {len(df)} constituents for {index_code}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch constituents for {index_code}: {e}")
            return None
    
    def fetch_index_weights(self, index_code: str) -> Optional[pd.DataFrame]:
        """
        Fetch index constituent weights from CSIndex.
        
        Args:
            index_code: Index code
            
        Returns:
            DataFrame with weights
        """
        try:
            logger.info(f"Fetching weights for index {index_code}")
            df = ak.index_stock_cons_weight_csindex(symbol=index_code)
            
            if df is None or df.empty:
                return None
            
            df["index_code"] = index_code
            logger.info(f"Fetched {len(df)} weight records for {index_code}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch weights for {index_code}: {e}")
            return None
    
    # ==================== 估值指标 ====================
    
    def fetch_valuation(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch valuation indicators (PE, PB, PS, etc.).
        
        Args:
            symbol: Stock code
            
        Returns:
            DataFrame with valuation metrics
        """
        try:
            logger.info(f"Fetching valuation for {symbol}")
            df = ak.stock_a_lg_indicator(symbol=symbol)
            
            if df is None or df.empty:
                logger.warning(f"No valuation data for {symbol}")
                return None
            
            # Standardize columns
            df = df.rename(columns={
                "trade_date": "date",
                "pe": "pe_ttm",
                "pe_ttm": "pe_ttm",
                "pb": "pb",
                "ps": "ps_ttm",
                "ps_ttm": "ps_ttm",
                "dv_ratio": "dividend_yield",
                "dv_ttm": "dividend_yield_ttm",
                "total_mv": "market_cap",
            })
            df["symbol"] = symbol
            df["date"] = pd.to_datetime(df["date"])
            
            logger.info(f"Fetched {len(df)} valuation records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch valuation for {symbol}: {e}")
            return None
    
    # ==================== 财务报表 ====================
    
    def fetch_financial_report(self, symbol: str, report_type: str = "income") -> Optional[pd.DataFrame]:
        """
        Fetch financial report data.
        
        Args:
            symbol: Stock code
            report_type: 'income', 'balance', 'cashflow'
            
        Returns:
            DataFrame with financial data
        """
        try:
            logger.info(f"Fetching {report_type} report for {symbol}")
            
            type_map = {
                "income": "利润表",
                "balance": "资产负债表", 
                "cashflow": "现金流量表"
            }
            
            df = ak.stock_financial_report_sina(
                stock=symbol,
                symbol=type_map.get(report_type, "利润表")
            )
            
            if df is None or df.empty:
                logger.warning(f"No {report_type} data for {symbol}")
                return None
            
            df["symbol"] = symbol
            df["report_type"] = report_type
            
            logger.info(f"Fetched {len(df)} {report_type} records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch {report_type} for {symbol}: {e}")
            return None
    
    def fetch_financial_indicators(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch key financial indicators (ROE, ROA, etc.).
        
        Args:
            symbol: Stock code
            
        Returns:
            DataFrame with financial indicators
        """
        try:
            logger.info(f"Fetching financial indicators for {symbol}")
            df = ak.stock_financial_analysis_indicator(symbol=symbol)
            
            if df is None or df.empty:
                return None
            
            df["symbol"] = symbol
            logger.info(f"Fetched {len(df)} indicator records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch indicators for {symbol}: {e}")
            return None
    
    # ==================== 股东信息 ====================
    
    def fetch_top_shareholders(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch top 10 shareholders.
        
        Args:
            symbol: Stock code
            
        Returns:
            DataFrame with shareholder info
        """
        try:
            logger.info(f"Fetching top shareholders for {symbol}")
            df = ak.stock_gdfx_free_holding_detail_em(symbol=symbol)
            
            if df is None or df.empty:
                logger.warning(f"No shareholder data for {symbol}")
                return None
            
            df["symbol"] = symbol
            logger.info(f"Fetched {len(df)} shareholder records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch shareholders for {symbol}: {e}")
            return None
    
    def fetch_shareholder_count(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch shareholder count history.
        
        Args:
            symbol: Stock code
            
        Returns:
            DataFrame with shareholder count
        """
        try:
            logger.info(f"Fetching shareholder count for {symbol}")
            df = ak.stock_hold_num_cninfo(symbol=symbol)
            
            if df is None or df.empty:
                return None
            
            df["symbol"] = symbol
            logger.info(f"Fetched {len(df)} count records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch shareholder count for {symbol}: {e}")
            return None
    
    def fetch_institutional_holdings(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch institutional holdings.
        
        Args:
            symbol: Stock code
            
        Returns:
            DataFrame with institutional holdings
        """
        try:
            logger.info(f"Fetching institutional holdings for {symbol}")
            df = ak.stock_institute_hold(symbol=symbol)
            
            if df is None or df.empty:
                return None
            
            df["symbol"] = symbol
            logger.info(f"Fetched {len(df)} institutional records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch institutional holdings for {symbol}: {e}")
            return None
    
    # ==================== 分红配股 ====================
    
    def fetch_dividend_history(self, symbol: str) -> Optional[pd.DataFrame]:
        """
        Fetch dividend history.
        
        Args:
            symbol: Stock code
            
        Returns:
            DataFrame with dividend history
        """
        try:
            logger.info(f"Fetching dividend history for {symbol}")
            df = ak.stock_history_dividend_detail(symbol=symbol, indicator="分红")
            
            if df is None or df.empty:
                logger.warning(f"No dividend data for {symbol}")
                return None
            
            df["symbol"] = symbol
            logger.info(f"Fetched {len(df)} dividend records for {symbol}")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch dividends for {symbol}: {e}")
            return None
    
    # ==================== 行业分类 ====================
    
    def fetch_sw_industry(self) -> Optional[pd.DataFrame]:
        """
        Fetch Shenwan industry classification.
        
        Returns:
            DataFrame with industry mapping
        """
        try:
            logger.info("Fetching Shenwan industry classification")
            df = ak.stock_board_industry_name_em()
            
            if df is None or df.empty:
                return None
            
            logger.info(f"Fetched {len(df)} industry categories")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch SW industry: {e}")
            return None
    
    def fetch_stock_industry(self, symbol: str) -> Optional[Dict]:
        """
        Fetch stock's industry classification.
        
        Args:
            symbol: Stock code
            
        Returns:
            Dictionary with industry info
        """
        try:
            df = ak.stock_individual_info_em(symbol=symbol)
            
            if df is None or df.empty:
                return None
            
            # Extract industry from info
            info_dict = dict(zip(df["item"], df["value"]))
            return {
                "symbol": symbol,
                "industry": info_dict.get("行业", ""),
                "sector": info_dict.get("板块", ""),
            }
            
        except Exception as e:
            logger.error(f"Failed to fetch industry for {symbol}: {e}")
            return None
    
    def fetch_concept_boards(self) -> Optional[pd.DataFrame]:
        """
        Fetch concept board list.
        
        Returns:
            DataFrame with concept boards
        """
        try:
            logger.info("Fetching concept boards")
            df = ak.stock_board_concept_name_em()
            
            if df is None or df.empty:
                return None
            
            logger.info(f"Fetched {len(df)} concept boards")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch concept boards: {e}")
            return None
