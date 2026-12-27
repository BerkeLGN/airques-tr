const TURKEY_CENTER = [39.0, 35.3];
const DEFAULT_ZOOM = 6;

const map = L.map("map", {
  center: TURKEY_CENTER,
  zoom: DEFAULT_ZOOM,
  minZoom: 5,
  maxZoom: 12,
  maxBounds: [
    [34.0, 24.0],
    [43.5, 46.5],
  ],
  maxBoundsViscosity: 0.85,
  zoomControl: false,
});

L.control.zoom({ position: "bottomright" }).addTo(map);

// API anahtarı gerektirmeyen, il sınırları ve isimlerini gösteren OpenStreetMap katmanı
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap",
  maxZoom: 18,
}).addTo(map);

const searchInput = document.getElementById("city-search");
const searchResults = document.getElementById("search-results");
const detailCard = document.getElementById("detail-card");

let allCities = [];
const markersBySlug = new Map();
const forecastCache = new Map();
let activeSlug = null;

function normalizeText(value) {
  return String(value || "")
    .toLocaleLowerCase("tr-TR")
    .replace(/ı/g, "i")
    .replace(/İ/g, "i")
    .replace(/ğ/g, "g")
    .replace(/ü/g, "u")
    .replace(/ş/g, "s")
    .replace(/ö/g, "o")
    .replace(/ç/g, "c")
    .trim();
}

function createPinIcon(color, isActive = false, isLoading = false) {
  const classes = ["aqi-pin"];
  if (isLoading) classes.push("aqi-pin-loading");
  if (isActive) classes.push("active");

  const styleAttr = isLoading ? "" : `style="background:${color}"`;

  return L.divIcon({
    className: "aqi-pin-wrapper",
    html: `<div class="${classes.join(" ")}" ${styleAttr}></div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });
}

function formatDateTR(isoDate) {
  if (!isoDate) return "-";
  const [year, month, day] = isoDate.split("-");
  if (!year || !month || !day) return isoDate;
  return `${day}.${month}.${year}`;
}

function setActiveMarker(slug) {
  if (activeSlug && markersBySlug.has(activeSlug)) {
    const prev = markersBySlug.get(activeSlug);
    prev.marker.setIcon(createPinIcon(prev.color, false, !prev.color));
  }

  activeSlug = slug;

  if (slug && markersBySlug.has(slug)) {
    const current = markersBySlug.get(slug);
    current.marker.setIcon(createPinIcon(current.color, true, !current.color));
  }
}

function renderLoadingCard(city) {
  detailCard.innerHTML = `
    <div class="card-hero">
      <img
        src="/static/bg/${city.slug}.png"
        alt="${city.name}"
        onerror="this.style.display='none'"
      />
      <button class="card-close" type="button" aria-label="Kapat" onclick="closeDetailCard()">×</button>
      <div class="card-hero-info">
        <div>
          <div class="city-heading">${city.name}</div>
        </div>
      </div>
    </div>
    <div class="card-state">
      <div class="spinner"></div>
      <p>Bugünün verileri ve yarın için tahmin yükleniyor</p> 
    </div>
  `;
  detailCard.classList.add("open");
}

function renderErrorCard(city, message) {
  detailCard.innerHTML = `
    <div class="card-hero">
      <img
        src="/static/bg/${city.slug}.png"
        alt="${city.name}"
        onerror="this.style.display='none'"
      />
      <button class="card-close" type="button" aria-label="Kapat" onclick="closeDetailCard()">×</button>
      <div class="card-hero-info">
        <div>
          <div class="city-heading">${city.name}</div>
        </div>
      </div>
    </div>
    <div class="card-state">
      <p>${message}</p>
    </div>
  `;
  detailCard.classList.add("open");
}

function renderDetailCard(data) {
  const { city, predicted_pollutants, current_conditions } = data;
  const imgSrc = `/static/bg/${city.slug}.png`;

  detailCard.innerHTML = `
    <div class="card-hero">
      <img
        src="${imgSrc}"
        alt="${city.name}"
        onerror="this.style.display='none'"
      />
      <button class="card-close" type="button" aria-label="Kapat" onclick="closeDetailCard()">×</button>
      <div class="card-hero-info">
        <div>
          <div class="city-heading">${city.name}</div>
        </div>
        <span class="aqi-badge" style="background:${data.aqi_color}">
          ${data.aqi_category} (${data.european_aqi}/6)
        </span>
      </div>
    </div>

    <div class="card-body">
      <div>
        <div class="section-label">
          <span>Yarının Hava Kalitesi Tahmini</span>
          <span>µg/m³</span>
        </div>
        <div class="pollutant-grid">
          <div class="metric-box">
            <div class="metric-name">PM2.5</div>
            <div class="metric-value">${predicted_pollutants.pm2_5}</div>
            <div class="metric-unit">µg/m³</div>
          </div>
          <div class="metric-box">
            <div class="metric-name">PM10</div>
            <div class="metric-value">${predicted_pollutants.pm10}</div>
            <div class="metric-unit">µg/m³</div>
          </div>
          <div class="metric-box">
            <div class="metric-name">NO₂</div>
            <div class="metric-value">${predicted_pollutants.no2}</div>
            <div class="metric-unit">µg/m³</div>
          </div>
        </div>
      </div>

      <div class="advice-box" style="border-left-color:${data.aqi_color}">
        ${data.health_advice}
      </div>

      <div>
        <div class="section-label">
            <span>Güncel Hava Durumu</span>
          <span>${formatDateTR(current_conditions.date)}</span>
        </div>
        <div class="weather-grid">
          <div class="weather-item">
            <span>Sıcaklık</span>
            <strong>${current_conditions.temperature_c ?? "-"} °C</strong>
          </div>
          <div class="weather-item">
            <span>Nem</span>
            <strong>%${current_conditions.humidity_pct ?? "-"}</strong>
          </div>
          <div class="weather-item">
            <span>Rüzgar</span>
            <strong>${current_conditions.wind_speed_kmh ?? "-"} km/s</strong>
          </div>
          <div class="weather-item">
            <span>Basınç</span>
            <strong>${current_conditions.pressure_hpa ?? "-"} hPa</strong>
          </div>
        </div>
      </div>
    </div>
  `;

  detailCard.classList.add("open");
}

window.closeDetailCard = function closeDetailCard() {
  detailCard.classList.remove("open");
  setActiveMarker(null);
};

async function fetchForecast(slug) {
  const response = await fetch(`/api/forecast/${encodeURIComponent(slug)}`);
  if (!response.ok) {
    const err = await response.json().catch(() => ({}));
    throw new Error(err.detail || "Tahmin verisi alınamadı.");
  }
  const data = await response.json();
  forecastCache.set(slug, data);
  return data;
}

async function selectCity(city) {
  searchResults.classList.remove("open");
  searchInput.value = city.name;

  setActiveMarker(city.slug);
  map.flyTo([city.lat, city.lon], Math.max(map.getZoom(), 7), {
    duration: 0.65,
  });

  if (forecastCache.has(city.slug)) {
    renderDetailCard(forecastCache.get(city.slug));
    return;
  }

  renderLoadingCard(city);
  try {
    const data = await fetchForecast(city.slug);
    updateMarkerVisual(city.slug, data);
    if (activeSlug === city.slug) {
      renderDetailCard(data);
    }
  } catch (err) {
    if (activeSlug === city.slug) {
      renderErrorCard(city, err.message);
    }
  }
}

function updateMarkerVisual(slug, data) {
  if (!markersBySlug.has(slug)) return;
  const entry = markersBySlug.get(slug);
  entry.color = data.aqi_color;
  entry.marker.setIcon(createPinIcon(data.aqi_color, activeSlug === slug, false));
  entry.marker.setTooltipContent(
    `${data.city.name} · ${data.aqi_category} (PM2.5: ${data.predicted_pollutants.pm2_5})`
  );
}

function addFeaturedMarkers(cities) {
  const featured = cities.filter((c) => c.is_featured);

  featured.forEach((city) => {
    const marker = L.marker([city.lat, city.lon], {
      icon: createPinIcon("#94a3b8", false, true),
    }).addTo(map);

    marker.bindTooltip(`${city.name} · Yükleniyor`, {
      direction: "top",
      offset: [0, -12],
      className: "city-tooltip",
    });

    marker.on("click", () => selectCity(city));
    markersBySlug.set(city.slug, { marker, color: null });
  });

  featured.forEach(async (city) => {
    try {
      const data = await fetchForecast(city.slug);
      updateMarkerVisual(city.slug, data);
    } catch {
      const entry = markersBySlug.get(city.slug);
      if (entry) {
        entry.marker.setTooltipContent(`${city.name} · Veri alınamadı.`);
      }
    }
  });
}

function renderSearchDropdown(query) {
  const q = normalizeText(query);
  if (!q) {
    searchResults.classList.remove("open");
    searchResults.innerHTML = "";
    return;
  }

  const matches = allCities
    .filter(
      (c) =>
        normalizeText(c.name).includes(q) ||
        normalizeText(c.slug).includes(q)
    )
    .slice(0, 12);

  if (matches.length === 0) {
    searchResults.innerHTML = `<div class="search-empty">Eşleşen il bulunamadı.</div>`;
    searchResults.classList.add("open");
    return;
  }

  searchResults.innerHTML = matches
    .map(
      (city) => `
        <div class="search-item" data-slug="${city.slug}">
          <div class="search-item-left">
            <img
              class="search-thumb"
              src="/static/bg/${city.slug}.png"
              alt="${city.name}"
              onerror="this.style.visibility='hidden'"
            />
            <span>${city.name}</span>
          </div>
        </div>
      `
    )
    .join("");

  searchResults.querySelectorAll(".search-item").forEach((el) => {
    el.addEventListener("click", () => {
      const slug = el.getAttribute("data-slug");
      const city = allCities.find((c) => c.slug === slug);
      if (city) selectCity(city);
    });
  });

  searchResults.classList.add("open");
}

searchInput.addEventListener("input", (e) => renderSearchDropdown(e.target.value));
searchInput.addEventListener("focus", (e) => {
  if (e.target.value.trim()) renderSearchDropdown(e.target.value);
});

searchInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    const firstItem = searchResults.querySelector(".search-item");
    if (firstItem) firstItem.click();
  } else if (e.key === "Escape") {
    searchResults.classList.remove("open");
  }
});

document.addEventListener("click", (e) => {
  if (!e.target.closest(".search-wrapper")) {
    searchResults.classList.remove("open");
  }
});

async function init() {
  try {
    const res = await fetch("/api/cities");
    if (!res.ok) throw new Error("Şehir listesi alınamadı.");
    allCities = await res.json();
    addFeaturedMarkers(allCities);
  } catch (err) {
    console.error("Başlatma Hatası:", err); 
  }
}

init();