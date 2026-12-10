import { apiRequest, fetchCareersCached, getCachedWorkspace } from "./api.js";
import { escapeHtml, initAppShell, refreshIcons, renderShellChrome, showToast } from "./ui.js";

let allCareers = [];
let activeCategory = "All";
let searchQuery = "";
let isAuthenticated = false;
let hasProfile = false;
let modalCareer = null;

function selectCareerAction(career) {
  if (!isAuthenticated) {
    window.location.href = `/auth.html?mode=register&career=${encodeURIComponent(career.id)}`;
    return;
  }
  if (!hasProfile) {
    window.location.href = `/onboarding.html?career=${encodeURIComponent(career.id)}`;
    return;
  }
  window.location.href = `/generate.html?career=${encodeURIComponent(career.id)}`;
}

function openCareerModal(career) {
  modalCareer = career;
  document.getElementById("modal-category").textContent = career.category;
  document.getElementById("modal-title").textContent = career.title;
  document.getElementById("modal-description").textContent = career.description;

  const info = career.career_info || {};
  const skillsHtml = (career.required_skills || [])
    .map((s) => `<span class="tag-pill">${escapeHtml(s)}</span>`)
    .join("");

  document.getElementById("modal-details").innerHTML = `
    <div style="margin-bottom: 1rem;">
      <strong style="font-size: 0.88rem;">Required Skills Preview</strong>
      <div class="tag-cloud">${skillsHtml}</div>
    </div>
    <div class="card" style="background: var(--bg-page); padding: 1rem;">
      <div style="font-size: 0.88rem; margin-bottom: 0.45rem;"><strong>Focus:</strong> ${escapeHtml(info.focus || "Core domain mastery")}</div>
      <div style="font-size: 0.88rem; margin-bottom: 0.45rem;"><strong>Best Suited For:</strong> ${escapeHtml(info.ideal_for || "B.Tech students")}</div>
      <div style="font-size: 0.88rem;"><strong>Primary Languages:</strong> ${escapeHtml((info.primary_languages || []).join(", ") || "Varies by track")}</div>
    </div>
  `;
  document.getElementById("career-modal").classList.remove("hidden");
  refreshIcons();
}

function renderCareers() {
  const grid = document.getElementById("careers-grid");
  const countEl = document.getElementById("career-count");

  const q = searchQuery.trim().toLowerCase();
  const filtered = allCareers.filter((c) => {
    const catOk = activeCategory === "All" || c.category === activeCategory;
    if (!catOk) return false;
    if (!q) return true;
    const hay = `${c.title} ${c.category} ${c.description} ${(c.required_skills || []).join(" ")}`.toLowerCase();
    return hay.includes(q);
  });

  countEl.textContent = `${filtered.length} career path${filtered.length === 1 ? "" : "s"}`;

  if (filtered.length === 0) {
    grid.innerHTML = `
      <div class="empty-state" style="grid-column: 1 / -1;">
        <div class="empty-state-icon"><i data-lucide="search-x" width="24" height="24"></i></div>
        <h3>No matching career paths</h3>
        <p style="color: var(--text-secondary);">Try clearing your search or switching to All Categories.</p>
      </div>`;
    refreshIcons();
    return;
  }

  grid.innerHTML = filtered
    .map(
      (c) => `
      <div class="card" style="display: flex; flex-direction: column; justify-content: space-between;">
        <div>
          <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 0.5rem; margin-bottom: 0.85rem;">
            <div class="feature-icon-box" style="margin-bottom: 0;"><i data-lucide="${escapeHtml(c.icon || "compass")}" width="20" height="20"></i></div>
            <span class="badge badge-neutral">${escapeHtml(c.category)}</span>
          </div>
          <h3 style="font-size: 1.12rem;">${escapeHtml(c.title)}</h3>
          <p style="font-size: 0.89rem; color: var(--text-secondary);">${escapeHtml(c.description)}</p>
          <div class="tag-cloud">
            ${(c.required_skills || []).slice(0, 4).map((s) => `<span class="tag-pill">${escapeHtml(s)}</span>`).join("")}
          </div>
        </div>
        <div style="display: flex; gap: 0.55rem; margin-top: 0.5rem;">
          <button type="button" class="btn btn-secondary btn-sm view-career-btn" data-id="${escapeHtml(c.id)}" style="flex: 1;">
            Details
          </button>
          <button type="button" class="btn btn-primary btn-sm select-career-btn" data-id="${escapeHtml(c.id)}" style="flex: 1.4;">
            Select Career
          </button>
        </div>
      </div>`
    )
    .join("");

  grid.querySelectorAll(".view-career-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const career = allCareers.find((item) => item.id === btn.dataset.id);
      if (career) openCareerModal(career);
    });
  });

  grid.querySelectorAll(".select-career-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const career = allCareers.find((item) => item.id === btn.dataset.id);
      if (career) selectCareerAction(career);
    });
  });

  refreshIcons();
}

document.addEventListener("DOMContentLoaded", async () => {
  const cachedWs = getCachedWorkspace();
  if (cachedWs?.user) {
    isAuthenticated = true;
    hasProfile = Boolean(cachedWs.profile);
    renderShellChrome("careers", cachedWs.user, cachedWs.profile);
  }

  const params = new URLSearchParams(window.location.search);
  const initialCategory = params.get("category");
  const initialCareer = params.get("career");

  if (initialCategory) {
    activeCategory = initialCategory;
    document.querySelectorAll("#category-filters .tab-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.category === activeCategory);
    });
  }

  const careersPromise = fetchCareersCached();
  const authPromise = cachedWs?.user
    ? initAppShell("careers", { requireProfile: false })
    : apiRequest("/api/auth/me")
        .then(async (res) => {
          if (res?.user) {
            isAuthenticated = true;
            const ctx = await initAppShell("careers", { requireProfile: false });
            hasProfile = Boolean(ctx?.profile);
          }
        })
        .catch(() => {
          isAuthenticated = false;
        });

  try {
    allCareers = await careersPromise;
    renderCareers();
    if (initialCareer) {
      const match = allCareers.find((c) => c.id === initialCareer);
      if (match) openCareerModal(match);
    }
  } catch (err) {
    showToast(err.message || "Failed to load career catalog.", "error");
  }

  await authPromise;

  if (!isAuthenticated) {
    document.getElementById("guest-nav").classList.remove("hidden");
    document.getElementById("app-sidebar").classList.add("hidden");
    document.getElementById("app-topbar").classList.add("hidden");
    document.getElementById("app-main").style.marginLeft = "0";
    document.getElementById("compare-shortcut-btn").classList.add("hidden");
  }

  document.getElementById("career-search").addEventListener("input", (e) => {
    searchQuery = e.target.value;
    renderCareers();
  });

  document.querySelectorAll("#category-filters .tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeCategory = btn.dataset.category;
      document.querySelectorAll("#category-filters .tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderCareers();
    });
  });

  const closeModal = () => document.getElementById("career-modal").classList.add("hidden");
  document.getElementById("close-career-modal").addEventListener("click", closeModal);
  document.getElementById("modal-cancel-btn").addEventListener("click", closeModal);
  document.getElementById("modal-select-btn").addEventListener("click", () => {
    if (modalCareer) selectCareerAction(modalCareer);
  });

  refreshIcons();
});
