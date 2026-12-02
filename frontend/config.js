/**
 * Centralized Frontend Configuration for CareerPath AI.
 *
 * DEPLOYMENT INSTRUCTIONS:
 * When deploying the frontend to Vercel (Project 1) and the backend to Vercel (Project 2),
 * update `PRODUCTION_API_BASE_URL` below to your deployed Backend Vercel URL
 * (for example: "https://careerpath-ai-backend.vercel.app"), without a trailing slash.
 *
 * You may also override it at runtime via <meta name="api-base-url" content="..."> in HTML
 * or by editing this single file.
 */
(function initAppConfig() {
  // Empty string uses same-origin `/api/*` proxied by frontend/vercel.json so HttpOnly
  // session cookies are first-party and never blocked by Chrome third-party cookie rules.
  const PRODUCTION_API_BASE_URL = "";
  const LOCAL_API_BASE_URL = "http://localhost:8000";

  const metaOverride = document
    .querySelector('meta[name="api-base-url"]')
    ?.getAttribute("content")
    ?.trim();

  const hostname = window.location.hostname;
  const isLocal =
    hostname === "localhost" ||
    hostname === "127.0.0.1" ||
    hostname === "";

  const resolvedBaseUrl =
    metaOverride ||
    (isLocal ? LOCAL_API_BASE_URL : PRODUCTION_API_BASE_URL);

  window.APP_CONFIG = Object.freeze({
    API_BASE_URL: resolvedBaseUrl.replace(/\/+$/, ""),
    IS_LOCAL: isLocal,
    APP_NAME: "CareerPath AI",
  });
})();
