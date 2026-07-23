/**
 * Main Client Logic for SweetArt Catalog - Updated with keepalive support
 */

const CONFIG = {
  TG_USERNAME: "Kakpomenyatimya",
  DEFAULT_PLACEHOLDER:
    "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=600&q=80",
};

/**
 * Экранирует опасные символы для предотвращения Stored/Reflected XSS в HTML-контексте
 */
function escapeHTML(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

/**
 * Валидатор URL для защиты от JS-инъекций через URI схемы (javascript:, data: и т.д.)
 */
function sanitizeUrl(url) {
  if (!url) return CONFIG.DEFAULT_PLACEHOLDER;
  const sanitized = String(url).trim();
  if (
    sanitized.startsWith("http://") ||
    sanitized.startsWith("https://") ||
    sanitized.startsWith("/")
  ) {
    return escapeHTML(sanitized);
  }
  return CONFIG.DEFAULT_PLACEHOLDER;
}

/**
 * Единая обертка для сетевых запросов
 */
async function apiRequest(url, options = {}) {
  try {
    const res = await fetch(url, options);
    if (!res.ok) {
      let errorMsg = `Ошибка HTTP: ${res.status}`;
      try {
        const errorData = await res.json();
        if (errorData?.detail) {
          errorMsg =
            typeof errorData.detail === "string"
              ? errorData.detail
              : JSON.stringify(errorData.detail);
        }
      } catch (_) {}
      throw new Error(errorMsg);
    }
    if (res.status === 204) return null;
    return await res.json();
  } catch (err) {
    console.error(
      `[API Error] ${options.method || "GET"} ${url}:`,
      err.message,
    );
    throw err;
  }
}

async function loadProducts() {
  const container = document.getElementById("catalogGrid");
  const cat = document.getElementById("catFilter")?.value;
  const price = document.getElementById("priceFilter")?.value;
  const weight = document.getElementById("weightFilter")?.value;

  const url = new URL("/api/products", window.location.origin);
  if (cat && cat !== "Все") url.searchParams.append("category", cat);
  if (price) url.searchParams.append("max_price", price);
  if (weight) url.searchParams.append("max_weight", weight);

  try {
    const data = await apiRequest(url.toString());
    renderCatalog(data);
  } catch (e) {
    if (container) {
      container.innerHTML = `
        <p style="grid-column: 1/-1; text-align: center; color: var(--danger, #d63031); padding: 3rem 0;">
          Не удалось загрузить каталог. Попробуйте обновить страницу.
        </p>
      `;
    }
  }
}

function renderCatalog(items) {
  const container = document.getElementById("catalogGrid");
  if (!container) return;

  container.innerHTML = "";

  if (!items || items.length === 0) {
    container.innerHTML = `
      <p style="grid-column: 1/-1; text-align: center; color: var(--muted); padding: 3rem 0;">
        По Вашему запросу ничего не найдено
      </p>
    `;
    return;
  }

  const fragment = document.createDocumentFragment();

  items.forEach((p) => {
    const img = sanitizeUrl(p.image_url);
    const title = escapeHTML(p.title);
    const category = escapeHTML(p.category);
    const filling = escapeHTML(p.filling);
    const description = escapeHTML(p.description || "");
    const price = Number(p.price) || 0;
    const weight = Number(p.weight_g) || 0;

    const orderText = `Здравствуйте! Хочу заказать: "${p.title}" (${weight}г, ${price}₽).`;
    const tgLink = `https://t.me/${CONFIG.TG_USERNAME}?text=${encodeURIComponent(orderText)}`;

    const card = document.createElement("div");
    card.className = "product-card";
    card.innerHTML = `
      <img src="${img}" alt="${title}" class="card-img" onerror="this.src='${CONFIG.DEFAULT_PLACEHOLDER}'">
      <div class="card-content">
        <span class="card-tag">${category}</span>
        <h3 style="font-size: 1.2rem; margin-bottom: 0.5rem;">${title}</h3>
        <p style="font-size: 0.9rem; color: var(--muted); margin-bottom: 0.5rem;"><strong>Начинка:</strong> ${filling}</p>
        <p style="font-size: 0.85rem; color: var(--muted);">${description}</p>
        <div class="card-price">${price} ₽ <span style="font-size:0.85rem; font-weight:normal; color:var(--muted);">/ ${weight}г</span></div>
        <a href="${tgLink}" 
            target="_blank" 
            rel="noopener noreferrer"
            class="btn order-btn" 
            data-title="${title}" 
            data-price="${price}"
            style="margin-top:auto; width:100%;">Заказать в Telegram</a>
      </div>
    `;

    fragment.appendChild(card);
  });

  container.appendChild(fragment);
}

async function logOrder(title, price) {
  try {
    await apiRequest("/api/orders", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        details: `Заказ через сайт: ${title}`,
        total_price: Number(price) || 0,
      }),
      keepalive: true,
    });
  } catch (e) {
    console.warn("Не удалось зарегистрировать заказ на бэкенде:", e.message);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const filterBtn = document.getElementById("filterBtn");
  if (filterBtn) filterBtn.addEventListener("click", loadProducts);

  const catalogGrid = document.getElementById("catalogGrid");
  if (catalogGrid) {
    catalogGrid.addEventListener("click", (e) => {
      const target = e.target.closest(".order-btn");
      if (target) {
        const title = target.getAttribute("data-title");
        const price = target.getAttribute("data-price");
        logOrder(title, price);
      }
    });
  }

  loadProducts();
});
