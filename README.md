# Who Should Get the Retention Offer?
### Customer churn risk and budget targeting for an online retailer

> **Business question:** With a fixed retention budget, which customers should we send offers to, to protect the most revenue?

**🔗 Live app:** [cynthia-retention-targeting.streamlit.app](https://cynthia-retention-targeting.streamlit.app/)· **Tools:** SQL (DuckDB), Python (pandas, scikit-learn, XGBoost, SHAP), Streamlit

<!-- After deploying, add a screenshot: save it as docs/app_screenshot.png and remove the arrows around the line below -->
<!-- ![App screenshot](docs/app_screenshot.png) -->

---

## Key results

- **Targeting by churn risk × customer value reached about 2.1× more of the revenue lost to churn than RFM segmentation, with the same budget.** At about 20% of customers contacted, it reached roughly 54% of lost revenue, compared with about 25% for RFM segments.
- **Predicting churn is not the same as protecting revenue.** Targeting the customers *most likely* to churn reached **less revenue than random targeting**, because the likeliest churners were mostly low-value, one-time buyers.
- **The churn model beat RFM at finding churners.** With the same budget (680 customers, 21% of the base), logistic regression reached **about 26% more real churners** than RFM segments (precision 68% vs. 54%).
- **Buying habits drive retention.** Customers who bought in 7+ different months almost never churned, while one-month buyers churned about 62% of the time. Product variety and recency were the next strongest drivers.
- **Recommendation:** rank customers by risk × value and start with the top ~6–10%. Under cautious assumptions (£20 per offer, 10% save rate), the top 6% produces about **£7.3k in net value**, and the campaign stops paying off beyond about 33% of customers. Run an A/B test to measure the real save rate before scaling.

---

## Data

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii): ~1M transactions from a UK-based online gift wholesaler, Dec 2009 – Dec 2011 (CC BY 4.0).
Download the zip, unzip it, and place `online_retail_II.xlsx` in `data/raw/`. The raw data is not stored in this repo.

---

## Approach

### 1. Clean the data with SQL → [`01_load_and_clean`](notebooks/01_load_and_clean.ipynb)
Removed duplicates, rows without a customer ID, cancellations, zero or negative quantities and prices, and non-product codes such as postage, fees and manual adjustments. Returns were kept in a separate table and used as a feature. Every decision is recorded in the [data quality log](docs/data_quality_log.md).

### 2. Define churn and build features → [`02_churn_definition_and_features`](notebooks/02_churn_definition_and_features.ipynb)
- **Churned = no purchase in the 90 days after a cutoff date.** The 90-day window is backed by the data: **81% of repeat orders happen within 90 days** of the previous one.
- **Leakage-safe snapshots:** features use only the 270 days *before* the cutoff. Training uses a cutoff of **2010-09-09** and testing uses **2011-09-09**, exactly one year apart, so both cover the same holiday season. The churn rates are similar: 41.4% (train) and 42.6% (test).
- **15 customer features** built with SQL CTEs and window functions, including recency, frequency, spend, active months, product variety, spending trend and return rate.

### 3. RFM segmentation → [`03_rfm_segmentation`](notebooks/03_rfm_segmentation.ipynb)
Scored customers 1–5 on Recency, Frequency and Monetary value and grouped them into segments such as Champions, Loyal, At Risk and Lost.
- **Champions are 16% of customers but 59% of revenue**, and only 10% of them churned.
- Frequency mattered more than recency: *At Risk* customers (4 orders, quiet for 132 days) churned *less* (40%) than *New Customers* (1 order, 25 days ago, 55%).
- RFM serves as the **no-model baseline** the churn model has to beat.

### 4. Churn model and drivers → [`04_churn_model`](notebooks/04_churn_model.ipynb)
Trained on the 2010 snapshot and tested on 2011, a year the model never saw.

| Model | ROC-AUC | PR-AUC | Precision | Recall | F1 |
|---|---|---|---|---|---|
| **Logistic regression** | **0.749** | **0.644** | 0.632 | 0.639 | 0.635 |
| XGBoost | 0.743 | 0.627 | 0.627 | 0.623 | 0.625 |
| Random guessing | 0.500 | 0.426 | | | |

The two models performed about the same, so I chose **logistic regression** because it is simpler and easier to explain. Accuracy is not reported because it hides poor performance when classes are imbalanced. **SHAP** and the logistic regression weights agreed on the top drivers: **active months, product variety, recency and recent spend**. Some logistic regression weights had counterintuitive signs because several features are highly correlated (multicollinearity), so I interpreted the drivers together and checked them against SHAP.

### 5. Budget targeting → [`05_budget_targeting`](notebooks/05_budget_targeting.ipynb)
Ranked customers by **expected revenue at risk = churn probability × 90-day customer value** and compared four strategies at the same budget.

| Strategy (680 offers, £10 each, 25% save rate) | Net value |
|---|---|
| **Risk × value** | **£36,310** |
| Highest spenders | £27,548 |
| RFM segments | £13,336 |
| Highest churn risk | £8,085 |

A sensitivity check showed that **the best budget depends on the offer cost and save rate**. With £10 offers and a 25% save rate, almost every offer pays off. With £20 offers and a 10% save rate, the best budget is the top 6% of customers.

### 6. Streamlit app → [`app/app.py`](app/app.py)
An interactive tool for a marketing manager:
- adjust the budget, the cost per offer and the save rate;
- compare strategies and see the best budget size;
- download the ranked target list;
- explore the main churn drivers.

---

## Limitations and next steps
- **Customer value is approximated** as past 270-day spend ÷ 3. A customer lifetime value (CLV) model would estimate future spend more accurately.
- **Offer cost and save rate are assumptions.** A real campaign would measure them with an A/B test (treatment vs. holdout group).
- The model is tested on a single later year. Testing on more cutoff dates would show how stable it is over time.
- Possible additions: calibrated probabilities, a CLV model and monthly re-scoring.

---

## Project structure
```
data/raw/          raw Excel file (not committed)
data/processed/    cleaned parquet files (not committed)
notebooks/         analysis, in order (01 → 05)
sql/               SQL cleaning, feature and RFM queries
docs/              data quality log
app/               Streamlit app and the small data file it uses
```

## How to run
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
jupyter lab                     # run notebooks 01 → 05 in order
python app/export_data.py       # build the app's data file
streamlit run app/app.py        # open the app locally
```

## Progress
- [x] 01 Load and clean data
- [x] 02 Define churn and build features
- [x] 03 RFM segmentation
- [x] 04 Churn models and drivers
- [x] 05 Budget targeting simulation
- [x] 06 Streamlit app
- [x] Deploy app and add live link
- [ ] One-page memo

---
*Built by Cynthia Mabika · [GitHub](https://github.com/ruvacynthia) · [LinkedIn](https://www.linkedin.com/in/ruvarashe-cynthia-mabika/) · [Portfolio](https://ruvacynthia.github.io/Cynthia/)*
