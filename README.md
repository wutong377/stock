# 📊 股票和期权数据管理系统

为多因子模型构建的数据基础设施，支持 A 股和美股市场的股票、指数、ETF、期权和基本面数据。

## ✨ 功能特性

- **多市场支持**：A 股（AKShare）+ 美股（yfinance）
- **多资产类型**：股票、指数、ETF、期权
- **基本面数据**：估值指标、财务报表、股东信息、分红、行业分类、指数成分股
- **高效存储**：Parquet 格式，压缩存储，快速读取
- **数据验证**：完整性检查、一致性校验、异常检测

## 🚀 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 采集数据

```bash
# 采集全部数据（约需几分钟）
python main.py fetch --all

# 或按市场/类型分别采集
python main.py fetch --market cn --type index   # A股指数
python main.py fetch --market cn --type stock   # A股股票（沪深300+中证500成分股）
python main.py fetch --market us --type etf     # 美股ETF
python main.py fetch --market us --type option  # 美股期权
```

### 验证数据

```bash
python main.py validate --all
```

### 查看统计

```bash
python main.py info
```

## 📁 项目结构

```
stock/
├── main.py              # CLI入口
├── config.py            # 配置（标的列表、日期范围）
├── requirements.txt     # 依赖
├── data/                # 数据存储
│   ├── cn/              # A股数据
│   │   ├── stock/       # 股票（沪深300 + 中证500成分股）
│   │   ├── index/       # 指数（上证、沪深300、中证500等）
│   │   ├── etf/         # ETF（50ETF、300ETF等）
│   │   └── option/      # 期权（50ETF、300ETF期权）
│   └── us/              # 美股数据
│       ├── stock/       # 股票（科技股、金融股）
│       ├── index/       # 指数（S&P500、NASDAQ等）
│       ├── etf/         # ETF（SPY、QQQ等）
│       └── option/      # 期权链
└── src/
    ├── fetchers/        # 数据采集模块
    │   ├── base.py      # 抽象基类
    │   ├── cn_fetcher.py   # A股采集 (AKShare)
    │   └── us_fetcher.py   # 美股采集 (yfinance)
    ├── storage/         # 存储模块
    │   └── parquet_store.py  # Parquet读写
    ├── validators/      # 验证模块
    │   ├── completeness.py   # 完整性检查
    │   ├── consistency.py    # 一致性校验
    │   └── anomaly.py        # 异常检测
    └── utils/
        └── date_utils.py     # 日期工具
```

## 📈 支持的标的

### A股

| 类型 | 标的 |
|------|------|
| **指数** | 上证指数、沪深300、中证500、中证1000、创业板指、深证成指 |
| **ETF** | 50ETF、300ETF、500ETF、科创50ETF、创业板ETF 等 |
| **股票** | 沪深300 + 中证500 成分股（约800只） |
| **期权** | 50ETF期权、300ETF期权 |

### 美股

| 类型 | 标的 |
|------|------|
| **指数** | S&P 500、Dow Jones、NASDAQ、VIX |
| **ETF** | SPY、QQQ、IWM、VTI、VOO、ARKK、XLF、GLD、TLT 等 |
| **股票** | AAPL、MSFT、GOOGL、AMZN、NVDA、META、TSLA、JPM 等 |
| **期权** | SPY、QQQ、主要科技股期权链 |

## 🔧 配置

编辑 `config.py` 可自定义：

```python
# 日期范围（默认1年）
START_DATE = "2025-01-18"
END_DATE = "2026-01-18"

# 自定义标的列表
CN_INDEX_SYMBOLS = ["000001", "000300", ...]
US_STOCK_SYMBOLS = ["AAPL", "MSFT", ...]
```

## 📊 数据格式

所有数据以 Parquet 格式存储，标准化列名：

| 列名 | 说明 |
|------|------|
| `date` | 交易日期 |
| `symbol` | 代码 |
| `open` | 开盘价 |
| `high` | 最高价 |
| `low` | 最低价 |
| `close` | 收盘价 |
| `volume` | 成交量 |
| `amount` | 成交额（股票/ETF） |

### Python 读取示例

```python
import pandas as pd

# 读取沪深300指数
df = pd.read_parquet("data/cn/index/000300.parquet")
print(df.head())

# 读取苹果股票
df = pd.read_parquet("data/us/stock/AAPL.parquet")
print(df.tail())
```

## ✅ 数据验证

系统提供三层数据验证：

1. **完整性检查**
   - 交易日覆盖率
   - 必须字段存在
   - 空值检测

2. **一致性校验**
   - OHLC 逻辑（High ≥ Low, High ≥ Open/Close）
   - 价格涨跌幅
   - 成交量非负
   - 日期无重复、连续

3. **异常检测**
   - Z-score 价格异常
   - IQR 成交量异常
   - 数据冻结检测

## 📝 CLI 命令参考

```bash
# 行情数据采集
python main.py fetch --all                       # 采集全部
python main.py fetch --market cn --type stock    # A股股票
python main.py fetch --market us --type option   # 美股期权

# 基本面数据采集
python main.py fetch --market cn --type valuation     # A股估值
python main.py fetch --market cn --type financial     # A股财报
python main.py fetch --market cn --type shareholder   # A股股东
python main.py fetch --market cn --type dividend      # A股分红
python main.py fetch --market cn --type industry      # 行业分类
python main.py fetch --market cn --type constituents  # 指数成分股
python main.py fetch --market us --type fundamentals  # 美股基本面

# 查看数据
python main.py get --market cn --type stock --symbol 000001          # 查看股票
python main.py get --market cn --type constituents --symbol 000300   # 查看成分股
python main.py get --market cn --type stock --symbol 000001 --last 5 # 最后5条
python main.py get --format json ...                                  # JSON格式

# 验证命令
python main.py validate --all                    # 验证全部
python main.py validate --market cn              # 验证A股

# 信息命令
python main.py info                              # 数据统计
python main.py list --market cn --type stock     # 列出已有股票
```

## 🔗 数据源

- **A股**: [AKShare](https://github.com/akfamily/akshare) - 免费开源金融数据接口
- **美股**: [yfinance](https://github.com/ranaroussi/yfinance) - Yahoo Finance 数据接口

## 📄 License

MIT
