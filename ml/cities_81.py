from typing import Dict, List, TypedDict 


class CityInfo(TypedDict):
    plate: str          # "01" - "81" (static/bg/{plate}.webp eşleşmesi için)
    name: str           # Kullanıcıya gösterilecek resmi ad
    slug: str           # URL / API sorgularında kullanılacak ASCII anahtar
    lat: float          # Enlem
    lon: float          # Boylam
    is_featured: bool   # Ana harita vitrininde pin olarak gösterilecek mi?


CITIES_81: List[CityInfo] = [
    {"plate": "01", "name": "Adana", "slug": "adana", "lat": 37.0000, "lon": 35.3213, "is_featured": True},
    {"plate": "02", "name": "Adıyaman", "slug": "adiyaman", "lat": 37.7648, "lon": 38.2786, "is_featured": False},
    {"plate": "03", "name": "Afyonkarahisar", "slug": "afyonkarahisar", "lat": 38.7507, "lon": 30.5567, "is_featured": False},
    {"plate": "04", "name": "Ağrı", "slug": "agri", "lat": 39.7191, "lon": 43.0503, "is_featured": False},
    {"plate": "05", "name": "Amasya", "slug": "amasya", "lat": 40.6499, "lon": 35.8353, "is_featured": False},
    {"plate": "06", "name": "Ankara", "slug": "ankara", "lat": 39.9334, "lon": 32.8597, "is_featured": True},
    {"plate": "07", "name": "Antalya", "slug": "antalya", "lat": 36.8969, "lon": 30.7133, "is_featured": True},
    {"plate": "08", "name": "Artvin", "slug": "artvin", "lat": 41.1828, "lon": 41.8183, "is_featured": False},
    {"plate": "09", "name": "Aydın", "slug": "aydin", "lat": 37.8560, "lon": 27.8416, "is_featured": False},
    {"plate": "10", "name": "Balıkesir", "slug": "balikesir", "lat": 39.6484, "lon": 27.8826, "is_featured": False},
    {"plate": "11", "name": "Bilecik", "slug": "bilecik", "lat": 40.1501, "lon": 29.9830, "is_featured": False},
    {"plate": "12", "name": "Bingöl", "slug": "bingol", "lat": 38.8854, "lon": 40.4983, "is_featured": False},
    {"plate": "13", "name": "Bitlis", "slug": "bitlis", "lat": 38.4006, "lon": 42.1095, "is_featured": False},
    {"plate": "14", "name": "Bolu", "slug": "bolu", "lat": 40.7350, "lon": 31.6061, "is_featured": False},
    {"plate": "15", "name": "Burdur", "slug": "burdur", "lat": 37.7204, "lon": 30.2908, "is_featured": False},
    {"plate": "16", "name": "Bursa", "slug": "bursa", "lat": 40.1885, "lon": 29.0610, "is_featured": True},
    {"plate": "17", "name": "Çanakkale", "slug": "canakkale", "lat": 40.1553, "lon": 26.4142, "is_featured": False},
    {"plate": "18", "name": "Çankırı", "slug": "cankiri", "lat": 40.6013, "lon": 33.6134, "is_featured": False},
    {"plate": "19", "name": "Çorum", "slug": "corum", "lat": 40.5506, "lon": 34.9556, "is_featured": False},
    {"plate": "20", "name": "Denizli", "slug": "denizli", "lat": 37.7765, "lon": 29.0864, "is_featured": False},
    {"plate": "21", "name": "Diyarbakır", "slug": "diyarbakir", "lat": 37.9144, "lon": 40.2306, "is_featured": True},
    {"plate": "22", "name": "Edirne", "slug": "edirne", "lat": 41.6771, "lon": 26.5557, "is_featured": False},
    {"plate": "23", "name": "Elazığ", "slug": "elazig", "lat": 38.6810, "lon": 39.2264, "is_featured": False},
    {"plate": "24", "name": "Erzincan", "slug": "erzincan", "lat": 39.7500, "lon": 39.5000, "is_featured": False},
    {"plate": "25", "name": "Erzurum", "slug": "erzurum", "lat": 39.9000, "lon": 41.2700, "is_featured": True},
    {"plate": "26", "name": "Eskişehir", "slug": "eskisehir", "lat": 39.7767, "lon": 30.5206, "is_featured": False},
    {"plate": "27", "name": "Gaziantep", "slug": "gaziantep", "lat": 37.0662, "lon": 37.3833, "is_featured": True},
    {"plate": "28", "name": "Giresun", "slug": "giresun", "lat": 40.9128, "lon": 38.3895, "is_featured": False},
    {"plate": "29", "name": "Gümüşhane", "slug": "gumushane", "lat": 40.4603, "lon": 39.4814, "is_featured": False},
    {"plate": "30", "name": "Hakkari", "slug": "hakkari", "lat": 37.5744, "lon": 43.7408, "is_featured": False},
    {"plate": "31", "name": "Hatay", "slug": "hatay", "lat": 36.2023, "lon": 36.1613, "is_featured": False},
    {"plate": "32", "name": "Isparta", "slug": "isparta", "lat": 37.7648, "lon": 30.5566, "is_featured": False},
    {"plate": "33", "name": "Mersin", "slug": "mersin", "lat": 36.8121, "lon": 34.6415, "is_featured": False},
    {"plate": "34", "name": "İstanbul", "slug": "istanbul", "lat": 41.0082, "lon": 28.9784, "is_featured": True},
    {"plate": "35", "name": "İzmir", "slug": "izmir", "lat": 38.4237, "lon": 27.1428, "is_featured": True},
    {"plate": "36", "name": "Kars", "slug": "kars", "lat": 40.6013, "lon": 43.0975, "is_featured": False},
    {"plate": "37", "name": "Kastamonu", "slug": "kastamonu", "lat": 41.3887, "lon": 33.7827, "is_featured": False},
    {"plate": "38", "name": "Kayseri", "slug": "kayseri", "lat": 38.7312, "lon": 35.4787, "is_featured": True},
    {"plate": "39", "name": "Kırklareli", "slug": "kirklareli", "lat": 41.7333, "lon": 27.2167, "is_featured": False},
    {"plate": "40", "name": "Kırşehir", "slug": "kirsehir", "lat": 39.1425, "lon": 34.1709, "is_featured": False},
    {"plate": "41", "name": "Kocaeli", "slug": "kocaeli", "lat": 40.8533, "lon": 29.8815, "is_featured": False},
    {"plate": "42", "name": "Konya", "slug": "konya", "lat": 37.8667, "lon": 32.4833, "is_featured": True},
    {"plate": "43", "name": "Kütahya", "slug": "kutahya", "lat": 39.4167, "lon": 29.9833, "is_featured": False},
    {"plate": "44", "name": "Malatya", "slug": "malatya", "lat": 38.3552, "lon": 38.3095, "is_featured": True},
    {"plate": "45", "name": "Manisa", "slug": "manisa", "lat": 38.6191, "lon": 27.4289, "is_featured": False},
    {"plate": "46", "name": "Kahramanmaraş", "slug": "kahramanmaras", "lat": 37.5858, "lon": 36.9371, "is_featured": False},
    {"plate": "47", "name": "Mardin", "slug": "mardin", "lat": 37.3212, "lon": 40.7245, "is_featured": False},
    {"plate": "48", "name": "Muğla", "slug": "mugla", "lat": 37.2153, "lon": 28.3636, "is_featured": False},
    {"plate": "49", "name": "Muş", "slug": "mus", "lat": 38.7432, "lon": 41.5064, "is_featured": False},
    {"plate": "50", "name": "Nevşehir", "slug": "nevsehir", "lat": 38.6244, "lon": 34.7239, "is_featured": False},
    {"plate": "51", "name": "Niğde", "slug": "nigde", "lat": 37.9667, "lon": 34.6833, "is_featured": False},
    {"plate": "52", "name": "Ordu", "slug": "ordu", "lat": 40.9839, "lon": 37.8764, "is_featured": False},
    {"plate": "53", "name": "Rize", "slug": "rize", "lat": 41.0201, "lon": 40.5234, "is_featured": False},
    {"plate": "54", "name": "Sakarya", "slug": "sakarya", "lat": 40.7569, "lon": 30.3783, "is_featured": False},
    {"plate": "55", "name": "Samsun", "slug": "samsun", "lat": 41.2928, "lon": 36.3313, "is_featured": False},
    {"plate": "56", "name": "Siirt", "slug": "siirt", "lat": 37.9333, "lon": 41.9500, "is_featured": False},
    {"plate": "57", "name": "Sinop", "slug": "sinop", "lat": 42.0231, "lon": 35.1531, "is_featured": False},
    {"plate": "58", "name": "Sivas", "slug": "sivas", "lat": 39.7477, "lon": 37.0179, "is_featured": False},
    {"plate": "59", "name": "Tekirdağ", "slug": "tekirdag", "lat": 40.9833, "lon": 27.5167, "is_featured": False},
    {"plate": "60", "name": "Tokat", "slug": "tokat", "lat": 40.3167, "lon": 36.5500, "is_featured": False},
    {"plate": "61", "name": "Trabzon", "slug": "trabzon", "lat": 41.0027, "lon": 39.7168, "is_featured": True},
    {"plate": "62", "name": "Tunceli", "slug": "tunceli", "lat": 39.1079, "lon": 39.5401, "is_featured": False},
    {"plate": "63", "name": "Şanlıurfa", "slug": "sanliurfa", "lat": 37.1591, "lon": 38.7969, "is_featured": False},
    {"plate": "64", "name": "Uşak", "slug": "usak", "lat": 38.6823, "lon": 29.4082, "is_featured": False},
    {"plate": "65", "name": "Van", "slug": "van", "lat": 38.4891, "lon": 43.4089, "is_featured": False},
    {"plate": "66", "name": "Yozgat", "slug": "yozgat", "lat": 39.8181, "lon": 34.8147, "is_featured": False},
    {"plate": "67", "name": "Zonguldak", "slug": "zonguldak", "lat": 41.4564, "lon": 31.7987, "is_featured": False},
    {"plate": "68", "name": "Aksaray", "slug": "aksaray", "lat": 38.3687, "lon": 34.0370, "is_featured": False},
    {"plate": "69", "name": "Bayburt", "slug": "bayburt", "lat": 40.2552, "lon": 40.2249, "is_featured": False},
    {"plate": "70", "name": "Karaman", "slug": "karaman", "lat": 37.1759, "lon": 33.2287, "is_featured": False},
    {"plate": "71", "name": "Kırıkkale", "slug": "kirikkale", "lat": 39.8468, "lon": 33.5153, "is_featured": False},
    {"plate": "72", "name": "Batman", "slug": "batman", "lat": 37.8812, "lon": 41.1293, "is_featured": False},
    {"plate": "73", "name": "Şırnak", "slug": "sirnak", "lat": 37.5164, "lon": 42.4611, "is_featured": False},
    {"plate": "74", "name": "Bartın", "slug": "bartin", "lat": 41.6344, "lon": 32.3375, "is_featured": False},
    {"plate": "75", "name": "Ardahan", "slug": "ardahan", "lat": 41.1105, "lon": 42.7022, "is_featured": False},
    {"plate": "76", "name": "Iğdır", "slug": "igdir", "lat": 39.9167, "lon": 44.0333, "is_featured": False},
    {"plate": "77", "name": "Yalova", "slug": "yalova", "lat": 40.6500, "lon": 29.2667, "is_featured": False},
    {"plate": "78", "name": "Karabük", "slug": "karabuk", "lat": 41.2061, "lon": 32.6204, "is_featured": False},
    {"plate": "79", "name": "Kilis", "slug": "kilis", "lat": 36.7184, "lon": 37.1212, "is_featured": False},
    {"plate": "80", "name": "Osmaniye", "slug": "osmaniye", "lat": 37.0742, "lon": 36.2478, "is_featured": False},
    {"plate": "81", "name": "Düzce", "slug": "duzce", "lat": 40.8438, "lon": 31.1565, "is_featured": False},
]

CITY_BY_SLUG: Dict[str, CityInfo] = {c["slug"]: c for c in CITIES_81}
CITY_BY_PLATE: Dict[str, CityInfo] = {c["plate"]: c for c in CITIES_81}
FEATURED_CITIES: List[CityInfo] = [c for c in CITIES_81 if c["is_featured"]]


if __name__ == "__main__":
    print(f"Toplam il sayısı: {len(CITIES_81)}")
    print(f"Haritada öne çıkarılan il sayısı: {len(FEATURED_CITIES)}") 

