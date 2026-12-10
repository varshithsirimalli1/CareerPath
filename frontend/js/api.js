/**
 * Centralized API Client for CareerPath AI.
 *
 * Uses window.APP_CONFIG.API_BASE_URL, sends HttpOnly session cookies via credentials: "include",
 * attaches X-CSRF-Token for state-changing requests, and maintains a short-lived sessionStorage
 * render cache (cleared on logout/401/mutations) while Neon PostgreSQL remains the source of truth.
 */

const CSRF_STORAGE_KEY = "careerpath_csrf_token";
const WORKSPACE_CACHE_KEY = "careerpath_workspace_cache_v1";
const CAREERS_CACHE_KEY = "careerpath_careers_cache_v1";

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

export function getCachedWorkspace() {
  try {
    const raw = sessionStorage.getItem(WORKSPACE_CACHE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setCachedWorkspace(workspaceData) {
  try {
    if (workspaceData && workspaceData.user) {
      sessionStorage.setItem(WORKSPACE_CACHE_KEY, JSON.stringify(workspaceData));
    }
  } catch {
    // Ignore sessionStorage quota issues
  }
}

export function clearWorkspaceCache() {
  sessionStorage.removeItem(WORKSPACE_CACHE_KEY);
}

export function getCachedCareers() {
  try {
    const raw = sessionStorage.getItem(CAREERS_CACHE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export async function fetchCareersCached() {
  const cached = getCachedCareers();
  if (Array.isArray(cached) && cached.length > 0) {
    return cached;
  }
  const fresh = await apiRequest("/api/careers");
  try {
    if (Array.isArray(fresh) && fresh.length > 0) {
      sessionStorage.setItem(CAREERS_CACHE_KEY, JSON.stringify(fresh));
    }
  } catch {
    // Ignore storage quota issues
  }
  return fresh;
}

export function getApiBaseUrl() {
  return window.APP_CONFIG?.API_BASE_URL ?? "http://localhost:8000";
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
      clearWorkspaceCache();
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

  if (
    ["POST", "PUT", "PATCH", "DELETE"].includes(upperMethod) &&
    !path.startsWith("/api/ai/chat") &&
    !path.startsWith("/api/ai/compare")
  ) {
    clearWorkspaceCache();
  }

  return data;
}
