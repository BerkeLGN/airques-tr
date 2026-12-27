import sys
import time
from datetime import date, timedelta
from pathlib import Path
import pandas as pd
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.cities_81 import CITIES_81

RAW_DIR = ROOT_DIR / "data" / "raw"
OUTPUT_CSV = ROOT_DIR / "data" / "raw_dataset_81.csv"

WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

END_DATE = (date.today() - timedelta(days=2)).isoformat()
START_DATE = (date.today() - timedelta(days=732)).isoformat()


def request_with_retry(url: str, params: dict, max_retries: int = 4) -> dict:
    """Rate-limit ve geçici ağ hatalarına karşı yeniden denemeli GET isteği."""
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(url, params=params, timeout=30)
            if resp.status_code == 429:
                wait = 5 * attempt
                print(f"[429 Rate Limit] {wait} sn bekleniyor") 
                time.sleep(wait)
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException as exc:
            if attempt == max_retries:
                raise RuntimeError(f"İstek başarısız ({url}): {exc}") from exc
            wait = 2 * attempt
            print(f"    [Ağ hatası: {exc}] {wait} sn sonra tekrar deneniyor ({attempt}/{max_retries})")
            time.sleep(wait)
    raise RuntimeError("Maksimum deneme sayısına ulaşıldı.")


def fetch_city_data(city: dict) -> pd.DataFrame:
    """Tek bir il için hava durumu ve kirletici verilerini çekip günlük bazda birleştirir."""
    common = {
        "latitude": city["lat"],
        "longitude": city["lon"],
        "start_date": START_DATE,
        "end_date": END_DATE,
        "timezone": "Europe/Istanbul",
    }

    weather_params = {
        **common,
        "daily": ",".join([
            "temperature_2m_mean",
            "relative_humidity_2m_mean",
            "pressure_msl_mean",
            "wind_speed_10m_mean",
            "wind_direction_10m_dominant",
            "precipitation_sum",
        ]),
    }
    w_json = request_with_retry(WEATHER_URL, weather_params)
    elevation = w_json.get("elevation", 0.0)
    w_df = pd.DataFrame(w_json["daily"]).rename(columns={"time": "date"})

    aq_params = {
        **common,
        "hourly": "pm2_5,pm10,nitrogen_dioxide",
    }
    aq_json = request_with_retry(AIR_QUALITY_URL, aq_params)
    aq_hourly = pd.DataFrame(aq_json["hourly"])
    aq_hourly["date"] = aq_hourly["time"].str.slice(0, 10)
    aq_daily = (
        aq_hourly.groupby("date", as_index=False)[["pm2_5", "pm10", "nitrogen_dioxide"]]
        .mean()
    )

    df = pd.merge(w_df, aq_daily, on="date", how="inner")
    df["plate"] = city["plate"]
    df["city"] = city["slug"]
    df["lat"] = city["lat"]
    df["lon"] = city["lon"]
    df["elevation"] = elevation
    return df


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Tarih aralığı: {START_DATE} - {END_DATE}")
    print(f"Toplam il: {len(CITIES_81)}\n")

    all_frames = []

    for idx, city in enumerate(CITIES_81, start=1):
        city_csv = RAW_DIR / f"{city['plate']}_{city['slug']}.csv"

        if city_csv.exists():
            print(f"[{idx:02d}/81] {city['name']} zaten indirilmiş, atlanıyor.")
            all_frames.append(pd.read_csv(city_csv))
            continue

        print(f"[{idx:02d}/81] {city['name']} indiriliyor") 
        df = fetch_city_data(city)
        df.to_csv(city_csv, index=False)
        all_frames.append(df)
        time.sleep(0.5)  

    full_df = pd.concat(all_frames, ignore_index=True)
    full_df.to_csv(OUTPUT_CSV, index=False)
    print(f"\nTamamlandı. Toplam satır: {len(full_df):,}") 
    print(f"Birleştirilmiş veri seti: {OUTPUT_CSV}")


if __name__ == "__main__":
    main()