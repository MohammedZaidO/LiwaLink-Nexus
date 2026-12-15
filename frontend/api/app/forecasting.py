"""Reproducible Demand Forecasting & Seasonal Intelligence Pipeline.

Uses strictly chronological train/test splits (zero temporal leakage) on
clearly labeled synthetic 180-day sales histories. Compares:
  1. Seasonal-Naive (t - 7 days) baseline
  2. 7-Day Moving Average baseline
  3. GradientBoostingRegressor (squared error + quantile 0.10 / 0.90 intervals)

Note: Evaluation metrics reflect performance on synthetic prototype series
and must NOT be interpreted as real-world predictive validity.
"""

from __future__ import annotations

import math
import sqlite3
from datetime import date, timedelta
from typing import Any

import numpy as np

try:
    from sklearn.ensemble import GradientBoostingRegressor  # type: ignore
    _HAS_SKLEARN = True
except ImportError:
    _HAS_SKLEARN = False


class _NumpyRidgeRegressor:
    """Lightweight L2-regularized linear & empirical-quantile regressor in pure NumPy.

    Used on serverless runtimes (e.g., Vercel 250 MB limit) where scikit-learn/scipy
    exceed the bundle cap. Trained strictly on chronological X_train/y_train.
    """

    def __init__(self, loss: str = "squared_error", alpha: float = 0.5, l2: float = 2.0, **_kwargs: Any):
        self.loss = loss
        self.alpha = alpha
        self.l2 = l2
        self._mean: np.ndarray | None = None
        self._std: np.ndarray | None = None
        self._coef: np.ndarray | None = None
        self._intercept: float = 0.0
        self._q_offset: float = 0.0
        self.feature_importances_: np.ndarray = np.zeros(len(FEATURE_NAMES), dtype=float)

    def fit(self, X: np.ndarray, y: np.ndarray) -> "_NumpyRidgeRegressor":
        X = np.asarray(X, dtype=float)
        y = np.asarray(y, dtype=float)
        self._mean = X.mean(axis=0)
        self._std = np.where(X.std(axis=0) > 1e-8, X.std(axis=0), 1.0)
        Xs = (X - self._mean) / self._std
        Xb = np.column_stack([np.ones(len(Xs)), Xs])
        reg = np.eye(Xb.shape[1]) * self.l2
        reg[0, 0] = 0.0
        w = np.linalg.solve(Xb.T @ Xb + reg, Xb.T @ y)
        self._intercept = float(w[0])
        self._coef = w[1:]
        abs_c = np.abs(self._coef)
        total = float(abs_c.sum())
        self.feature_importances_ = abs_c / total if total > 0 else np.ones_like(abs_c) / len(abs_c)
        preds = Xb @ w
        if self.loss == "quantile":
            resid = y - preds
            self._q_offset = float(np.quantile(resid, self.alpha))
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype=float)
        Xs = (X - self._mean) / self._std
        return self._intercept + Xs @ self._coef + self._q_offset


if not _HAS_SKLEARN:
    GradientBoostingRegressor = _NumpyRidgeRegressor  # type: ignore

FEATURE_NAMES = [
    "dow_sin",
    "dow_cos",
    "doy_sin",
    "doy_cos",
    "is_weekend_uae",
    "is_festival_period",
    "lag_1",
    "lag_7",
    "rolling_mean_7",
    "rolling_mean_14",
    "repeat_share_lag7",
]


def _metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mae = float(np.mean(np.abs(y_true - y_pred)))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    denom = float(np.sum(np.abs(y_true)))
    wape = float(np.sum(np.abs(y_true - y_pred)) / denom * 100.0) if denom > 0 else 0.0
    return {
        "mae": round(mae, 3),
        "rmse": round(rmse, 3),
        "wape_pct": round(wape, 2),
    }


def _build_features_for_index(
    dates: list[date],
    units: list[float],
    festival: list[int],
    repeat_shares: list[float],
    idx: int,
) -> list[float]:
    d = dates[idx]
    dow = d.weekday()
    doy = d.timetuple().tm_yday
    is_weekend = 1.0 if dow in (4, 5) else 0.0
    lag_1 = units[idx - 1]
    lag_7 = units[idx - 7]
    roll_7 = float(np.mean(units[idx - 7 : idx]))
    roll_14 = float(np.mean(units[idx - 14 : idx]))
    rep_lag7 = repeat_shares[idx - 7]
    return [
        math.sin(2 * math.pi * dow / 7.0),
        math.cos(2 * math.pi * dow / 7.0),
        math.sin(2 * math.pi * doy / 365.0),
        math.cos(2 * math.pi * doy / 365.0),
        is_weekend,
        float(festival[idx]),
        float(lag_1),
        float(lag_7),
        roll_7,
        roll_14,
        float(rep_lag7),
    ]


def run_demand_forecast(
    conn: sqlite3.Connection,
    product_id: str = "prod-sku-date-box",
    producer_id: str | None = None,
    horizon_days: int = 14,
    scenario_festival_multiplier: float = 1.0,
    scenario_repeat_lift_pct: float = 0.0,
    scenario_daily_capacity_override: int | None = None,
) -> dict[str, Any]:
    if producer_id:
        rows = conn.execute(
            """
            SELECT sale_date, SUM(units_sold) AS units, MAX(is_festival_period) AS is_fest,
                   SUM(repeat_customer_units) AS rep_units, MAX(is_synthetic) AS is_synth
            FROM daily_sales_history
            WHERE product_id = ? AND producer_id = ?
            GROUP BY sale_date
            ORDER BY sale_date ASC
            """,
            (product_id, producer_id),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT sale_date, SUM(units_sold) AS units, MAX(is_festival_period) AS is_fest,
                   SUM(repeat_customer_units) AS rep_units, MAX(is_synthetic) AS is_synth
            FROM daily_sales_history
            WHERE product_id = ?
            GROUP BY sale_date
            ORDER BY sale_date ASC
            """,
            (product_id,),
        ).fetchall()

    if len(rows) < 35:
        raise ValueError(f"Insufficient history for product '{product_id}' (found {len(rows)} days)")

    dates = [date.fromisoformat(r["sale_date"]) for r in rows]
    units = [float(r["units"]) for r in rows]
    festival = [int(r["is_fest"]) for r in rows]
    repeat_shares = [
        (float(r["rep_units"]) / float(r["units"])) if r["units"] > 0 else 0.0
        for r in rows
    ]

    # Build strictly lagged feature matrix starting at index 14
    X_all, y_all, idx_dates = [], [], []
    for i in range(14, len(rows)):
        X_all.append(_build_features_for_index(dates, units, festival, repeat_shares, i))
        y_all.append(units[i])
        idx_dates.append(dates[i])

    X_arr = np.asarray(X_all, dtype=float)
    y_arr = np.asarray(y_all, dtype=float)

    # Strictly chronological 80/20 split (no shuffling, zero temporal leakage)
    split_idx = int(len(X_arr) * 0.80)
    X_train, y_train = X_arr[:split_idx], y_arr[:split_idx]
    X_test, y_test = X_arr[split_idx:], y_arr[split_idx:]
    test_dates = idx_dates[split_idx:]

    # Baseline 1: Seasonal-Naive (t - 7) -> feature index 7 is lag_7
    pred_naive = X_test[:, 7]
    # Baseline 2: 7-Day Moving Average -> feature index 8 is rolling_mean_7
    pred_ma7 = X_test[:, 8]

    # ML Model: GradientBoostingRegressor (point + P10/P90 uncertainty intervals)
    gbr = GradientBoostingRegressor(
        n_estimators=120,
        max_depth=3,
        learning_rate=0.06,
        random_state=42,
    )
    gbr.fit(X_train, y_train)
    pred_gbr = np.maximum(0.0, gbr.predict(X_test))

    gbr_p10 = GradientBoostingRegressor(
        loss="quantile", alpha=0.10, n_estimators=90, max_depth=3, learning_rate=0.06, random_state=42
    ).fit(X_train, y_train)
    gbr_p90 = GradientBoostingRegressor(
        loss="quantile", alpha=0.90, n_estimators=90, max_depth=3, learning_rate=0.06, random_state=42
    ).fit(X_train, y_train)

    eval_models = {
        "seasonal_naive_t7": _metrics(y_test, pred_naive),
        "moving_average_7d": _metrics(y_test, pred_ma7),
        "gradient_boosting": _metrics(y_test, pred_gbr),
    }

    # Feature importances
    importances = sorted(
        [
            {"feature": name, "importance": round(float(imp), 4)}
            for name, imp in zip(FEATURE_NAMES, gbr.feature_importances_)
        ],
        key=lambda x: -x["importance"],
    )

    # Refit on full series for forward recursive horizon forecast
    gbr_full = GradientBoostingRegressor(
        n_estimators=120, max_depth=3, learning_rate=0.06, random_state=42
    ).fit(X_arr, y_arr)
    p10_full = GradientBoostingRegressor(
        loss="quantile", alpha=0.10, n_estimators=90, max_depth=3, learning_rate=0.06, random_state=42
    ).fit(X_arr, y_arr)
    p90_full = GradientBoostingRegressor(
        loss="quantile", alpha=0.90, n_estimators=90, max_depth=3, learning_rate=0.06, random_state=42
    ).fit(X_arr, y_arr)

    sim_dates = list(dates)
    sim_units = list(units)
    sim_fest = list(festival)
    sim_rep = list(repeat_shares)

    # Inventory & daily capacity for stockout risk assessment
    if producer_id:
        inv_row = conn.execute(
            "SELECT inventory_units, daily_capacity_units FROM producer_products WHERE product_id = ? AND producer_id = ?",
            (product_id, producer_id),
        ).fetchone()
        current_inventory = int(inv_row["inventory_units"]) if inv_row else 35
        daily_cap = int(inv_row["daily_capacity_units"]) if inv_row else 6
    else:
        inv_row = conn.execute(
            "SELECT COALESCE(SUM(inventory_units), 0) AS inv, COALESCE(SUM(daily_capacity_units), 0) AS cap FROM producer_products WHERE product_id = ?",
            (product_id,),
        ).fetchone()
        current_inventory = int(inv_row["inv"])
        daily_cap = int(inv_row["cap"])

    if scenario_daily_capacity_override is not None:
        daily_cap = max(0, int(scenario_daily_capacity_override))

    forecast_points: list[dict[str, Any]] = []
    projected_stock = float(current_inventory)
    stockout_days = 0
    total_forecast_units = 0.0

    repeat_factor = 1.0 + (scenario_repeat_lift_pct / 100.0)
    last_date = dates[-1]
    for step in range(1, horizon_days + 1):
        fd = last_date + timedelta(days=step)
        # Liwa International Festival runs through Dec 31; Jan transitions to post-festival
        is_f = 1 if fd.month == 12 else 0
        sim_dates.append(fd)
        sim_fest.append(is_f)
        sim_rep.append(min(0.85, (0.26 if is_f else 0.44) * repeat_factor))
        sim_units.append(0.0)

        idx = len(sim_dates) - 1
        feat = np.asarray([_build_features_for_index(sim_dates, sim_units, sim_fest, sim_rep, idx)])
        raw_p50 = max(1.0, float(gbr_full.predict(feat)[0]))
        raw_p10 = max(0.0, min(raw_p50, float(p10_full.predict(feat)[0])))
        raw_p90 = max(raw_p50, float(p90_full.predict(feat)[0]))

        mult = (scenario_festival_multiplier if is_f else 1.0) * repeat_factor
        p50 = round(raw_p50 * mult, 1)
        p10 = round(raw_p10 * mult, 1)
        p90 = round(raw_p90 * mult, 1)
        sim_units[idx] = p50

        projected_stock = projected_stock + daily_cap - p50
        is_stockout = projected_stock < 0
        if is_stockout:
            stockout_days += 1
        total_forecast_units += p50

        forecast_points.append(
            {
                "date": fd.isoformat(),
                "is_festival_period": bool(is_f),
                "predicted_units": p50,
                "lower_p10": p10,
                "upper_p90": p90,
                "projected_ending_stock": round(projected_stock, 1),
                "stockout_risk": is_stockout,
            }
        )

    # Recent holdout comparison series for chart
    holdout_series = [
        {
            "date": test_dates[i].isoformat(),
            "actual": round(float(y_test[i]), 1),
            "gradient_boosting": round(float(pred_gbr[i]), 1),
            "seasonal_naive": round(float(pred_naive[i]), 1),
            "moving_average_7d": round(float(pred_ma7[i]), 1),
        }
        for i in range(len(test_dates))
    ]

    risk_level = "high" if stockout_days >= 4 else ("medium" if stockout_days >= 1 else "low")
    product_row = conn.execute(
        "SELECT name_en, name_ar FROM products WHERE id = ?", (product_id,)
    ).fetchone()

    return {
        "product_id": product_id,
        "product_name_en": product_row["name_en"] if product_row else product_id,
        "product_name_ar": product_row["name_ar"] if product_row else product_id,
        "producer_id": producer_id,
        "data_provenance": {
            "is_synthetic": True,
            "history_days": len(rows),
            "train_days": int(len(X_train)),
            "test_days": int(len(X_test)),
            "split_method": "Strictly chronological 80/20 holdout (zero temporal leakage)",
            "disclaimer": "Synthetic prototype sales series for methodology validation; not real-world predictive validity.",
        },
        "evaluation": eval_models,
        "feature_importance": importances,
        "holdout_series": holdout_series,
        "forecast": forecast_points,
        "inventory_outlook": {
            "starting_inventory": current_inventory,
            "daily_production_capacity": daily_cap,
            "horizon_days": horizon_days,
            "total_expected_demand": round(total_forecast_units, 1),
            "total_available_supply": current_inventory + daily_cap * horizon_days,
            "stockout_days": stockout_days,
            "stockout_risk_level": risk_level,
        },
        "scenario_params": {
            "festival_multiplier": scenario_festival_multiplier,
            "repeat_lift_pct": scenario_repeat_lift_pct,
            "daily_capacity_override": scenario_daily_capacity_override,
        },
    }
