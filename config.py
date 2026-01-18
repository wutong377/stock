"""
Stock & Option Data Management System - Configuration
"""
from pathlib import Path
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from typing import List


@dataclass
class Config:
    """Global configuration for the data management system."""
    
    # Project root directory
    PROJECT_ROOT: Path = field(default_factory=lambda: Path(__file__).parent)
    
    # Data storage directory
    DATA_DIR: Path = field(default_factory=lambda: Path(__file__).parent / "data")
    
    # Date range (default: 1 year)
    END_DATE: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    START_DATE: str = field(default_factory=lambda: (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d"))
    
    # ===== A股标的配置 =====
    # 指数代码
    CN_INDEX_SYMBOLS: List[str] = field(default_factory=lambda: [
        "000001",  # 上证指数
        "000300",  # 沪深300
        "000905",  # 中证500
        "000852",  # 中证1000
        "399006",  # 创业板指
        "399001",  # 深证成指
    ])
    
    # ETF代码
    CN_ETF_SYMBOLS: List[str] = field(default_factory=lambda: [
        "510050",  # 50ETF
        "510300",  # 300ETF
        "510500",  # 500ETF
        "588000",  # 科创50ETF
        "159915",  # 创业板ETF
        "512100",  # 中证1000ETF
        "159922",  # 500ETF
    ])
    
    # 期权标的 (underlying)
    CN_OPTION_UNDERLYINGS: List[str] = field(default_factory=lambda: [
        "510050",  # 50ETF期权
        "510300",  # 300ETF期权
        "159919",  # 300ETF期权(深)
    ])
    
    # ===== 美股标的配置 =====
    # 指数/大盘ETF
    US_INDEX_SYMBOLS: List[str] = field(default_factory=lambda: [
        "^GSPC",   # S&P 500
        "^DJI",    # Dow Jones
        "^IXIC",   # NASDAQ Composite
        "^VIX",    # VIX
    ])
    
    # ETF代码
    US_ETF_SYMBOLS: List[str] = field(default_factory=lambda: [
        "SPY",     # S&P 500 ETF
        "QQQ",     # NASDAQ 100 ETF
        "IWM",     # Russell 2000 ETF
        "DIA",     # Dow Jones ETF
        "VTI",     # Total Stock Market ETF
        "VOO",     # Vanguard S&P 500 ETF
        "ARKK",    # ARK Innovation ETF
        "XLF",     # Financial Select Sector
        "XLE",     # Energy Select Sector
        "GLD",     # Gold ETF
        "TLT",     # 20+ Year Treasury Bond ETF
    ])
    
    # 股票代码
    US_STOCK_SYMBOLS: List[str] = field(default_factory=lambda: [
        # 科技股
        "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA",
        # 金融股
        "JPM", "BAC", "GS", "MS", "WFC",
        # 其他热门
        "BRK-B", "JNJ", "V", "PG", "HD", "MA", "UNH", "XOM", "CVX",
    ])
    
    # 期权标的 (选择流动性高的)
    US_OPTION_SYMBOLS: List[str] = field(default_factory=lambda: [
        "SPY", "QQQ", "AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "META", "GOOGL",
    ])


# Global config instance
config = Config()
