# Data Quality Log

Source: UCI Online Retail II (Dec 2009 – Dec 2011), 1,067,371 raw rows, 5,942 customers.
Row counts below are measured on the raw data before cleaning; some rows have more than one issue.

| # | Issue found | Rows affected | Action taken | Why |
|---|---|---|---|---|
| 1 | Exact duplicate rows | 34,335 (3.2%) | Removed | Would double-count revenue |
| 2 | Missing Customer ID | 243,007 (22.8%) | Removed from customer analysis | Churn can't be tracked without an ID |
| 3 | Cancelled invoices (start with "C") | 19,494 (1.8%) | Moved to `returns` table | Used later for return-rate features |
| 4 | Zero/negative quantity | 22,950 (2.2%) | Removed | Not real purchases |
| 5 | Zero/negative price | 6,207 (0.6%) | Removed | Free items/adjustments distort revenue |
| 6 | Non-product codes (postage, fees, adjustments, test items) | ~5,820 | Removed | Not customer purchasing behavior |
| 7 | Some `Description` values stored as numbers, not text | Small number of rows | Converted column to text | Mixed types prevented saving to parquet |
| 8 | Lowercase `m` ("Manual") not caught by the uppercase `M` rule | 5 | Added `'m'` to the exclusion list | Same manual adjustment, different capitalization |
| 9 | Gift voucher purchases (`gift_0001_*`) | ~100 | Kept | Buying a voucher is a real purchase and shows the customer is still engaged with the store |

## Result after cleaning
- **776,579 rows kept (72.8%)** and **5,852 customers kept (98.5%)**
- **£17.1M** in clean revenue; **£1.08M** in returns (about 6.4% of revenue) from 2,572 customers

## What I noticed
- Missing customer IDs were by far the biggest issue (22.8% of rows). Removing them cut the data to 72.8% of rows but kept 98.5% of customers, because most of those rows were anonymous orders that couldn't be linked to anyone.
- Returns are common: 44% of customers returned at least one item, so return rate could be a useful churn signal.
- Demand is strongly seasonal. Active customers peak about 70% above normal in November and dip in January. December 2011 only covers 9 days (data ends Dec 9), so its drop isn't a real decline. I'll need to account for this when defining churn.