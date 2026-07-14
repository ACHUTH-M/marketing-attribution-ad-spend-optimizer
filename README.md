# Marketing Attribution & Ad Spend Optimizer

Stakeholder question: are we crediting the right channels for conversions, and should next month's budget move to a better-performing channel?

![Dashboard screenshot placeholder](dashboard/screenshot_placeholder.png)

## Business Problem

Marketing teams often judge campaigns using last-click attribution, which gives all conversion credit to the final channel before purchase. This can under-credit channels that influence customers earlier in the journey, such as Social, Email or Affiliate.

## Approach Summary

- Generate or ingest a campaign touchpoint dataset with `user_id`, `channel`, `timestamp`, `cost`, `conversion_flag`, and `revenue`.
- Clean timestamps, channel names, cost, conversion flags and revenue values.
- Build two attribution views:
  - Last-click attribution: all credit goes to the final pre-conversion touchpoint.
  - Linear multi-touch attribution: conversion and revenue credit are split evenly across a converted user's touchpoints.
- Compare channel conversions, attributed revenue, spend and ROAS.
- Recommend a simple budget reallocation from the lowest-ROAS channel to the highest-ROAS channel.

## Key Insight

Last-click over-credits bottom-of-funnel channels, while linear attribution shows Email and Affiliate contribute more value across the full customer journey.

## Assumptions

- No real Kaggle file was present, so this repo includes a reproducible synthetic marketing dataset.
- Synthetic data is for portfolio demonstration only and is not claimed as real customer or employer data.
- A simple linear multi-touch model is used for explainability.
- Projected revenue lift assumes recent attributed ROAS remains stable after reallocating a small share of spend.

## Tech Stack

Python, pandas, SQLite SQL, Jupyter Notebook, Plotly Dash, CSV exports.

## How To Run

```bash
python -m venv .venv
.venv\Scriptsctivate
pip install -r requirements.txt
python scripts/build_attribution_outputs.py
python dashboard/app.py
```

Open the local Dash URL printed in the terminal.

## Outputs

- `data/raw/marketing_campaign_synthetic.csv`
- `data/cleaned/marketing_campaign_cleaned.csv`
- `data/processed/channel_attribution_summary.csv`
- `data/processed/budget_reallocation_recommendation.csv`
- `notebooks/marketing_attribution_eda.ipynb`
- `dashboard/app.py`
