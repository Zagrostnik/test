/**
 * Admin Panel Management Script
 */

const ADMIN_CONFIG = {
  DEFAULT_PLACEHOLDER:
    "https://images.unsplash.com/photo-1578985545062-69928b1d9587?w=600&q=80",
};

/**
 * Экранирование спецсимволов HTML для защиты от XSS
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
 * Валидатор URL для защиты от JS-инъекций (javascript:, data: и т.д.)
 */
function sanitizeUrl(url) {
  if (!url) return "";
  const sanitized = String(url).trim();
  if (
    sanitized.startsWith("http://") ||
    sanitized.startsWith("https://") ||
    sanitized.startsWith("/")
  ) {
    return escapeHTML(sanitized);
  }
  return "";
}

/**
 * Обертка для запросов к API с обработкой HTTP/сетевых ошибок
 */
async function apiRequest(url, options = {}) {
  try {
    const res = await fetch(url, options);

    if (res.status === 401) {
      window.location.href = "/login";
      throw new Error("Сессия истекла. Необходима авторизация.");
    }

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
      } catch (_) {
        // Ответ не является JSON
      }
      throw new Error(errorMsg);
    }

    if (res.status === 204) return null;
    return await res.json();
  } catch (err) {
    console.error(
      `[Admin API Error] ${options.method || "GET"} ${url}:`,
      err.message,
    );
    throw err;
  }
}

/**
 * Загрузка и рендеринг таблицы товаров
 */
async function loadAdminProducts() {
  const tbody = document.getElementById("adminTable");
  if (!tbody) return;

  try {
    const data = await apiRequest("/api/admin/products");
    renderAdminTable(data, tbody);
  } catch (e) {
    tbody.innerHTML = `
      <tr>
        <td colspan="6" style="text-align: center; color: var(--danger, #e74c3c); padding: 1.5rem;">
          ${escapeHTML(e.message || "Ошибка загрузки списка товаров")}
        </td>
      </tr>
    `;
  }
}

/**
 * Безопасный рендеринг таблицы товаров
 */
function renderAdminTable(products, tbody) {
  tbody.innerHTML = "";

  if (!products || products.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="6" style="text-align: center; color: var(--muted); padding: 1.5rem;">
          Список товаров пуст
        </td>
      </tr>
    `;
    return;
  }

  const fragment = document.createDocumentFragment();

  products.forEach((p) => {
    const tr = document.createElement("tr");
    tr.dataset.id = p.id;

    const safeImgUrl = sanitizeUrl(p.image_url);
    const imgTag = safeImgUrl
      ? `<img src="${safeImgUrl}" class="table-img" alt="${escapeHTML(p.title)}" onerror="this.src='${ADMIN_CONFIG.DEFAULT_PLACEHOLDER}'">`
      : `<div class="table-img" style="display:flex;align-items:center;justify-content:center;font-size:10px;color:#aaa;">Нет фото</div>`;

    tr.innerHTML = `
      <td>${imgTag}</td>
      <td><strong>${escapeHTML(p.title)}</strong></td>
      <td><span class="card-tag">${escapeHTML(p.category)}</span></td>
      <td>${Number(p.weight_g) || 0} г</td>
      <td>${Number(p.price) || 0} ₽</td>
      <td>
        <button type="button" 
                class="btn btn-danger delete-btn" 
                data-id="${p.id}" 
                style="padding:0.4rem 0.8rem; font-size:0.85rem;">
          Удалить
        </button>
      </td>
    `;

    fragment.appendChild(tr);
  });

  tbody.appendChild(fragment);
}

/**
 * Обработка формы создания товара
 */
function initAdminForm() {
  const addForm = document.getElementById("addForm");
  if (!addForm) return;

  addForm.addEventListener("submit", async (e) => {
    e.preventDefault();

    const submitBtn = addForm.querySelector('button[type="submit"]');
    const formData = new FormData(addForm);

    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.dataset.originalText = submitBtn.textContent;
      submitBtn.textContent = "Сохранение...";
    }

    try {
      await apiRequest("/api/admin/products", {
        method: "POST",
        body: formData,
      });

      addForm.reset();
      await loadAdminProducts();
      alert("Товар успешно добавлен!");
    } catch (err) {
      alert(`Не удалось сохранить товар: ${err.message}`);
    } finally {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = submitBtn.dataset.originalText || "Сохранить";
      }
    }
  });
}

/**
 * Удаление товара по ID
 */
async function handleDeleteProduct(id) {
  if (!confirm("Вы уверены, что хотите удалить этот товар?")) return;

  try {
    await apiRequest(`/api/admin/products/${id}`, {
      method: "DELETE",
    });
    await loadAdminProducts();
  } catch (err) {
    alert(`Ошибка при удалении товара: ${err.message}`);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  initAdminForm();
  loadAdminProducts();

  // Делегирование событий клика для таблицы (оптимизация памяти)
  const tbody = document.getElementById("adminTable");
  if (tbody) {
    tbody.addEventListener("click", (e) => {
      const deleteBtn = e.target.closest(".delete-btn");
      if (deleteBtn) {
        const productId = deleteBtn.getAttribute("data-id");
        if (productId) {
          handleDeleteProduct(productId);
        }
      }
    });
  }
});
