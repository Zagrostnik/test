/**
 * Экранирует опасные символы для предотвращения Stored/Reflected XSS.
 * @param {string|number} str
 * @returns {string}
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
 * Обертка над fetch с единой обработкой сетевых и HTTP ошибок.
 * @param {string} url
 * @param {RequestInit} options
 * @returns {Promise<any>}
 */
async function apiRequest(url, options = {}) {
  try {
    const response = await fetch(url, options);

    if (!response.ok) {
      let errorMessage = `Ошибка HTTP: ${response.status} ${response.statusText}`;

      try {
        const errorData = await response.json();
        if (errorData && errorData.detail) {
          errorMessage =
            typeof errorData.detail === "string"
              ? errorData.detail
              : JSON.stringify(errorData.detail);
        }
      } catch (_) {
        // Если ответ не JSON, оставляем базовое сообщение
      }

      throw new Error(errorMessage);
    }

    // Если ответ 204 No Content
    if (response.status === 204) return null;

    return await response.json();
  } catch (error) {
    console.error(
      `[API Error] ${options.method || "GET"} ${url}:`,
      error.message,
    );

    // Фоллбек для сетевых сбоев (нет связи, CORS, сервер упал)
    const isNetworkError =
      error.name === "TypeError" && error.message === "Failed to fetch";
    const userMessage = isNetworkError
      ? "Ошибка соединения с сервером. Проверьте подключение к сети."
      : error.message;

    showToast(userMessage, "error");
    throw error; // Пробрасываем дальше, если вызывающий код хочет остановить выполнение
  }
}

/**
 * Базовый тост/алерт для пользователя
 */
function showToast(message, type = "error") {
  // Используем стандартный alert или кастомный нотификатор, если он есть в DOM
  alert(message);
}
