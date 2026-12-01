# Memo: Who Should Get the Retention Offer?

**To:** Head of Marketing / CRM &nbsp;·&nbsp; **From:** Cynthia Mabika &nbsp;·&nbsp; **Date:** December 2026\
**Project:** [Live app](https://cynthia-retention-targeting.streamlit.app/) · [Code and analysis](https://github.com/ruvacynthia/Retail-Retention)

---

### Bottom line
Rank customers by **churn risk × customer value**, not by churn risk alone, and start by contacting only the **top 6–10%**. With the same budget, this reaches about **2.1× more of the revenue at risk** than targeting by RFM segments. Before scaling up, run a small A/B test to measure how many customers an offer actually keeps.

### The situation
- About **41–43% of active customers stop buying within 90 days**, consistently across both years analyzed.
- Revenue is concentrated: **Champions are 16% of customers but 59% of revenue**, and only 10% of them churn.
- The retention budget is limited, so the question is not just *who will leave*, but *who is worth saving*.

### What I found
1. **Predicting churn is not the same as protecting revenue.** The customers most likely to leave are mostly one-time, low-spending buyers. Targeting them alone reached *less* revenue than picking customers at random.
2. **Combining risk with value works best.** At a budget of about 20% of customers, risk × value targeting reached roughly **54% of the revenue lost to churn**, compared with about **25% for RFM segments**.
3. **The model finds more real churners than RFM.** With the same 680 offers, it reached about **26% more customers who actually left** (68% vs. 54% precision).
4. **Buying habits are the strongest sign of loyalty.** Customers who bought in 7+ different months almost never churned; one-month buyers churned about 62% of the time. Buying a wider range of products and buying recently also lower the risk.

### Recommendations
1. **Target by risk × value, starting small.** Use the ranked list in the app. Under cautious assumptions (£20 per offer, 10% save rate), contacting the **top 6%** brings in about **£7.3k net value**, and the campaign stops paying off beyond about **33%** of customers.
2. **Test before scaling.** Send offers to half of the top-ranked customers and hold back the other half. The difference in churn tells us the real save rate, which decides how far down the list it pays to go.
3. **Build habits early, not just win-backs.** Encourage a second and third purchase in a *different month* and cross-sell new product types. By the time a customer has been quiet for 6 months, about 70% are already gone.

### What to keep in mind
- **Customer value is estimated** from past spend (last 270 days ÷ 3). A customer lifetime value model would improve it.
- **Offer cost and save rate are assumptions** until the A/B test measures them. The app lets us change both and see the effect immediately.
- The model was trained on 2010 data and tested on 2011 data it had never seen. ROC-AUC was 0.75 vs. 0.50 for random guessing. It should be re-scored regularly as customer behavior changes.

*Data: UCI Online Retail II, about 1M transactions from a UK online gift wholesaler, 2009–2011.*
