"""
Stock & Option Data Management System - CLI Entry Point

Usage:
    python main.py fetch --market cn --type stock    # Fetch CN stocks
    python main.py fetch --market cn --type valuation  # Fetch CN valuation
    python main.py fetch --all                       # Fetch all data
    python main.py get --market cn --type stock --symbol 000001  # Get data
    python main.py validate --all                    # Validate all data
    python main.py info                              # Show data statistics
"""
import argparse
import sys
from pathlib import Path
from typing import List, Optional, Callable, Tuple
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import os

import pandas as pd
from loguru import logger

from config import config
from src.fetchers import CNFetcher, USFetcher, CNFundamentalFetcher, USFundamentalFetcher
from src.storage import ParquetStore
from src.validators import CompletenessValidator, ConsistencyValidator, AnomalyDetector


# Configure logging
logger.remove()
logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>")


class DataManager:
    """Main data management class."""
    
    # Default number of workers for parallel fetching
    DEFAULT_WORKERS = min(8, os.cpu_count() or 4)
    
    def __init__(self, workers: int = None):
        self.store = ParquetStore(config.DATA_DIR)
        self.cn_fetcher = CNFetcher(config.START_DATE, config.END_DATE)
        self.us_fetcher = USFetcher(config.START_DATE, config.END_DATE)
        self.cn_fundamental = CNFundamentalFetcher()
        self.us_fundamental = USFundamentalFetcher()
        self.workers = workers or self.DEFAULT_WORKERS
        logger.info(f"Using {self.workers} workers for parallel fetching")
    
    def _parallel_fetch(
        self, 
        symbols: List[str], 
        fetch_func: Callable[[str], Optional[pd.DataFrame]], 
        market: str, 
        asset_type: str,
        desc: str = "items"
    ) -> int:
        """
        Parallel fetch helper using ThreadPoolExecutor.
        
        Args:
            symbols: List of symbols to fetch
            fetch_func: Function to fetch data for a single symbol
            market: Market (cn/us)
            asset_type: Asset type for storage
            desc: Description for logging
            
        Returns:
            Number of successfully fetched items
        """
        if not symbols:
            return 0
        
        success_count = 0
        total = len(symbols)
        
        def fetch_and_save(symbol: str) -> Tuple[str, bool]:
            """Fetch and save a single symbol."""
            try:
                df = fetch_func(symbol)
                if df is not None and self.store.save(df, market, asset_type, symbol):
                    return (symbol, True)
                return (symbol, False)
            except Exception as e:
                logger.debug(f"Error fetching {symbol}: {e}")
                return (symbol, False)
        
        with ThreadPoolExecutor(max_workers=self.workers) as executor:
            futures = {executor.submit(fetch_and_save, s): s for s in symbols}
            
            for i, future in enumerate(as_completed(futures), 1):
                symbol, success = future.result()
                if success:
                    success_count += 1
                
                # Progress logging every 50 items
                if i % 50 == 0 or i == total:
                    logger.info(f"Progress: {i}/{total} ({success_count} successful)")
        
        return success_count
    
    def fetch_cn_stocks(self, symbols: Optional[List[str]] = None) -> int:
        """Fetch and save CN stocks (parallel)."""
        if symbols is None:
            # Use HS300 + ZZ500 constituents
            symbols = self.cn_fetcher.get_hs300_constituents() or []
            zz500 = self.cn_fetcher.get_zz500_constituents() or []
            symbols = list(set(symbols + zz500))
        
        logger.info(f"Fetching {len(symbols)} CN stocks with {self.workers} workers...")
        success_count = self._parallel_fetch(
            symbols, 
            self.cn_fetcher.fetch_stock_daily,
            "cn", "stock", "CN stocks"
        )
        logger.info(f"Successfully fetched {success_count}/{len(symbols)} CN stocks")
        return success_count
    
    def fetch_cn_indices(self) -> int:
        """Fetch and save CN indices."""
        symbols = config.CN_INDEX_SYMBOLS
        logger.info(f"Fetching {len(symbols)} CN indices...")
        success_count = 0
        
        for symbol in symbols:
            df = self.cn_fetcher.fetch_index_daily(symbol)
            if df is not None and self.store.save(df, "cn", "index", symbol):
                success_count += 1
        
        logger.info(f"Successfully fetched {success_count}/{len(symbols)} CN indices")
        return success_count
    
    def fetch_cn_etfs(self) -> int:
        """Fetch and save CN ETFs."""
        symbols = config.CN_ETF_SYMBOLS
        logger.info(f"Fetching {len(symbols)} CN ETFs...")
        success_count = 0
        
        for symbol in symbols:
            df = self.cn_fetcher.fetch_etf_daily(symbol)
            if df is not None and self.store.save(df, "cn", "etf", symbol):
                success_count += 1
        
        logger.info(f"Successfully fetched {success_count}/{len(symbols)} CN ETFs")
        return success_count
    
    def fetch_cn_options(self) -> int:
        """Fetch and save CN options."""
        underlyings = config.CN_OPTION_UNDERLYINGS
        logger.info(f"Fetching options for {len(underlyings)} CN underlyings...")
        success_count = 0
        
        for underlying in underlyings:
            result = self.cn_fetcher.fetch_option_chain(underlying)
            if result and "all" in result:
                if self.store.save(result["all"], "cn", "option", underlying):
                    success_count += 1
        
        logger.info(f"Successfully fetched options for {success_count}/{len(underlyings)} underlyings")
        return success_count
    
    def fetch_us_stocks(self) -> int:
        """Fetch and save US stocks (parallel)."""
        symbols = config.US_STOCK_SYMBOLS
        logger.info(f"Fetching {len(symbols)} US stocks with {self.workers} workers...")
        success_count = self._parallel_fetch(
            symbols,
            self.us_fetcher.fetch_stock_daily,
            "us", "stock", "US stocks"
        )
        logger.info(f"Successfully fetched {success_count}/{len(symbols)} US stocks")
        return success_count
    
    def fetch_us_indices(self) -> int:
        """Fetch and save US indices (parallel)."""
        symbols = config.US_INDEX_SYMBOLS
        logger.info(f"Fetching {len(symbols)} US indices...")
        success_count = self._parallel_fetch(
            symbols,
            self.us_fetcher.fetch_index_daily,
            "us", "index", "US indices"
        )
        logger.info(f"Successfully fetched {success_count}/{len(symbols)} US indices")
        return success_count
    
    def fetch_us_etfs(self) -> int:
        """Fetch and save US ETFs (parallel)."""
        symbols = config.US_ETF_SYMBOLS
        logger.info(f"Fetching {len(symbols)} US ETFs...")
        success_count = self._parallel_fetch(
            symbols,
            self.us_fetcher.fetch_etf_daily,
            "us", "etf", "US ETFs"
        )
        logger.info(f"Successfully fetched {success_count}/{len(symbols)} US ETFs")
        return success_count
    
    def fetch_us_options(self) -> int:
        """Fetch and save US options."""
        symbols = config.US_OPTION_SYMBOLS
        logger.info(f"Fetching options for {len(symbols)} US underlyings...")
        success_count = 0
        
        for symbol in symbols:
            result = self.us_fetcher.fetch_option_chain(symbol)
            if result:
                # Combine calls and puts
                all_options = pd.concat([
                    result.get("calls", pd.DataFrame()),
                    result.get("puts", pd.DataFrame())
                ], ignore_index=True)
                
                if not all_options.empty and self.store.save(all_options, "us", "option", symbol):
                    success_count += 1
        
        logger.info(f"Successfully fetched options for {success_count}/{len(symbols)} underlyings")
        return success_count
    
    def fetch_all(self) -> dict:
        """Fetch all data."""
        results = {}
        
        logger.info("=== Fetching CN Market Data ===")
        results["cn_index"] = self.fetch_cn_indices()
        results["cn_etf"] = self.fetch_cn_etfs()
        results["cn_option"] = self.fetch_cn_options()
        results["cn_stock"] = self.fetch_cn_stocks()
        
        logger.info("=== Fetching US Market Data ===")
        results["us_index"] = self.fetch_us_indices()
        results["us_etf"] = self.fetch_us_etfs()
        results["us_stock"] = self.fetch_us_stocks()
        results["us_option"] = self.fetch_us_options()
        
        return results
    
    # ==================== 基本面数据采集 ====================
    
    def fetch_cn_constituents(self) -> int:
        """Fetch and save CN index constituents."""
        indices = ["000300", "000905", "000852"]  # HS300, ZZ500, ZZ1000
        logger.info(f"Fetching constituents for {len(indices)} indices...")
        success_count = 0
        
        for index_code in indices:
            df = self.cn_fundamental.fetch_index_constituents(index_code)
            if df is not None and self.store.save(df, "cn", "constituents", index_code):
                success_count += 1
        
        logger.info(f"Successfully fetched constituents for {success_count}/{len(indices)} indices")
        return success_count
    
    def fetch_cn_valuation(self, symbols: Optional[List[str]] = None) -> int:
        """Fetch and save CN valuation data."""
        if symbols is None:
            symbols = self.store.list_symbols("cn", "stock")[:100]  # Limit for now
        
        logger.info(f"Fetching valuation for {len(symbols)} CN stocks...")
        success_count = 0
        
        for symbol in symbols:
            df = self.cn_fundamental.fetch_valuation(symbol)
            if df is not None and self.store.save(df, "cn", "valuation", symbol):
                success_count += 1
        
        logger.info(f"Successfully fetched valuation for {success_count}/{len(symbols)} stocks")
        return success_count
    
    def fetch_cn_financial(self, symbols: Optional[List[str]] = None) -> int:
        """Fetch and save CN financial reports."""
        if symbols is None:
            symbols = self.store.list_symbols("cn", "stock")[:50]  # Limit for now
        
        logger.info(f"Fetching financial data for {len(symbols)} CN stocks...")
        success_count = 0
        
        for symbol in symbols:
            for report_type in ["income", "balance", "cashflow"]:
                df = self.cn_fundamental.fetch_financial_report(symbol, report_type)
                if df is not None:
                    self.store.save(df, "cn", "financial", f"{symbol}_{report_type}")
            success_count += 1
        
        logger.info(f"Successfully fetched financial data for {success_count}/{len(symbols)} stocks")
        return success_count
    
    def fetch_cn_shareholder(self, symbols: Optional[List[str]] = None) -> int:
        """Fetch and save CN shareholder data."""
        if symbols is None:
            symbols = self.store.list_symbols("cn", "stock")[:50]
        
        logger.info(f"Fetching shareholder data for {len(symbols)} CN stocks...")
        success_count = 0
        
        for symbol in symbols:
            df = self.cn_fundamental.fetch_top_shareholders(symbol)
            if df is not None and self.store.save(df, "cn", "shareholder", symbol):
                success_count += 1
        
        logger.info(f"Successfully fetched shareholder data for {success_count}/{len(symbols)} stocks")
        return success_count
    
    def fetch_cn_dividend(self, symbols: Optional[List[str]] = None) -> int:
        """Fetch and save CN dividend data."""
        if symbols is None:
            symbols = self.store.list_symbols("cn", "stock")[:100]
        
        logger.info(f"Fetching dividend data for {len(symbols)} CN stocks...")
        success_count = 0
        
        for symbol in symbols:
            df = self.cn_fundamental.fetch_dividend_history(symbol)
            if df is not None and self.store.save(df, "cn", "dividend", symbol):
                success_count += 1
        
        logger.info(f"Successfully fetched dividend data for {success_count}/{len(symbols)} stocks")
        return success_count
    
    def fetch_cn_industry(self) -> int:
        """Fetch and save CN industry classification."""
        logger.info("Fetching industry classification...")
        
        df = self.cn_fundamental.fetch_sw_industry()
        if df is not None and self.store.save(df, "cn", "industry", "sw_industry"):
            logger.info("Successfully fetched industry classification")
            return 1
        return 0
    
    def fetch_us_fundamentals(self, symbols: Optional[List[str]] = None) -> int:
        """Fetch and save US fundamental data."""
        if symbols is None:
            symbols = config.US_STOCK_SYMBOLS + config.US_ETF_SYMBOLS[:5]
        
        logger.info(f"Fetching fundamentals for {len(symbols)} US stocks...")
        success_count = 0
        
        for symbol in symbols:
            result = self.us_fundamental.fetch_all_fundamentals(symbol)
            if result:
                for data_type, df in result.items():
                    self.store.save(df, "us", "fundamentals", f"{symbol}_{data_type}")
                success_count += 1
        
        logger.info(f"Successfully fetched fundamentals for {success_count}/{len(symbols)} stocks")
        return success_count
    
    # ==================== 数据查询 ====================
    
    def get_data(self, market: str, asset_type: str, symbol: str, 
                 start_date: Optional[str] = None, end_date: Optional[str] = None,
                 last_n: Optional[int] = None) -> Optional[pd.DataFrame]:
        """Get stored data for a symbol."""
        df = self.store.load(market, asset_type, symbol)
        
        if df is None:
            logger.warning(f"No data found for {market}/{asset_type}/{symbol}")
            return None
        
        # Filter by date if applicable
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
            if start_date:
                df = df[df["date"] >= start_date]
            if end_date:
                df = df[df["date"] <= end_date]
            if last_n:
                df = df.tail(last_n)
        
        return df
    
    def validate_data(self, market: str = None) -> dict:
        """Validate data quality."""
        results = {"summary": {}, "details": []}
        
        markets = [market] if market else ["cn", "us"]
        
        for mkt in markets:
            mkt_validator = CompletenessValidator(mkt)
            consistency_val = ConsistencyValidator(mkt)
            anomaly_det = AnomalyDetector()
            
            for asset_type in ["stock", "index", "etf"]:
                symbols = self.store.list_symbols(mkt, asset_type)
                
                for symbol in symbols:
                    df = self.store.load(mkt, asset_type, symbol)
                    if df is None:
                        continue
                    
                    # Run validations
                    completeness = mkt_validator.validate(df, config.START_DATE, config.END_DATE)
                    consistency = consistency_val.validate(df)
                    anomalies = anomaly_det.detect_all(df)
                    
                    # Only completeness and consistency affect validity
                    # Anomaly detection is informational only
                    is_valid = (completeness["overall_valid"] and 
                               consistency["overall_valid"])
                    
                    results["details"].append({
                        "market": mkt,
                        "type": asset_type,
                        "symbol": symbol,
                        "valid": is_valid,
                        "completeness_valid": completeness["overall_valid"],
                        "consistency_valid": consistency["overall_valid"],
                        "anomaly_clean": anomalies["overall_clean"],
                    })
        
        # Summary
        df_results = pd.DataFrame(results["details"])
        if not df_results.empty:
            results["summary"] = {
                "total": len(df_results),
                "valid": int(df_results["valid"].sum()),
                "invalid": int((~df_results["valid"]).sum()),
                "valid_rate": float(df_results["valid"].mean())
            }
        
        return results
    
    def show_info(self):
        """Show data statistics."""
        stats = self.store.get_stats()
        
        if stats.empty:
            logger.info("No data stored yet.")
            return
        
        print("\n" + "="*60)
        print("DATA STORAGE STATISTICS")
        print("="*60)
        
        # Summary by market and type
        summary = stats.groupby(["market", "asset_type"]).agg({
            "symbol": "count",
            "rows": "sum",
            "file_size_kb": "sum"
        }).reset_index()
        summary.columns = ["Market", "Type", "Symbols", "Total Rows", "Size (KB)"]
        
        print("\nSummary:")
        print(summary.to_string(index=False))
        
        # Date ranges
        print("\nDate Coverage:")
        for market in ["cn", "us"]:
            for asset_type in ["stock", "index", "etf", "option"]:
                subset = stats[(stats["market"] == market) & (stats["asset_type"] == asset_type)]
                if not subset.empty:
                    min_date = subset["start_date"].min()
                    max_date = subset["end_date"].max()
                    print(f"  {market.upper()}/{asset_type}: {min_date} to {max_date}")
        
        print("\n" + "="*60)


def main():
    parser = argparse.ArgumentParser(description="Stock & Option Data Management System")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Fetch command
    fetch_parser = subparsers.add_parser("fetch", help="Fetch market data")
    fetch_parser.add_argument("--market", choices=["cn", "us"], help="Market to fetch")
    fetch_parser.add_argument("--type", dest="asset_type", 
                             choices=["stock", "index", "etf", "option",
                                      "valuation", "financial", "shareholder", 
                                      "dividend", "industry", "constituents",
                                      "fundamentals"],
                             help="Asset/data type to fetch")
    fetch_parser.add_argument("--all", action="store_true", help="Fetch all data")
    
    # Validate command
    validate_parser = subparsers.add_parser("validate", help="Validate stored data")
    validate_parser.add_argument("--market", choices=["cn", "us"], help="Market to validate")
    validate_parser.add_argument("--all", action="store_true", help="Validate all data")
    
    # Info command
    subparsers.add_parser("info", help="Show data statistics")
    
    # List command
    list_parser = subparsers.add_parser("list", help="List stored symbols")
    list_parser.add_argument("--market", choices=["cn", "us"], required=True)
    list_parser.add_argument("--type", dest="asset_type", required=True,
                            help="Asset type (stock, index, etf, valuation, etc.)")
    
    # Get command - NEW
    get_parser = subparsers.add_parser("get", help="Get and display stored data")
    get_parser.add_argument("--market", choices=["cn", "us"], required=True)
    get_parser.add_argument("--type", dest="asset_type", required=True,
                           help="Asset type (stock, index, valuation, etc.)")
    get_parser.add_argument("--symbol", required=True, help="Symbol to query")
    get_parser.add_argument("--start", help="Start date (YYYY-MM-DD)")
    get_parser.add_argument("--end", help="End date (YYYY-MM-DD)")
    get_parser.add_argument("--last", type=int, help="Last N records")
    get_parser.add_argument("--format", choices=["table", "csv", "json"], 
                           default="table", help="Output format")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    manager = DataManager()
    
    if args.command == "fetch":
        if args.all:
            results = manager.fetch_all()
            print("\nFetch Results:")
            for key, count in results.items():
                print(f"  {key}: {count}")
        elif args.market and args.asset_type:
            fetch_map = {
                # Market data
                ("cn", "stock"): manager.fetch_cn_stocks,
                ("cn", "index"): manager.fetch_cn_indices,
                ("cn", "etf"): manager.fetch_cn_etfs,
                ("cn", "option"): manager.fetch_cn_options,
                ("us", "stock"): manager.fetch_us_stocks,
                ("us", "index"): manager.fetch_us_indices,
                ("us", "etf"): manager.fetch_us_etfs,
                ("us", "option"): manager.fetch_us_options,
                # Fundamental data
                ("cn", "valuation"): manager.fetch_cn_valuation,
                ("cn", "financial"): manager.fetch_cn_financial,
                ("cn", "shareholder"): manager.fetch_cn_shareholder,
                ("cn", "dividend"): manager.fetch_cn_dividend,
                ("cn", "industry"): manager.fetch_cn_industry,
                ("cn", "constituents"): manager.fetch_cn_constituents,
                ("us", "fundamentals"): manager.fetch_us_fundamentals,
            }
            key = (args.market, args.asset_type)
            if key in fetch_map:
                fetch_map[key]()
            else:
                print(f"Unsupported combination: {args.market}/{args.asset_type}")
        else:
            print("Please specify --market and --type, or use --all")
    
    elif args.command == "validate":
        market = None if args.all else args.market
        if not market and not args.all:
            print("Please specify --market or --all")
            return
        
        results = manager.validate_data(market)
        
        print("\nValidation Results:")
        print(f"  Total symbols: {results['summary'].get('total', 0)}")
        print(f"  Valid: {results['summary'].get('valid', 0)}")
        print(f"  Invalid: {results['summary'].get('invalid', 0)}")
        print(f"  Valid rate: {results['summary'].get('valid_rate', 0):.1%}")
        
        # Show invalid items
        invalid = [r for r in results["details"] if not r["valid"]]
        if invalid:
            print("\nInvalid items:")
            for item in invalid[:10]:
                print(f"  {item['market']}/{item['type']}/{item['symbol']}")
    
    elif args.command == "info":
        manager.show_info()
    
    elif args.command == "list":
        symbols = manager.store.list_symbols(args.market, args.asset_type)
        print(f"\n{args.market.upper()} {args.asset_type} ({len(symbols)} symbols):")
        for s in symbols:
            print(f"  {s}")
    
    elif args.command == "get":
        df = manager.get_data(
            args.market, 
            args.asset_type, 
            args.symbol,
            start_date=args.start,
            end_date=args.end,
            last_n=args.last
        )
        
        if df is None:
            print(f"No data found for {args.market}/{args.asset_type}/{args.symbol}")
            return
        
        print(f"\n{args.market.upper()}/{args.asset_type}/{args.symbol} ({len(df)} records):")
        
        if args.format == "table":
            pd.set_option('display.max_columns', None)
            pd.set_option('display.width', None)
            print(df.to_string(index=False))
        elif args.format == "csv":
            print(df.to_csv(index=False))
        elif args.format == "json":
            print(df.to_json(orient="records", indent=2))


if __name__ == "__main__":
    main()
