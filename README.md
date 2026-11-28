# Quant MVP 学习项目

一个只用于学习的最小量化研究工作台：读取 OHLCV CSV、计算双均线信号、用下一根 K 线的收益模拟持仓，并计入换仓成本。项目不连接券商，也不进行实盘交易。

## 快速开始

需要 Python 3.9+，无需安装第三方依赖：

```bash
python3 -m quant_mvp --input data/sample_prices.csv --output output/backtest.csv
```

可调整均线窗口、手续费和初始资金：

```bash
python3 -m quant_mvp --input data/sample_prices.csv --short 5 --long 20 --cost-bps 8 --capital 100000
```

CSV 至少需要 `date,close` 两列；可以包含 `open,high,low,volume`。结果包含每日信号、实际持仓、策略收益、权益曲线和买入持有基准，完整序列写入 `output/backtest.csv`。

## 可选：安装 AKShare 获取行情

回测核心不依赖第三方库。需要获取行情时，可以在项目虚拟环境中单独安装 AKShare；官方当前要求 64 位 Python 3.11.5 或更高版本。这个项目的 `.venv` 已按 Python 3.11.5 建好，依赖不会装进系统 Python。

```bash
source .venv/bin/activate
python --version
python -m pip install -r requirements-data.lock
```

`requirements-data.txt` 记录 AKShare 这一直接依赖，`requirements-data.lock` 固定当前验证过的完整依赖版本。若要在另一台机器重建环境，先安装 Python 3.11.5+，再运行：

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-data.lock
```

虚拟环境目录不会提交到 Git；提交依赖清单即可复现安装。AKShare 暂时只用于行情获取，原有 CSV 回测流程仍可独立运行。

### 获取一只股票的日线并回测

下面以平安银行（`000001`）为例，获取最近约一年的前复权日线。先启用虚拟环境，再运行采集脚本：

```bash
source .venv/bin/activate
python scripts/fetch_akshare_history.py --symbol 000001 --start 20251124 --end 20261124
```

脚本会将 AKShare 返回的中文列名整理成 `date,open,high,low,close,volume`，保存到 `output/akshare_000001.csv`。随后用收盘价运行现有回测：

```bash
python -m quant_mvp --input output/akshare_000001.csv --output output/akshare_backtest.csv
```

### 这次请求在 AKShare 里怎么走

采集脚本调用 `ak.stock_zh_a_hist_em(...)`；[AKShare 历史行情接口文档](https://akshare.akfamily.xyz/data/stock/stock_quote.html)介绍了参数和返回字段。在 AKShare 源码中可以沿着这条路径读：

1. `akshare/__init__.py` 将公开函数导出为 `ak.stock_zh_a_hist_em`。
2. `akshare/stock/quote/stock_hist_em.py` 里的 `stock_zh_a_hist_em` 把股票代码、日期、日线周期和复权方式组成请求参数。
3. 该函数通过 `akshare/utils/http.py` 的 `http.get` 请求东方财富历史行情接口。
4. 它读取 JSON 响应，把每条 K 线拆成列，再转换日期和价格/成交量的数据类型，返回 pandas DataFrame。
5. 本项目脚本选出需要的字段、改成 CSV 列名，再交给原有 `load_bars` 和回测逻辑。

前复权会按公司分红、拆股等因素调整历史价格，适合观察连续价格走势；历史数值可能随后续公司行为而变化。原有收益率回测仍未模拟 A 股涨跌停、T+1、停牌和精确交易费用，结果只用于学习数据流程。

## A 股模拟账户（历史回放）

`quant_mvp.paper` 在每日 K 线上回放订单和账户变化，不连接券商。策略在第 `t` 天收盘后产生目标仓位，模拟订单最早在第 `t+1` 个交易日开盘成交，因此不会在同一天买入再卖出。首版按单只股票、现金账户、只做多/空仓来处理。

模拟成交应使用未复权的原始开盘价。重新取一份原始行情（不要覆盖前复权数据）：

```bash
source .venv/bin/activate
python scripts/fetch_akshare_history.py --symbol 000001 --start 20251124 --end 20261124 --adjust none --output output/akshare_000001_raw.csv
```

然后运行模拟账户：

```bash
python -m quant_mvp.paper_cli --input output/akshare_000001_raw.csv --symbol 000001
```

默认虚拟资金为 100,000 元；买入最多使用现金的 95%，买入数量按 100 股一手取整，单边手续费和滑点各按 5 个基点估算。可以用 `--cash`、`--allocation`、`--lot-size`、`--commission-bps` 和 `--slippage-bps` 调整。输出有三份：`output/paper_account.csv`（每日现金、持仓和净值）、`output/paper_orders.csv`（订单状态）和 `output/paper_fills.csv`（模拟成交）。最后一天收盘才产生的订单会保留为 `PENDING`，因为数据里没有下一天开盘价可供撮合。

这是学习用撮合模型：假设订单在下一交易日开盘一次性全部成交，并按分位价格加滑点；暂不模拟停牌、涨跌停封单、部分成交、分红送转和券商真实费用。因此原始价格的账户净值没有计入现金分红，不能视为完整的历史收益回测。`lot-size` 默认值 100 仅作为当前示例标的的假设；其他板块或证券应按适用规则调整。

## 回测约定

- 收盘价产生信号，信号到下一根 K 线才生效，避免用当日收盘信号赚取同一日收益。
- 手续费按持仓变化收取；`--cost-bps 8` 表示每次换仓按名义金额收取 8 个基点。
- 默认只做多或空仓，不做杠杆、不做卖空。
- 示例数据是确定性的合成价格，仅用于检查程序流程，不代表真实市场表现。
- 这是教育项目，不是投资建议；回测收益不代表未来表现。

## 学习路径

1. 阅读 `quant_mvp/strategy.py`，理解均线交叉如何形成目标仓位。
2. 阅读 `quant_mvp/backtest.py`，跟踪回测中的信号延迟、交易成本和净值更新。
3. 尝试改变窗口和成本，观察策略表现如何变化。
4. 阅读 `quant_mvp/paper.py`，对比逐笔模拟订单、成交记录和账户净值与回测收益曲线的区别。

## 参考项目

- [QuantNova](https://github.com/yashvardhancse/QuantNova)：FastAPI + React 的入门回测 MVP，包含 OHLCV 校验和均线回测。
- [quant-backtest](https://github.com/pic-asso/quant-backtest)：更完整的 Python 学习框架，展示交易成本、避免前视偏差和 walk-forward 验证。

本项目从零实现一个更小的命令行版本，便于逐步阅读和扩展。
