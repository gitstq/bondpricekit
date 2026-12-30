# BondPriceKit

零依賴 Python 3 固定票息債券定價工具：債券價格、到期收益率（YTM）數值求解、麥考利久期與修正久期、凸性、DV01、應計利息、全價（dirty）/淨價（clean）換算、現金流表產生，並提供命令列介面。

約定：利率均為年化小數（`0.05` = 5%），按每年 `frequency` 次複利；定價預設結算日在付息日，`years * frequency` 須為整數個付息期。

## 功能

- 現金流表：每期票息、本金與合計
- 債券價格：溢價/折價/平價自動判定
- YTM 求解：二分法求解，支援負收益率
- 久期、修正久期、凸性、DV01、當期收益率
- 應計利息（按期間比例或實際天數）、全價/淨價換算
- 久期+凸性近似估算收益率變動後的價格

## 安裝

無需安裝，Python 3.8+ 即可。將 `bondpricekit.py` 放到專案目錄直接匯入，或複製儲存庫後在目錄內執行。

## 用法範例

```python
from bondpricekit import Bond, accrued_interest

bond = Bond(face=100, coupon_rate=0.045, years=7, frequency=2)
print(bond.price(0.04))          # 103.0266... 溢價
print(bond.ytm(103.0266))        # 約 0.04
print(bond.summary(0.04))        # 價格/久期/凸性/DV01 一覽
print(bond.cashflows()[-1])      # 最後一期現金流（含本金）
print(accrued_interest(fraction=0.5))  # 半個付息期的應計利息
```

命令列：

```bash
python3 -m bondpricekit price --coupon 0.045 --yield 0.04 --years 7
python3 -m bondpricekit ytm --price 95 --coupon 0.05 --years 10
python3 -m bondpricekit cashflows --years 2
python3 -m bondpricekit accrued --fraction 0.5 --clean 98
```

## API

| 函數 | 說明 |
|---|---|
| `cashflows(face, coupon_rate, years, frequency)` | 現金流列表 |
| `bond_price(..., yield_rate)` | 付息日債券價格 |
| `yield_to_maturity(price, ...)` | 由價格反解 YTM |
| `macaulay_duration / modified_duration / convexity / dv01` | 風險指標 |
| `accrued_interest(fraction= 或 days_since_coupon/days_in_period)` | 應計利息 |
| `dirty_price(clean, accrued)` / `clean_price(dirty, accrued)` | 全價/淨價換算 |
| `current_yield(face, coupon_rate, price)` | 當期收益率 |
| `price_change_approx(..., dy)` | 久期+凸性近似新價格 |
| `Bond` 類別 | 上述功能的物件導向封裝，含 `summary()` |

## 測試

```bash
python3 -m unittest -v
```

43 個 unittest 案例涵蓋現金流、定價、YTM 往返、久期/凸性、應計利息與 CLI。

## 授權

MIT，見 [LICENSE](LICENSE)。
