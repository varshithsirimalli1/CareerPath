/**
 * Shared UI helpers, toast notifications, escaping, and authenticated workspace shell.
 */

import {
  apiRequest,
  clearWorkspaceCache,
  getCachedWorkspace,
  setCachedWorkspace,
  setCsrfToken,
} from "./api.js";

export function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function refreshIcons() {
  if (window.lucide && typeof window.lucide.createIcons === "function") {
    window.lucide.createIcons();
  }
}

export function showToast(message, type = "info", durationMs = 3600) {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    container.className = "toast-container";
    document.body.appendChild(container);
  }

  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  container.appendChild(toast);

  setTimeout(() => {
    toast.remove();
  }, durationMs);
}

export function setButtonLoading(button, isLoading, loadingText = "Please wait...") {
  if (!button) return;
  if (isLoading) {
    if (!button.dataset.originalHtml) {
      button.dataset.originalHtml = button.innerHTML;
    }
    button.disabled = true;
    button.innerHTML = `<span class="spinner"></span> ${escapeHtml(loadingText)}`;
  } else {
    button.disabled = false;
    if (button.dataset.originalHtml) {
      button.innerHTML = button.dataset.originalHtml;
      delete button.dataset.originalHtml;
      refreshIcons();
    }
  }
}

const NAV_ITEMS = [
  { key: "dashboard", label: "Dashboard", href: "/dashboard.html", icon: "layout-dashboard" },
  { key: "roadmap", label: "My Roadmap", href: "/roadmap.html", icon: "map" },
  { key: "careers", label: "Career Explorer", href: "/careers.html", icon: "compass" },
  { key: "projects", label: "Project Explorer", href: "/projects.html", icon: "folder-git-2" },
  { key: "progress", label: "Progress Tracker", href: "/progress.html", icon: "bar-chart-2" },
  { key: "compare", label: "Compare Careers", href: "/compare.html", icon: "scale" },
  { key: "assistant", label: "AI Career Mentor", href: "/assistant.html", icon: "message-square-code" },
  { key: "settings", label: "Profile & Settings", href: "/settings.html", icon: "settings" },
];

let _chromeListenersBound = false;

export function renderShellChrome(activeKey, user, profile) {
  const initials = (user?.name || "ST")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join("");

  const sidebarEl = document.getElementById("app-sidebar");
  if (sidebarEl) {
    sidebarEl.innerHTML = `
      <div>
        <a href="/dashboard.html" class="sidebar-brand">
          <span class="brand-mark"><i data-lucide="sparkles" width="18" height="18"></i></span>
          <span>CareerPath AI</span>
        </a>
        <nav class="sidebar-nav" aria-label="Primary Navigation">
          ${NAV_ITEMS.map(
            (item) => `
            <a href="${item.href}" class="sidebar-link ${item.key === activeKey ? "active" : ""}">
              <i data-lucide="${item.icon}" width="18" height="18"></i>
              <span>${escapeHtml(item.label)}</span>
            </a>`
          ).join("")}
        </nav>
      </div>
      <div class="sidebar-footer">
        <div class="sidebar-user">
          <div class="user-avatar">${escapeHtml(initials)}</div>
          <div style="min-width: 0;">
            <div style="font-size: 0.88rem; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
              ${escapeHtml(user?.name || "Student")}
            </div>
            <div style="font-size: 0.76rem; color: #94a3b8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
              ${escapeHtml(profile?.career_goal || "Onboarding pending")}
            </div>
          </div>
        </div>
        <button id="logout-btn" class="btn btn-sm" style="background: rgba(255,255,255,0.08); color: #e2e8f0; width: 100%;">
          <i data-lucide="log-out" width="16" height="16"></i>
          Sign Out
        </button>
      </div>
    `;
  }

  const topbarEl = document.getElementById("app-topbar");
  if (topbarEl) {
    const activeItem = NAV_ITEMS.find((i) => i.key === activeKey);
    topbarEl.innerHTML = `
      <div style="display: flex; align-items: center; gap: 0.85rem;">
        <button id="mobile-menu-btn" class="mobile-menu-btn" aria-label="Toggle navigation">
          <i data-lucide="menu" width="20" height="20"></i>
        </button>
        <span style="font-weight: 700; font-size: 1rem;">
          ${escapeHtml(activeItem ? activeItem.label : "Workspace")}
        </span>
      </div>
      <div style="display: flex; align-items: center; gap: 0.75rem;">
        ${
          profile
            ? `<span class="badge"><i data-lucide="graduation-cap" width="14" height="14"></i> Sem ${escapeHtml(profile.semester)} · ${escapeHtml(profile.engineering_branch.split(" ")[0])}</span>`
            : `<a href="/onboarding.html" class="btn btn-primary btn-sm">Complete Onboarding</a>`
        }
        <a href="/generate.html" class="btn btn-primary btn-sm">
          <i data-lucide="wand-2" width="15" height="15"></i>
          New Roadmap
        </a>
      </div>
    `;
  }

  const overlay = document.getElementById("sidebar-overlay");
  const mobileBtn = document.getElementById("mobile-menu-btn");
  if (mobileBtn && sidebarEl && overlay && !mobileBtn.dataset.bound) {
    mobileBtn.dataset.bound = "1";
    mobileBtn.addEventListener("click", () => {
      sidebarEl.classList.toggle("open");
      overlay.classList.toggle("open");
    });
    if (!_chromeListenersBound) {
      _chromeListenersBound = true;
      overlay.addEventListener("click", () => {
        sidebarEl.classList.remove("open");
        overlay.classList.remove("open");
      });
    }
  }

  const logoutBtn = document.getElementById("logout-btn");
  if (logoutBtn && !logoutBtn.dataset.bound) {
    logoutBtn.dataset.bound = "1";
    logoutBtn.addEventListener("click", async () => {
      try {
        await apiRequest("/api/auth/logout", { method: "POST" });
      } finally {
        setCsrfToken("");
        clearWorkspaceCache();
        window.location.href = "/auth.html";
      }
    });
  }

  refreshIcons();
}

/**
 * Paint sidebar immediately from sessionStorage cache, verify session via /api/auth/me,
 * and return { user, profile }. Redirects to /auth.html if unauthenticated.
 */
export async function initAppShell(activeKey, { requireProfile = false } = {}) {
  const cached = getCachedWorkspace();
  if (cached?.user) {
    renderShellChrome(activeKey, cached.user, cached.profile);
  }

  let session;
  try {
    session = await apiRequest("/api/auth/me", { redirectOn401: true });
  } catch {
    clearWorkspaceCache();
    window.location.href = "/auth.html";
    return null;
  }

  const user = session.user;
  let profile = session.profile ?? null;
  if (session.profile === undefined) {
    try {
      profile = await apiRequest("/api/profile");
    } catch (err) {
      if (err.status !== 404) {
        console.error("Profile fetch error:", err);
      }
    }
  }

  if (requireProfile && !profile) {
    window.location.href = "/onboarding.html";
    return null;
  }

  renderShellChrome(activeKey, user, profile);
  return { user, profile };
}

/**
 * Single-trip workspace bootstrap with instant cached render + background Neon refresh.
 */
export async function initWorkspacePage(
  activeKey,
  { requireProfile = false, onData } = {}
) {
  const cached = getCachedWorkspace();
  if (cached?.user && (!requireProfile || cached.profile)) {
    renderShellChrome(activeKey, cached.user, cached.profile);
    if (onData) onData(cached, { fromCache: true });
  }

  let fresh;
  try {
    fresh = await apiRequest("/api/workspace", { redirectOn401: true });
  } catch (err) {
    if (!cached) {
      showToast(err.message || "Failed to load workspace.", "error");
    }
    return null;
  }

  if (requireProfile && !fresh.profile) {
    window.location.href = "/onboarding.html";
    return null;
  }

  setCachedWorkspace(fresh);
  renderShellChrome(activeKey, fresh.user, fresh.profile);
  if (onData) onData(fresh, { fromCache: false });
  return fresh;
}
