import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.multioutput import MultiOutputRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT_DIR / "data" / "raw_dataset_81.csv"
ARTIFACTS_DIR = ROOT_DIR / "model_artifacts"
MODEL_PATH = ARTIFACTS_DIR / "model.joblib"
METRICS_PATH = ARTIFACTS_DIR / "model_metrics.json"

TARGETS = ["target_pm2_5", "target_pm10", "target_no2"]
POLLUTANTS = ["pm2_5", "pm10", "nitrogen_dioxide"]


def build_features(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str], list[str], dict[str, int]]:
    """Sızıntısız gecikmeli, trend, döngüsel özellikleri üretir."""
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["city", "date"]).reset_index(drop=True)

    # İl kodlama (1 - 81)
    city_to_id = {
        row["city"]: int(row["plate"])
        for _, row in df[["city", "plate"]].drop_duplicates().iterrows()
    }
    df["city_id"] = df["city"].map(city_to_id)

    # İl bazında nadir eksik değerleri doldur
    base_cols = [
        "temperature_2m_mean",
        "relative_humidity_2m_mean",
        "pressure_msl_mean",
        "wind_speed_10m_mean",
        "wind_direction_10m_dominant",
        "precipitation_sum",
        "pm2_5",
        "pm10",
        "nitrogen_dioxide",
    ]
    df[base_cols] = df.groupby("city")[base_cols].transform(lambda s: s.ffill()) 

    # Döngüsel zaman ve haftanın günü özellikleri (ertesi günün tarihi için)
    next_date = df["date"] + pd.Timedelta(days=1)
    df["month_sin"] = np.sin(2 * np.pi * next_date.dt.month / 12.0)
    df["month_cos"] = np.cos(2 * np.pi * next_date.dt.month / 12.0)

    dow = next_date.dt.dayofweek  # 0=Pzt ... 6=Paz
    df["dow_sin"] = np.sin(2 * np.pi * dow / 7.0)
    df["dow_cos"] = np.cos(2 * np.pi * dow / 7.0)
    df["is_weekend"] = (dow >= 5).astype(int)

    # Bugünün rüzgâr yönü (sin/cos)
    df["wind_dir_sin"] = np.sin(np.deg2rad(df["wind_direction_10m_dominant"]))
    df["wind_dir_cos"] = np.cos(np.deg2rad(df["wind_direction_10m_dominant"]))

    # İnce / kaba partikül oranı
    df["pm_ratio"] = df["pm2_5"] / (df["pm10"] + 1e-6)

    # Gecikmeli (t-1), trend (diff1) ve kayan ortalama (roll3, roll7) özellikler
    grp = df.groupby("city")
    lag_cols = []
    for col in ["pm2_5", "pm10", "nitrogen_dioxide", "temperature_2m_mean", "wind_speed_10m_mean", "pressure_msl_mean"]:
        lag_name = f"{col}_lag1"
        df[lag_name] = grp[col].shift(1)
        lag_cols.append(lag_name)

    trend_cols = []
    for col in POLLUTANTS:
        diff_name = f"{col}_diff1"
        roll3_name = f"{col}_roll3"
        roll7_name = f"{col}_roll7"
        df[diff_name] = df[col] - grp[col].shift(1)
        df[roll3_name] = grp[col].transform(lambda s: s.rolling(3).mean())
        df[roll7_name] = grp[col].transform(lambda s: s.rolling(7).mean())
        trend_cols.extend([diff_name, roll3_name, roll7_name])

    # Hedefler: Ertesi günün (t+1) kirlilik değerleri
    df["target_pm2_5"] = grp["pm2_5"].shift(-1)
    df["target_pm10"] = grp["pm10"].shift(-1)
    df["target_no2"] = grp["nitrogen_dioxide"].shift(-1) 

    numeric_cols = [
        "lat",
        "lon",
        "elevation",
        "month_sin",
        "month_cos",
        "dow_sin",
        "dow_cos",
        "is_weekend",
        "wind_dir_sin",
        "wind_dir_cos",
        "temperature_2m_mean",
        "relative_humidity_2m_mean",
        "pressure_msl_mean",
        "wind_speed_10m_mean",
        "precipitation_sum",
        "pm2_5",
        "pm10",
        "nitrogen_dioxide",
        "pm_ratio",
        *lag_cols,
        *trend_cols,
    ]
    categorical_cols = ["city_id"]
    feature_cols = categorical_cols + numeric_cols

    df = df.dropna(subset=feature_cols + TARGETS).reset_index(drop=True)
    df["city_id"] = df["city_id"].astype("category")
    return df, feature_cols, numeric_cols, categorical_cols, city_to_id


def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    results = {}
    for idx, label in enumerate(["pm2_5", "pm10", "no2"]):
        mae = mean_absolute_error(y_true[:, idx], y_pred[:, idx])
        rmse = float(np.sqrt(mean_squared_error(y_true[:, idx], y_pred[:, idx])))
        r2 = r2_score(y_true[:, idx], y_pred[:, idx])
        results[label] = {
            "mae": round(float(mae), 3),
            "rmse": round(rmse, 3),
            "r2": round(float(r2), 4),
        }
    return results


def mean_mae(metrics: dict) -> float:
    return float(np.mean([vals["mae"] for vals in metrics.values()]))


def print_metrics(name: str, metrics: dict) -> None:
    print(f"\n--- {name} ---")
    for label, vals in metrics.items():
        print(
            f"  {label.upper():5s} | MAE: {vals['mae']:6.3f} | "
            f"RMSE: {vals['rmse']:6.3f} | R2: {vals['r2']:.4f}"
        )


def make_ridge_pipeline(alpha: float, numeric_cols: list[str], categorical_cols: list[str]) -> Pipeline:
    pre = ColumnTransformer([
        ("num", StandardScaler(), numeric_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_cols),
    ])
    return Pipeline([
        ("pre", pre),
        ("model", MultiOutputRegressor(Ridge(alpha=alpha))),
    ])


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Veri seti bulunamadı: {DATA_PATH}") 

    print("Veri Yükleme ve Özellik")
    raw_df = pd.read_csv(DATA_PATH)
    df, feature_cols, numeric_cols, categorical_cols, city_to_id = build_features(raw_df)

    # Kronolojik Bölme: %70 Eğitim / %15 Doğrulama / %15 Test 
    unique_dates = np.sort(df["date"].unique())
    train_end_idx = int(len(unique_dates) * 0.70)
    val_end_idx = int(len(unique_dates) * 0.85)

    train_cutoff = unique_dates[train_end_idx - 1]
    val_cutoff = unique_dates[val_end_idx - 1]

    train_df = df[df["date"] <= train_cutoff]
    val_df = df[(df["date"] > train_cutoff) & (df["date"] <= val_cutoff)]
    test_df = df[df["date"] > val_cutoff]
    train_val_df = df[df["date"] <= val_cutoff]

    X_train, y_train = train_df[feature_cols], train_df[TARGETS].values
    X_val, y_val = val_df[feature_cols], val_df[TARGETS].values
    X_train_val, y_train_val = train_val_df[feature_cols], train_val_df[TARGETS].values
    X_test, y_test = test_df[feature_cols], test_df[TARGETS].values

    print(f"Temiz Toplam Satır: {len(df):,}")
    print(f"Toplam Özellik: {len(feature_cols)}")
    print(f"Eğitim Seti: {len(train_df):,} satır (<= {pd.Timestamp(train_cutoff).date()})")
    print(f"Doğrulama Seti: {len(val_df):,} satır (<= {pd.Timestamp(val_cutoff).date()})")
    print(f"Test Seti: {len(test_df):,} satır (>  {pd.Timestamp(val_cutoff).date()})") 

    # Doğrulama Seti ile Hiperparametre Seçimi
    print("\nDoğrulama Seti Üzerinde Hiperparametre Seçimi")

    best_alpha = None
    best_ridge_score = float("inf")
    best_ridge_val_metrics = None
    for alpha in [0.1, 1.0, 10.0, 50.0]:
        pipe = make_ridge_pipeline(alpha, numeric_cols, categorical_cols)
        pipe.fit(X_train, y_train)
        pred_val = np.clip(pipe.predict(X_val), 0, None)
        m = evaluate_predictions(y_val, pred_val)
        score = mean_mae(m)
        print(f"  Ridge (alpha={alpha:<4}) - Val Ortalama MAE: {score:.3f}")
        if score < best_ridge_score:
            best_ridge_score = score
            best_alpha = alpha
            best_ridge_val_metrics = m

    lgbm_candidates = [
        dict(n_estimators=500, learning_rate=0.04, num_leaves=31, colsample_bytree=0.8, subsample=0.8),
        dict(n_estimators=700, learning_rate=0.03, num_leaves=31, colsample_bytree=0.8, subsample=0.8),
        dict(n_estimators=700, learning_rate=0.03, num_leaves=63, colsample_bytree=0.8, subsample=0.8),
    ]
    base_lgbm_args = dict(subsample_for_bin=50000, random_state=42, n_jobs=-1, verbose=-1)

    best_lgbm_cfg = None
    best_lgbm_score = float("inf")
    best_lgbm_val_metrics = None
    for idx, cfg in enumerate(lgbm_candidates, start=1):
        model = MultiOutputRegressor(LGBMRegressor(**cfg, **base_lgbm_args))
        model.fit(X_train, y_train)
        pred_val = np.clip(model.predict(X_val), 0, None)
        m = evaluate_predictions(y_val, pred_val)
        score = mean_mae(m)
        print(
            f"LightGBM Aday {idx} (n={cfg['n_estimators']}, lr={cfg['learning_rate']}, "
            f"leaves={cfg['num_leaves']}) - Val Ortalama MAE: {score:.3f}"
        )
        if score < best_lgbm_score:
            best_lgbm_score = score
            best_lgbm_cfg = cfg
            best_lgbm_val_metrics = m

    print(f"\nSeçilen Ridge Alpha: {best_alpha}") 
    print(f"Seçilen LightGBM: {best_lgbm_cfg}")

    # Train+Val (%85) ile Eğit ve Gizli Test Setinde (%15) Ölç ---
    print("\n[Aşama 2] Nihai Test Seti Değerlendirmesi (Holdout %15)...")

    y_pred_persist = test_df[POLLUTANTS].values
    persist_metrics = evaluate_predictions(y_test, y_pred_persist)
    print_metrics("Persistence Baseline (Test)", persist_metrics)

    ridge_eval = make_ridge_pipeline(best_alpha, numeric_cols, categorical_cols)
    ridge_eval.fit(X_train_val, y_train_val)
    y_pred_ridge = np.clip(ridge_eval.predict(X_test), 0, None)
    ridge_metrics = evaluate_predictions(y_test, y_pred_ridge)
    print_metrics(f"Ridge Baseline (alpha={best_alpha}, Test)", ridge_metrics)

    lgbm_eval = MultiOutputRegressor(LGBMRegressor(**best_lgbm_cfg, **base_lgbm_args))
    lgbm_eval.fit(X_train_val, y_train_val)
    y_pred_lgbm = np.clip(lgbm_eval.predict(X_test), 0, None)
    lgbm_metrics = evaluate_predictions(y_test, y_pred_lgbm)
    print_metrics("LightGBM (Ana Model - Test)", lgbm_metrics)

    # Deploy için final model
    print("\nFinal LightGBM modeli eğitiliyor") 
    final_model = MultiOutputRegressor(LGBMRegressor(**best_lgbm_cfg, **base_lgbm_args))
    final_model.fit(df[feature_cols], df[TARGETS].values)

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    bundle = {
        "model": final_model,
        "feature_cols": feature_cols,
        "categorical_cols": categorical_cols,
        "target_cols": TARGETS,
        "city_to_id": city_to_id,
    }
    joblib.dump(bundle, MODEL_PATH)

    metrics_payload = {
        "version": "1.1.0",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "total_rows": int(len(df)),
        "train_rows": int(len(train_df)),
        "val_rows": int(len(val_df)),
        "test_rows": int(len(test_df)),
        "train_cutoff_date": str(pd.Timestamp(train_cutoff).date()),
        "val_cutoff_date": str(pd.Timestamp(val_cutoff).date()),
        "best_params": {
            "ridge_alpha": best_alpha,
            "lightgbm": best_lgbm_cfg,
        },
        "feature_count": len(feature_cols),
        "features": feature_cols,
        "validation_models": {
            "ridge_baseline": best_ridge_val_metrics,
            "lightgbm": best_lgbm_val_metrics,
        },
        "models": {
            "persistence_baseline": persist_metrics,
            "ridge_baseline": ridge_metrics,
            "lightgbm": lgbm_metrics,
        },
    }
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, ensure_ascii=False, indent=2)

    print(f"\nModel kaydedildi: {MODEL_PATH}")
    print(f"Metrikler kaydedildi: {METRICS_PATH}")


if __name__ == "__main__":
    main() 