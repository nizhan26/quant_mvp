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

## 回测约定

- 收盘价产生信号，信号到下一根 K 线才生效，避免用当日收盘信号赚取同一日收益。
- 手续费按持仓变化收取；`--cost-bps 8` 表示每次换仓按名义金额收取 8 个基点。
- 默认只做多或空仓，不做杠杆、不做卖空。
- 示例数据是确定性的合成价格，仅用于检查程序流程，不代表真实市场表现。
- 这是教育项目，不是投资建议；回测收益不代表未来表现。

## 学习路径

1. 阅读 `quant_mvp/strategy.py`，理解均线交叉如何形成目标仓位。
2. 阅读 `quant_mvp/backtest.py`，跟踪信号延迟、交易成本和净值更新。
3. 尝试改变窗口和成本，观察策略表现如何变化。
4. 下一步可加入真实数据导入、基准比较、风险指标、可视化和纸面交易账户。

## 参考项目

- [QuantNova](https://github.com/yashvardhancse/QuantNova)：FastAPI + React 的入门回测 MVP，包含 OHLCV 校验和均线回测。
- [quant-backtest](https://github.com/pic-asso/quant-backtest)：更完整的 Python 学习框架，展示交易成本、避免前视偏差和 walk-forward 验证。

本项目从零实现一个更小的命令行版本，便于逐步阅读和扩展。
