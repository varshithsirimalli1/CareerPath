import { apiRequest, fetchCareersCached } from "./api.js";
import { escapeHtml, initAppShell, refreshIcons, setButtonLoading, showToast } from "./ui.js";

let careers = [];
let currentProfile = null;
let isGenerating = false;

function renderProfileSummary(profile) {
  const container = document.getElementById("profile-summary");
  const items = [
    ["Student", profile.student_name],
    ["Branch", profile.engineering_branch],
    ["Academic Stage", `${profile.academic_year} (Sem ${profile.semester})`],
    ["Experience", profile.experience_level],
    ["Known Languages", profile.known_languages?.length ? profile.known_languages.join(", ") : "None yet"],
    ["Weekly Time", `${profile.weekly_learning_hours} hrs/week`],
  ];
  container.innerHTML = items
    .map(
      ([label, val]) => `
      <div style="background: var(--bg-page); border: 1px solid var(--border-light); border-radius: var(--radius-sm); padding: 0.7rem 0.85rem;">
        <div style="font-size: 0.75rem; color: var(--text-muted); font-weight: 600;">${escapeHtml(label)}</div>
        <div style="font-size: 0.9rem; font-weight: 600; color: var(--text-primary);">${escapeHtml(val)}</div>
      </div>`
    )
    .join("");
}

function setStatusView(state) {
  document.getElementById("status-idle").classList.toggle("hidden", state !== "idle");
  document.getElementById("status-loading").classList.toggle("hidden", state !== "loading");
  document.getElementById("status-success").classList.toggle("hidden", state !== "success");
}

async function runGeneration() {
  if (isGenerating) return;
  const errorBox = document.getElementById("generate-error");
  const btn = document.getElementById("start-generate-btn");
  const selectedCareerId = document.getElementById("target-career-select").value;

  errorBox.classList.add("hidden");
  isGenerating = true;
  setStatusView("loading");
  setButtonLoading(btn, true, "Generating Roadmap...");

  const statusMsg = document.getElementById("loading-subtitle");
  const timer = setTimeout(() => {
    if (isGenerating && statusMsg) {
      statusMsg.textContent = "Validating semester stages, project blueprints, and saving to Neon PostgreSQL...";
    }
  }, 6000);

  try {
    const roadmap = await apiRequest("/api/ai/generate-roadmap", {
      method: "POST",
      body: { career_path_id: selectedCareerId || null },
    });
    clearTimeout(timer);
    setStatusView("success");
    showToast("Roadmap generated successfully!", "success");
    setTimeout(() => {
      window.location.href = `/roadmap.html?id=${encodeURIComponent(roadmap.id)}`;
    }, 900);
  } catch (err) {
    clearTimeout(timer);
    setStatusView("idle");
    errorBox.textContent = err.message || "AI roadmap generation failed. Please try again.";
    errorBox.classList.remove("hidden");
    showToast("Generation failed", "error");
  } finally {
    isGenerating = false;
    setButtonLoading(btn, false);
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  const [ctx, loadedCareers] = await Promise.all([
    initAppShell("roadmap", { requireProfile: true }),
    fetchCareersCached().catch((err) => {
      showToast(err.message || "Could not load career catalog.", "error");
      return [];
    }),
  ]);
  if (!ctx) return;
  currentProfile = ctx.profile;
  renderProfileSummary(currentProfile);

  const select = document.getElementById("target-career-select");
  careers = loadedCareers;
  if (careers.length > 0) {
    select.innerHTML = careers
      .map(
        (c) =>
          `<option value="${escapeHtml(c.id)}">${escapeHtml(c.title)} (${escapeHtml(c.category)})</option>`
      )
      .join("");

    const params = new URLSearchParams(window.location.search);
    const paramCareer = params.get("career");
    const matched = careers.find(
      (c) =>
        c.id === paramCareer ||
        c.title.toLowerCase() === (currentProfile.career_goal || "").toLowerCase()
    );
    if (matched) {
      select.value = matched.id;
    }

    document.getElementById("start-generate-btn").addEventListener("click", runGeneration);

    if (params.get("autostart") === "1") {
      runGeneration();
    }
  }

  refreshIcons();
});
