/**
 * Centralized API Client for CareerPath AI.
 *
 * Uses window.APP_CONFIG.API_BASE_URL, sends HttpOnly session cookies via credentials: "include",
 * and attaches the non-secret CSRF token in X-CSRF-Token for state-changing requests.
 */

const CSRF_STORAGE_KEY = "careerpath_csrf_token";
let inMemoryCsrfToken = sessionStorage.getItem(CSRF_STORAGE_KEY) || "";

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

export function setCsrfToken(token) {
  inMemoryCsrfToken = token || "";
  if (inMemoryCsrfToken) {
    sessionStorage.setItem(CSRF_STORAGE_KEY, inMemoryCsrfToken);
  } else {
    sessionStorage.removeItem(CSRF_STORAGE_KEY);
  }
}

export function getApiBaseUrl() {
  return window.APP_CONFIG?.API_BASE_URL || "http://localhost:8000";
}

export async function apiRequest(
  path,
  { method = "GET", body = null, redirectOn401 = false } = {}
) {
  const url = `${getApiBaseUrl()}${path}`;
  const headers = {
    Accept: "application/json",
  };

  if (body !== null) {
    headers["Content-Type"] = "application/json";
  }

  const upperMethod = method.toUpperCase();
  if (["POST", "PUT", "PATCH", "DELETE"].includes(upperMethod) && inMemoryCsrfToken) {
    headers["X-CSRF-Token"] = inMemoryCsrfToken;
  }

  let response;
  try {
    response = await fetch(url, {
      method: upperMethod,
      headers,
      credentials: "include",
      body: body !== null ? JSON.stringify(body) : undefined,
    });
  } catch (networkErr) {
    throw new ApiError(
      "Unable to reach the CareerPath AI server. Please check your connection or backend URL.",
      0,
      null
    );
  }

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      data = await response.json();
    } catch {
      throw new ApiError("Received invalid JSON response from server.", response.status);
    }
  }

  if (!response.ok) {
    if (response.status === 401 && redirectOn401) {
      setCsrfToken("");
      window.location.href = "/auth.html";
      throw new ApiError("Session expired. Redirecting to login...", 401, data);
    }
    const detail =
      data?.detail ||
      data?.message ||
      `Request failed with status ${response.status}.`;
    throw new ApiError(detail, response.status, data);
  }

  if (data && typeof data === "object" && typeof data.csrf_token === "string") {
    setCsrfToken(data.csrf_token);
  }

  return data;
}
