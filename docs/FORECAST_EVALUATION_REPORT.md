# LiwaLink Nexus — Demand Forecasting Evaluation Report

**Generated:** 2026-12-15 12:33 UTC  
**Validation Protocol:** Strict chronological 80/20 train/test split on 180-day reproducible synthetic daily sales histories (`is_synthetic=1`, `seed=42`). No random shuffling and zero future leakage.  
**Models Evaluated:** `GradientBoostingRegressor` (with P10/P90 quantile uncertainty bands) vs. Seasonal-Naive (`t-7`) and 7-Day Moving Average baselines.

## Holdout Accuracy Comparison (Chronological 20% Test Window)

| Producer & SKU | Model | MAE (units/day) | RMSE | WAPE (%) | 14-Day Stockout Risk |
|---|---|---:|---:|---:|---|
| Umm Saeed Productive Family Dates — Premium Emirati Date Gift Box (1kg) | Seasonal-Naive (t-7) | 6.38 | 9.96 | 26.0% | — |
| Umm Saeed Productive Family Dates — Premium Emirati Date Gift Box (1kg) | 7-Day Moving Average | 4.87 | 7.31 | 19.8% | — |
| Umm Saeed Productive Family Dates — Premium Emirati Date Gift Box (1kg) | **Gradient Boosting (GBR)** | 8.54 | 11.93 | 34.8% | high |
| Hameem Dune Date Growers — Premium Emirati Date Gift Box (1kg) | Seasonal-Naive (t-7) | 4.56 | 7.71 | 22.0% | — |
| Hameem Dune Date Growers — Premium Emirati Date Gift Box (1kg) | 7-Day Moving Average | 4.68 | 6.58 | 22.6% | — |
| Hameem Dune Date Growers — Premium Emirati Date Gift Box (1kg) | **Gradient Boosting (GBR)** | 6.97 | 10.38 | 33.6% | high |
| Al Mezaira'a Oasis Palm Farm — Premium Emirati Date Gift Box (1kg) | Seasonal-Naive (t-7) | 8.12 | 12.45 | 26.1% | — |
| Al Mezaira'a Oasis Palm Farm — Premium Emirati Date Gift Box (1kg) | 7-Day Moving Average | 5.97 | 8.89 | 19.2% | — |
| Al Mezaira'a Oasis Palm Farm — Premium Emirati Date Gift Box (1kg) | **Gradient Boosting (GBR)** | 11.74 | 16.75 | 37.8% | high |
| Mahdar Bin Usayyan Heritage Palms — Organic Liwa Dibs Date Syrup (350ml) | Seasonal-Naive (t-7) | 4.32 | 6.30 | 26.2% | — |
| Mahdar Bin Usayyan Heritage Palms — Organic Liwa Dibs Date Syrup (350ml) | 7-Day Moving Average | 3.33 | 4.60 | 20.2% | — |
| Mahdar Bin Usayyan Heritage Palms — Organic Liwa Dibs Date Syrup (350ml) | **Gradient Boosting (GBR)** | 6.25 | 8.67 | 37.9% | high |
| Al Mirfa Coastal Gahwa & Spice House — Emirati Cardamom & Saffron Gahwa (500g) | Seasonal-Naive (t-7) | 5.15 | 8.10 | 26.8% | — |
| Al Mirfa Coastal Gahwa & Spice House — Emirati Cardamom & Saffron Gahwa (500g) | 7-Day Moving Average | 4.30 | 6.32 | 22.4% | — |
| Al Mirfa Coastal Gahwa & Spice House — Emirati Cardamom & Saffron Gahwa (500g) | **Gradient Boosting (GBR)** | 7.84 | 11.17 | 40.8% | high |
| Shah Oasis Sadu & Khoos Collective — Palm-Frond Khoos Heritage Basket | Seasonal-Naive (t-7) | 3.09 | 4.69 | 27.0% | — |
| Shah Oasis Sadu & Khoos Collective — Palm-Frond Khoos Heritage Basket | 7-Day Moving Average | 2.79 | 3.95 | 24.4% | — |
| Shah Oasis Sadu & Khoos Collective — Palm-Frond Khoos Heritage Basket | **Gradient Boosting (GBR)** | 4.27 | 6.07 | 37.3% | high |
| Madinat Zayed Desert Apiary — Al Dhafra Raw Sidr Desert Honey (500g) | Seasonal-Naive (t-7) | 3.91 | 6.27 | 27.4% | — |
| Madinat Zayed Desert Apiary — Al Dhafra Raw Sidr Desert Honey (500g) | 7-Day Moving Average | 2.93 | 5.02 | 20.5% | — |
| Madinat Zayed Desert Apiary — Al Dhafra Raw Sidr Desert Honey (500g) | **Gradient Boosting (GBR)** | 5.45 | 7.58 | 38.2% | high |
| Ghayathi Productive Families Atelier — Talli Embroidered Heritage Gift Pouch | Seasonal-Naive (t-7) | 4.15 | 6.01 | 30.4% | — |
| Ghayathi Productive Families Atelier — Talli Embroidered Heritage Gift Pouch | 7-Day Moving Average | 3.56 | 4.81 | 26.1% | — |
| Ghayathi Productive Families Atelier — Talli Embroidered Heritage Gift Pouch | **Gradient Boosting (GBR)** | 5.56 | 8.04 | 40.7% | high |

## Scientific Integrity Notes
- All historical sales series are **synthetic prototype data** generated with explicit seasonal festival peaks, weekend uplift, and post-festival decay (`seed=42`).
- Forecast accuracy metrics reflect real out-of-sample chronological holdout performance on this synthetic benchmark — not claims of live Al Dhafra commercial sales.
- Uncertainty bands use quantile regression (`loss='quantile'`, `alpha=0.10` and `alpha=0.90`) so producers see conservative and peak-demand bounds rather than brittle point estimates.

## Reproducibility
```bash
cd backend && .venv/bin/python scripts/run_benchmarks.py
```
