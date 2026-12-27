from typing import TypedDict


class AQIResult(TypedDict):
    european_aqi: int
    aqi_category: str
    aqi_color: str
    health_advice: str


# Avrupa Hava Kalitesi İndeksi (EAQI) üst sınırları (µg/m³)
# Sıra: 1=İyi, 2=Orta, 3=Makul, 4=Kötü, 5=Çok Kötü, 6=Aşırı Kötü
THRESHOLDS: dict[str, list[float]] = {
    "pm2_5": [10.0, 20.0, 25.0, 50.0, 75.0],
    "pm10": [20.0, 40.0, 50.0, 100.0, 150.0],
    "no2": [40.0, 90.0, 120.0, 230.0, 340.0],
}

AQI_META: dict[int, tuple[str, str, str]] = {
    1: (
        "İyi",
        "#10B981",
        "Açık hava aktiviteleri için ideal koşullar.",
    ),
    2: (
        "Orta",
        "#84CC16",
        "Genel nüfus için uygun; aşırı hassas kişiler, uzun süreli efordan kaçınmalı.", 
    ),
    3: (
        "Makul",
        "#FACC15",
        "Genel nüfus için normal; solunum hassasiyeti olanlar, yoğun dış mekan egzersizini azaltmalı.",
    ),
    4: (
        "Kötü",
        "#F97316",
        "Hassas gruplar, dış mekan aktivitelerini sınırlandırmalı; genel nüfus, uzun süreli ağır efordan kaçınmalı.",
    ),
    5: (
        "Çok Kötü",
        "#EF4444",
        "Herkes açık hava eforunu azaltmalı; hassas gruplar mümkünse kapalı alanda kalmalı.",
    ),
    6: (
        "Aşırı Kötü",
        "#7F1D1D",
        "Açık hava aktiviteleri ertelenmeli ve pencereler kapalı tutulmalı.",
    ),
}


def _sub_index(pollutant: str, value: float) -> int:
    """Tek bir kirletici konsantrasyonu için 1-6 arası alt indeks hesaplar."""
    limits = THRESHOLDS[pollutant]
    for idx, upper in enumerate(limits, start=1):
        if value <= upper:
            return idx
    return 6


def calculate_european_aqi(pm2_5: float, pm10: float, no2: float) -> AQIResult:
    """Üç kirletici değerinden en kötü (maksimum) EAQI skorunu ve açıklamasını döndürür."""
    scores = [
        _sub_index("pm2_5", max(0.0, pm2_5)),
        _sub_index("pm10", max(0.0, pm10)),
        _sub_index("no2", max(0.0, no2)),
    ]
    overall = max(scores)
    category, color, advice = AQI_META[overall]

    return {
        "european_aqi": overall,
        "aqi_category": category,
        "aqi_color": color,
        "health_advice": advice,
    } 