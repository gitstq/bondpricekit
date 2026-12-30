# BondPriceKit

零依赖 Python 3 固定票息债券定价工具：债券价格、到期收益率（YTM）数值求解、麦考利久期与修正久期、凸性、DV01、应计利息、全价（dirty）/净价（clean）换算、现金流表生成，并提供命令行界面。

约定：利率均为年化小数（`0.05` = 5%），按每年 `frequency` 次复利；定价默认结算日在付息日，`years * frequency` 须为整数个付息期。

## 功能

- 现金流表：每期票息、本金与合计
- 债券价格：溢价/折价/平价自动判定
- YTM 求解：二分法求解，支持负收益率
- 久期、修正久期、凸性、DV01、当期收益率
- 应计利息（按期间比例或实际天数）、全价/净价换算
- 久期+凸性近似估算收益率变动后的价格

## 安装

无需安装，Python 3.8+ 即可。将 `bondpricekit.py` 放到项目目录直接导入，或克隆仓库后在目录内运行。

## 用法示例

```python
from bondpricekit import Bond, bond_price, yield_to_maturity, accrued_interest

bond = Bond(face=100, coupon_rate=0.045, years=7, frequency=2)
print(bond.price(0.04))          # 103.0266... 溢价
print(bond.ytm(103.0266))        # 约 0.04
print(bond.summary(0.04))        # 价格/久期/凸性/DV01 一览
print(bond.cashflows()[-1])      # 最后一期现金流（含本金）
print(accrued_interest(fraction=0.5))  # 半个付息期的应计利息
```

命令行：

```bash
python3 -m bondpricekit price --coupon 0.045 --yield 0.04 --years 7
python3 -m bondpricekit ytm --price 95 --coupon 0.05 --years 10
python3 -m bondpricekit cashflows --years 2
python3 -m bondpricekit accrued --fraction 0.5 --clean 98
```

## API

| 函数 | 说明 |
|---|---|
| `cashflows(face, coupon_rate, years, frequency)` | 现金流列表 |
| `bond_price(..., yield_rate)` | 付息日债券价格 |
| `yield_to_maturity(price, ...)` | 由价格反解 YTM |
| `macaulay_duration / modified_duration / convexity / dv01` | 风险指标 |
| `accrued_interest(fraction= 或 days_since_coupon/days_in_period)` | 应计利息 |
| `dirty_price(clean, accrued)` / `clean_price(dirty, accrued)` | 全价/净价换算 |
| `current_yield(face, coupon_rate, price)` | 当期收益率 |
| `price_change_approx(..., dy)` | 久期+凸性近似新价格 |
| `Bond` 类 | 上述功能的面向对象封装，含 `summary()` |

## 测试

```bash
python3 -m unittest -v
```

43 个 unittest 用例覆盖现金流、定价、YTM 往返、久期/凸性、应计利息与 CLI。

## 许可证

MIT，见 [LICENSE](LICENSE)。
