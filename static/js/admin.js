const TOKEN_KEY = "aircast_admin_token";

const loginView = document.getElementById("login-view");
const dashboardView = document.getElementById("dashboard-view");
const loginForm = document.getElementById("login-form");
const loginBtn = document.getElementById("login-btn");
const loginError = document.getElementById("login-error");
const refreshBtn = document.getElementById("refresh-btn");
const clearCacheBtn = document.getElementById("clear-cache-btn");
const logoutBtn = document.getElementById("logout-btn");
const toastEl = document.getElementById("toast");

let toastTimer = null;

function getToken() {
  return sessionStorage.getItem(TOKEN_KEY);
}

function setToken(token) {
  sessionStorage.setItem(TOKEN_KEY, token);
}

function clearToken() {
  sessionStorage.removeItem(TOKEN_KEY);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showToast(message, isError = false) {
  toastEl.textContent = message;
  toastEl.classList.toggle("error", isError);
  toastEl.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    toastEl.classList.add("hidden");
  }, 3200);
}

function showLogin(errorMsg = "") {
  dashboardView.classList.add("hidden");
  loginView.classList.remove("hidden");
  if (errorMsg) {
    loginError.textContent = errorMsg;
    loginError.classList.remove("hidden");
  } else {
    loginError.classList.add("hidden");
  }
}

function showDashboard() {
  loginView.classList.add("hidden");
  dashboardView.classList.remove("hidden");
}

function formatDateTime(iso) {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("tr-TR", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

async function authFetch(url, options = {}) {
  const token = getToken();
  if (!token) {
    clearToken();
    showLogin();
    throw new Error("Oturum bulunamadı.");
  }

  const headers = {
    ...(options.headers || {}),
    Authorization: `Bearer ${token}`,
  };

  const response = await fetch(url, { ...options, headers });

  if (response.status === 401) {
    clearToken();
    showLogin("Oturum süreniz doldu. Lütfen tekrar giriş yapın.");
    throw new Error("Yetkisiz erişim.");
  }

  return response;
}

function renderTopCities(topCities) {
  const container = document.getElementById("top-cities-list");
  if (!topCities || topCities.length === 0) {
    container.innerHTML = `<div class="empty-state">Henüz tahmin kaydı yok.</div>`;
    return;
  }

  const maxCount = Math.max(...topCities.map((c) => c.request_count), 1);

  container.innerHTML = topCities
    .map((city) => {
      const pct = Math.max(8, Math.round((city.request_count / maxCount) * 100));
      return `
        <div class="top-row">
          <span class="top-row-name">${escapeHtml(city.name)}</span>
          <div class="top-bar-bg">
            <div class="top-bar-fill" style="width:${pct}%"></div>
          </div>
          <span class="top-count">${escapeHtml(city.request_count)}</span>
        </div>
      `;
    })
    .join("");
}

function renderRecentLogs(logs) {
  const tbody = document.getElementById("recent-logs-body");
  if (!logs || logs.length === 0) {
    tbody.innerHTML = `<tr><td colspan="8" class="empty-cell">Henüz tahmin kaydı yok.</td></tr>`;
    return;
  }

  tbody.innerHTML = logs
    .map(
      (item) => `
        <tr>
          <td>#${escapeHtml(item.city_id)}</td>
          <td>${escapeHtml(item.target_date)}</td>
          <td>${escapeHtml(item.pred_pm2_5)}</td>
          <td>${escapeHtml(item.pred_pm10)}</td>
          <td>${escapeHtml(item.pred_no2)}</td>
          <td><span class="pill">${escapeHtml(item.aqi_category)} (${escapeHtml(item.european_aqi)}/6)</span></td>
          <td>
            <span class="pill ${item.cache_hit ? "pill-hit" : "pill-miss"}">
              ${item.cache_hit ? "Önbellek" : "Canlı API"}
            </span>
          </td>
          <td>${escapeHtml(formatDateTime(item.created_at))}</td>
        </tr>
      `
    )
    .join("");
}

function formatMetricValue(val) {
  if (typeof val === "number") {
    return Number.isInteger(val) ? String(val) : val.toFixed(3);
  }
  return escapeHtml(val);
}

function renderNestedMetrics(obj) {
  if (!obj || typeof obj !== "object") return "";

  return Object.entries(obj)
    .map(([key, value]) => {
      if (value && typeof value === "object" && !Array.isArray(value)) {
        return `
          <div class="metric-subgroup">
            <div class="metric-subtitle">${escapeHtml(key)}</div>
            ${renderNestedMetrics(value)}
          </div>
        `;
      }
      return `
        <div class="metric-mini-line">
          <span>${escapeHtml(key)}</span>
          <strong>${formatMetricValue(value)}</strong>
        </div>
      `;
    })
    .join("");
}

function renderModelMetrics(data) {
  document.getElementById("kpi-model-version").textContent = data.version || "—";
  document.getElementById("model-trained-at").textContent = formatDateTime(data.trained_at);

  const container = document.getElementById("model-summary");
  const modelEntries = Object.entries(data.models || {});

  const cardsHtml = modelEntries
    .map(
      ([name, m]) => `
        <div class="metric-mini">
          <div class="metric-mini-title">${escapeHtml(name)}</div>
          ${renderNestedMetrics(m)}
        </div>
      `
    )
    .join("");

  container.innerHTML = `
    <div class="model-meta-row">
      <span class="meta-chip">Satır: <strong>${escapeHtml(data.total_rows)}</strong></span>
      <span class="meta-chip">Özellik: <strong>${escapeHtml(data.feature_count)}</strong></span>
    </div>
    <div class="metrics-grid">${cardsHtml}</div>
  `;
}

async function loadDashboardData() {
  try {
    const [statsRes, metricsRes] = await Promise.all([
      authFetch("/api/admin/stats"),
      authFetch("/api/admin/metrics"),
    ]);

    if (statsRes.ok) {
      const stats = await statsRes.json();
      document.getElementById("kpi-cities").textContent = stats.total_cities;
      document.getElementById("kpi-predictions").textContent = stats.total_predictions;
      document.getElementById("kpi-hit-rate").textContent = `%${stats.cache_hit_rate_pct}`;
      renderTopCities(stats.top_cities);
      renderRecentLogs(stats.recent_predictions);
    }

    if (metricsRes.ok) {
      const metrics = await metricsRes.json();
      renderModelMetrics(metrics);
    } else if (metricsRes.status === 404) {
      document.getElementById("model-summary").innerHTML =
        `<div class="empty-state">model_metrics.json dosyası bulunamadı.</div>`;
    }
  } catch (err) {
    console.error("Panel yükleme hatası:", err);
  }
}

loginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  loginError.classList.add("hidden");
  loginBtn.disabled = true;
  loginBtn.textContent = "Doğrulanıyor...";

  const username = document.getElementById("username").value.trim();
  const password = document.getElementById("password").value;

  try {
    const response = await fetch("/api/admin/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || "Kullanıcı adı veya şifre hatalı.");
    }

    const data = await response.json();
    setToken(data.access_token);
    document.getElementById("password").value = "";
    showDashboard();
    await loadDashboardData();
  } catch (err) {
    loginError.textContent = err.message;
    loginError.classList.remove("hidden");
  } finally {
    loginBtn.disabled = false;
    loginBtn.textContent = "Giriş Yap";
  }
});

refreshBtn.addEventListener("click", async () => {
  await loadDashboardData();
  showToast("Veriler güncellendi.");
});

clearCacheBtn.addEventListener("click", async () => {
  clearCacheBtn.disabled = true;
  try {
    const res = await authFetch("/api/admin/cache/clear", { method: "POST" });
    if (!res.ok) throw new Error("Önbellek temizlenemedi.");
    const data = await res.json();
    showToast(`Önbellek temizlendi (${data.removed_entries} kayıt silindi).`);
    await loadDashboardData();
  } catch (err) {
    showToast(err.message, true);
  } finally {
    clearCacheBtn.disabled = false;
  }
});

logoutBtn.addEventListener("click", () => {
  clearToken();
  showLogin();
});

const passwordInput = document.getElementById("password");
const togglePasswordBtn = document.getElementById("toggle-password");

if (togglePasswordBtn && passwordInput) {
  const eyeIcon = togglePasswordBtn.querySelector(".icon-eye");
  const eyeOffIcon = togglePasswordBtn.querySelector(".icon-eye-off");

  togglePasswordBtn.addEventListener("click", () => {
    const isHidden = passwordInput.type === "password";
    passwordInput.type = isHidden ? "text" : "password";
    eyeIcon.classList.toggle("hidden", isHidden);
    eyeOffIcon.classList.toggle("hidden", !isHidden);
    const label = isHidden ? "Şifreyi gizle" : "Şifreyi göster";
    togglePasswordBtn.setAttribute("aria-label", label);
    togglePasswordBtn.setAttribute("title", label);
  });
}

(async function initAdmin() {
  if (getToken()) {
    showDashboard();
    await loadDashboardData();
  } else {
    showLogin();
  }
})();