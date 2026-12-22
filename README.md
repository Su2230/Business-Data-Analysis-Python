# E-Commerce Intelligence | 电商经营分析与客户价值洞察平台

个人数据分析项目，Python 为主、MySQL 为辅。基于公开模拟电商数据（Ecommerce Sales & Returns Dataset，2023–2025 年），涵盖六张业务数据表、100,000 笔订单及 472,035 条记录。

## 技术栈
Python、Pandas、NumPy、MySQL、Plotly、Streamlit。

## 项目流程
数据读取与质量检查 → 日期预处理与关联完整性验证 → 经营指标计算 → 月度趋势、品类利润、地区和渠道、退款支付分析 → RFM 规则分层 → SQL 辅助核验 → Streamlit 交互式 BI 系统。

## 核心结果（全量历史数据，USD）
| 指标 | 数值 |
|---|---:|
| 全部订单 | 100,000 |
| 非取消订单 | 97,024 |
| 退款前订单金额 | $63,458,562.67 |
| 退款前平均订单金额 | $654.05 |
| 取消率 | 2.98% |
| 退款订单占比（全部订单为分母） | 7.91% |
| 退款金额 | $3,387,902.65 |
| 退款后订单金额 | $60,070,660.02 |
| 退款金额占比 | 5.34% |

注：退款后订单金额不等于财务确认净收入；商品毛利润为已完成订单基于商品成本的估算。RFM 为规则分层，不是预测模型。

## 系统功能
经营总览、销售趋势、商品分析、客户分析、退款与支付、RFM 客户分层；支持订单日期和国家联合筛选、动态计算及 CSV 导出。Notebook 包含 16 张 Plotly 图表以及 11 张分析结果表。

## 运行方法
1. 准备原数据集的六个 CSV 至项目根目录；保留数据授权和数据字典。
2. 安装依赖：`python -m pip install -r requirements.txt`。
3. 在 Jupyter 中顺序运行 `notebooks/Ecommerce_Analysis.ipynb`，生成 `data/` 和 `results/`。已有清洗数据时可直接启动。
4. 保留原项目已验收的正式 `app.py`，在项目根目录运行 `python -m streamlit run app.py`。
5. MySQL 仅用于辅助验证：可在 notebook 中按需导入，执行 `sql/analysis.sql` 前确认数据库与表已存在。Streamlit 不需要连接 MySQL。

## 展示截图
将 `overview.png`、`sales.png`、`products.png`、`rfm.png` 放入 `screenshots/` 后，可在 README 中插入这些截图。


## 数据授权
数据来源：Analytics Engineering, Ecommerce Sales & Returns Dataset v1.0.0
https://www.analyticsengineering.com/datasets/ecommerce-sales

许可证：CC BY 4.0
https://creativecommons.org/licenses/by/4.0/

本项目对模拟数据进行了日期预处理和字段扩展。
