from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from app.config import settings

POLLUTANTS = ["pm2_5", "pm10", "nitrogen_dioxide"]


class AirQualityPredictor:
    def __init__(self, model_path: str | None = None) -> None:
        self.model_path = Path(model_path or settings.MODEL_PATH)
        self.model: Any = None
        self.feature_cols: list[str] = []
        self.categorical_cols: list[str] = []
        self.city_to_id: dict[str, int] = {}
        self.city_categories: list[int] = []
        self.is_loaded: bool = False

    def load_model(self) -> None:
        """Eğitilmiş model paketini diskten bir kez belleğe yükler."""
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"Model dosyası bulunamadı: {self.model_path}"
            )

        bundle = joblib.load(self.model_path)
        self.model = bundle["model"]
        self.feature_cols = list(bundle["feature_cols"])
        self.categorical_cols = list(bundle.get("categorical_cols", ["city_id"]))
        self.city_to_id = dict(bundle.get("city_to_id", {}))
        self.city_categories = sorted(set(self.city_to_id.values()))
        self.is_loaded = True

    def _build_latest_row(
        self,
        history_df: pd.DataFrame,
        city_name: str,
        plate: str,
        lat: float,
        lon: float,
        elevation: float,
    ) -> tuple[pd.DataFrame, dict[str, Any], str]:
        """Son 8 günlük veriden bugüne ait tek bir özellik satırı ve güncel özeti üretir."""
        df = history_df.copy().sort_values("date").reset_index(drop=True)
        if len(df) < 7:
            raise ValueError(
                f"7 günlük kayan ortalama için en az 7 günlük veri gerekiyor, gelen: {len(df)}"
            )

        latest = df.iloc[-1]
        prev = df.iloc[-2]
        latest_date = pd.Timestamp(latest["date"])
        target_date = latest_date + pd.Timedelta(days=1)

        city_id = int(self.city_to_id.get(city_name, int(plate)))

        # Döngüsel zaman özellikleri (ertesi günün tarihi için)
        month_sin = float(np.sin(2 * np.pi * target_date.month / 12.0))
        month_cos = float(np.cos(2 * np.pi * target_date.month / 12.0))

        dow = target_date.dayofweek
        dow_sin = float(np.sin(2 * np.pi * dow / 7.0))
        dow_cos = float(np.cos(2 * np.pi * dow / 7.0))
        is_weekend = int(dow >= 5)

        # Bugünün rüzgâr yönü (sin/cos)
        wind_dir = float(latest["wind_direction_10m_dominant"])
        wind_dir_sin = float(np.sin(np.deg2rad(wind_dir)))
        wind_dir_cos = float(np.cos(np.deg2rad(wind_dir)))

        pm2_5_now = float(latest["pm2_5"])
        pm10_now = float(latest["pm10"])
        no2_now = float(latest["nitrogen_dioxide"])
        pm_ratio = pm2_5_now / (pm10_now + 1e-6)

        row: dict[str, Any] = {
            "city_id": city_id,
            "lat": float(lat),
            "lon": float(lon),
            "elevation": float(elevation),
            "month_sin": month_sin,
            "month_cos": month_cos,
            "dow_sin": dow_sin,
            "dow_cos": dow_cos,
            "is_weekend": is_weekend,
            "wind_dir_sin": wind_dir_sin,
            "wind_dir_cos": wind_dir_cos,
            "temperature_2m_mean": float(latest["temperature_2m_mean"]),
            "relative_humidity_2m_mean": float(latest["relative_humidity_2m_mean"]),
            "pressure_msl_mean": float(latest["pressure_msl_mean"]),
            "wind_speed_10m_mean": float(latest["wind_speed_10m_mean"]),
            "precipitation_sum": float(latest["precipitation_sum"]),
            "pm2_5": pm2_5_now,
            "pm10": pm10_now,
            "nitrogen_dioxide": no2_now,
            "pm_ratio": pm_ratio,
        }

        # Gecikmeli (t-1) özellikler
        for col in [
            "pm2_5",
            "pm10",
            "nitrogen_dioxide",
            "temperature_2m_mean",
            "wind_speed_10m_mean",
            "pressure_msl_mean",
        ]:
            row[f"{col}_lag1"] = float(prev[col])

        # Trend (diff1) ve kayan ortalamalar (roll3, roll7)
        for col in POLLUTANTS:
            row[f"{col}_diff1"] = float(latest[col]) - float(prev[col])
            row[f"{col}_roll3"] = float(df[col].tail(3).mean())
            row[f"{col}_roll7"] = float(df[col].tail(7).mean())

        X = pd.DataFrame([row])[self.feature_cols]
        if "city_id" in X.columns and self.city_categories:
            X["city_id"] = pd.Categorical(X["city_id"], categories=self.city_categories)
        elif "city_id" in X.columns:
            X["city_id"] = X["city_id"].astype("category")

        current_conditions = {
            "date": str(latest_date.date()),
            "temperature_c": round(float(latest["temperature_2m_mean"]), 1),
            "humidity_pct": round(float(latest["relative_humidity_2m_mean"]), 1),
            "pressure_hpa": round(float(latest["pressure_msl_mean"]), 1),
            "wind_speed_kmh": round(float(latest["wind_speed_10m_mean"]), 1),
            "wind_direction_deg": round(wind_dir, 1),
            "precipitation_mm": round(float(latest["precipitation_sum"]), 2),
            "pollutants": {
                "pm2_5": round(pm2_5_now, 2),
                "pm10": round(pm10_now, 2),
                "no2": round(no2_now, 2),
            },
        }

        return X, current_conditions, str(target_date.date())

    def predict_next_day(
        self,
        history_df: pd.DataFrame,
        city_name: str,
        plate: str,
        lat: float,
        lon: float,
        elevation: float,
    ) -> dict[str, Any]:
        """Güncel verilerden ertesi günün (t+1) PM2.5, PM10 ve NO2 tahminini üretir."""
        if not self.is_loaded or self.model is None:
            self.load_model()

        X, current_conditions, target_date = self._build_latest_row(
            history_df=history_df,
            city_name=city_name,
            plate=plate,
            lat=lat,
            lon=lon,
            elevation=elevation,
        )

        raw_pred = np.clip(self.model.predict(X)[0], 0.0, None)

        return {
            "target_date": target_date,
            "predicted_pollutants": {
                "pm2_5": round(float(raw_pred[0]), 2),
                "pm10": round(float(raw_pred[1]), 2),
                "no2": round(float(raw_pred[2]), 2),
            },
            "current_conditions": current_conditions,
        }


# Uygulama genelinde kullanılacak tekil tahminci nesnesi
predictor = AirQualityPredictor()