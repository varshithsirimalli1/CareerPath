import { apiRequest } from "./api.js";
import { escapeHtml, initAppShell, refreshIcons, showToast } from "./ui.js";

let recommendedProjects = [];
let savedProjects = [];
let currentView = "recommended";

function slugifyTitle(title) {
  return (title || "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

function findSavedMatch(project) {
  const key = slugifyTitle(project.title);
  return savedProjects.find((sp) => sp.project_key === key);
}

function populateTechFilter() {
  const techSet = new Set();
  const combined = [...recommendedProjects, ...savedProjects.map((s) => s.project_json)];
  for (const p of combined) {
    for (const t of p?.technologies || []) {
      techSet.add(t);
    }
  }
  const select = document.getElementById("proj-tech");
  select.innerHTML = `<option value="All">All Technologies</option>` +
    Array.from(techSet)
      .sort()
      .map((t) => `<option value="${escapeHtml(t)}">${escapeHtml(t)}</option>`)
      .join("");
}

function openProjectModal(proj, savedRecord = null) {
  document.getElementById("pm-difficulty").textContent = proj.difficulty || "Project";
  document.getElementById("pm-title").textContent = proj.title;

  document.getElementById("pm-body").innerHTML = `
    <p style="font-size:0.92rem;"><strong>Problem Statement:</strong> ${escapeHtml(proj.problem_statement || "")}</p>
    <p style="color:var(--text-secondary); font-size:0.92rem;">${escapeHtml(proj.description || "")}</p>
    <div style="margin-bottom:0.85rem;">
      <strong>Technologies:</strong>
      <div class="tag-cloud" style="margin-top:0.35rem;">${(proj.technologies || []).map((t) => `<span class="tag-pill">${escapeHtml(t)}</span>`).join("")}</div>
    </div>
    <div style="margin-bottom:0.85rem;">
      <strong>Skills Demonstrated &amp; Outcomes:</strong>
      <ul style="padding-left:1.2rem; font-size:0.89rem; color:var(--text-secondary); margin-top:0.3rem;">
        ${[...(proj.skills_demonstrated || []), ...(proj.learning_outcomes || [])].map((x) => `<li>${escapeHtml(x)}</li>`).join("")}
      </ul>
    </div>
    <div>
      <strong>Suggested Implementation Stages:</strong>
      <ol style="padding-left:1.2rem; font-size:0.89rem; color:var(--text-secondary); margin-top:0.3rem;">
        ${(proj.implementation_steps || []).map((step) => `<li>${escapeHtml(step)}</li>`).join("")}
      </ol>
    </div>
  `;

  const actions = document.getElementById("pm-actions");
  const match = savedRecord || findSavedMatch(proj);
  actions.innerHTML = "";

  if (!match) {
    const saveBtn = document.createElement("button");
    saveBtn.className = "btn btn-primary";
    saveBtn.textContent = "Save Project";
    saveBtn.addEventListener("click", async () => {
      await handleSaveProject(proj);
      document.getElementById("project-modal").classList.add("hidden");
    });
    actions.appendChild(saveBtn);
  } else {
    const toggleBtn = document.createElement("button");
    toggleBtn.className = match.is_completed ? "btn btn-secondary" : "btn btn-primary";
    toggleBtn.textContent = match.is_completed ? "Mark Incomplete" : "Mark Completed";
    toggleBtn.addEventListener("click", async () => {
      await handleToggleComplete(match.id, !match.is_completed);
      document.getElementById("project-modal").classList.add("hidden");
    });
    actions.appendChild(toggleBtn);
  }

  document.getElementById("project-modal").classList.remove("hidden");
  refreshIcons();
}

async function handleSaveProject(proj) {
  try {
    await apiRequest("/api/projects/save", { method: "POST", body: { project: proj } });
    savedProjects = await apiRequest("/api/projects");
    document.getElementById("saved-count").textContent = String(savedProjects.length);
    renderProjects();
    showToast("Project saved to your workspace!", "success");
  } catch (err) {
    showToast(err.message || "Could not save project.", "error");
  }
}

async function handleToggleComplete(projectId, isCompleted) {
  try {
    await apiRequest(`/api/projects/${encodeURIComponent(projectId)}/complete`, {
      method: "PUT",
      body: { is_completed: isCompleted },
    });
    savedProjects = await apiRequest("/api/projects");
    renderProjects();
    showToast(isCompleted ? "Project marked completed!" : "Project marked in-progress.", "success");
  } catch (err) {
    showToast(err.message || "Could not update project.", "error");
  }
}

function renderProjects() {
  const grid = document.getElementById("projects-grid");
  const q = document.getElementById("proj-search").value.trim().toLowerCase();
  const diff = document.getElementById("proj-difficulty").value;
  const tech = document.getElementById("proj-tech").value;

  const sourceList =
    currentView === "saved"
      ? savedProjects.map((s) => ({ proj: s.project_json, saved: s }))
      : recommendedProjects.map((p) => ({ proj: p, saved: findSavedMatch(p) }));

  const filtered = sourceList.filter(({ proj }) => {
    if (diff !== "All" && proj.difficulty !== diff) return false;
    if (tech !== "All" && !(proj.technologies || []).includes(tech)) return false;
    if (q) {
      const hay = `${proj.title} ${proj.description} ${proj.problem_statement || ""} ${(proj.technologies || []).join(" ")}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if (filtered.length === 0) {
    grid.innerHTML = `
      <div class="empty-state" style="grid-column: 1 / -1;">
        <div class="empty-state-icon"><i data-lucide="folder-git-2" width="24" height="24"></i></div>
        <h3>No Projects Found</h3>
        <p style="color:var(--text-secondary);">
          ${currentView === "recommended" && recommendedProjects.length === 0
            ? 'Generate your AI career roadmap first to get tailored project blueprints.'
            : 'Try adjusting your filters or saving projects from the Recommended tab.'}
        </p>
        ${recommendedProjects.length === 0 ? `<a href="/generate.html" class="btn btn-primary">Generate Roadmap</a>` : ""}
      </div>`;
    refreshIcons();
    return;
  }

  grid.innerHTML = filtered
    .map(({ proj, saved }, idx) => {
      const isSaved = Boolean(saved);
      const isDone = Boolean(saved?.is_completed);
      return `
      <div class="card" style="display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; margin-bottom:0.65rem;">
            <span class="badge ${proj.difficulty === "Beginner" ? "badge-success" : proj.difficulty === "Intermediate" ? "badge-warning" : "badge-danger"}">
              ${escapeHtml(proj.difficulty)}
            </span>
            ${isDone ? `<span class="badge badge-success">Completed</span>` : isSaved ? `<span class="badge">Saved</span>` : ""}
          </div>
          <h3 style="font-size:1.1rem;">${escapeHtml(proj.title)}</h3>
          <p style="font-size:0.88rem; color:var(--text-secondary);">${escapeHtml(proj.description)}</p>
          <div class="tag-cloud">
            ${(proj.technologies || []).map((t) => `<span class="tag-pill">${escapeHtml(t)}</span>`).join("")}
          </div>
        </div>
        <div style="display:flex; gap:0.5rem; margin-top:0.5rem;">
          <button type="button" class="btn btn-secondary btn-sm proj-detail-btn" data-idx="${idx}" style="flex:1;">View Steps</button>
          ${
            !isSaved
              ? `<button type="button" class="btn btn-primary btn-sm proj-save-btn" data-idx="${idx}" style="flex:1;">Save Project</button>`
              : `<button type="button" class="btn ${isDone ? "btn-secondary" : "btn-primary"} btn-sm proj-complete-btn" data-saved-id="${escapeHtml(saved.id)}" data-done="${isDone}" style="flex:1;">
                  ${isDone ? "Completed ✓" : "Mark Done"}
                 </button>`
          }
        </div>
      </div>`;
    })
    .join("");

  grid.querySelectorAll(".proj-detail-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const item = filtered[Number(btn.dataset.idx)];
      if (item) openProjectModal(item.proj, item.saved);
    });
  });
  grid.querySelectorAll(".proj-save-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const item = filtered[Number(btn.dataset.idx)];
      if (item) handleSaveProject(item.proj);
    });
  });
  grid.querySelectorAll(".proj-complete-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const currentlyDone = btn.dataset.done === "true";
      handleToggleComplete(btn.dataset.savedId, !currentlyDone);
    });
  });

  refreshIcons();
}

document.addEventListener("DOMContentLoaded", async () => {
  const shellPromise = initAppShell("projects", { requireProfile: false });
  const roadmapsPromise = apiRequest("/api/roadmaps").catch(() => null);
  const savedPromise = apiRequest("/api/projects").catch(() => null);

  const ctx = await shellPromise;
  if (!ctx) return;

  try {
    const [roadmaps, saved] = await Promise.all([
      roadmapsPromise.then((r) => r ?? apiRequest("/api/roadmaps")),
      savedPromise.then((s) => s ?? apiRequest("/api/projects")),
    ]);
    savedProjects = saved || [];
    document.getElementById("saved-count").textContent = String(savedProjects.length);

    const active = roadmaps.find((r) => r.status === "active") || roadmaps[0];
    recommendedProjects = active?.roadmap_json?.projects || [];

    populateTechFilter();
    renderProjects();
  } catch (err) {
    showToast(err.message || "Failed to load projects.", "error");
  }

  document.getElementById("proj-search").addEventListener("input", renderProjects);
  document.getElementById("proj-difficulty").addEventListener("change", renderProjects);
  document.getElementById("proj-tech").addEventListener("change", renderProjects);
  document.getElementById("pm-close").addEventListener("click", () => {
    document.getElementById("project-modal").classList.add("hidden");
  });

  document.querySelectorAll("#proj-tabs .tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      currentView = btn.dataset.view;
      document.querySelectorAll("#proj-tabs .tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderProjects();
    });
  });

  refreshIcons();
});
