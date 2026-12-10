import { apiRequest, clearWorkspaceCache, fetchCareersCached, setCsrfToken } from "./api.js";
import { escapeHtml, initWorkspacePage, refreshIcons, setButtonLoading, showToast } from "./ui.js";

function splitCsv(text) {
  return text
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

async function renderRoadmapsList(preloadedRoadmaps = null) {
  const container = document.getElementById("saved-roadmaps-list");
  const roadmaps = preloadedRoadmaps ?? (await apiRequest("/api/roadmaps"));
  if (!roadmaps.length) {
    container.innerHTML = `<p style="color:var(--text-muted); font-size:0.9rem;">No saved roadmaps yet. <a href="/generate.html" style="color:var(--brand-primary); font-weight:600;">Generate one</a>.</p>`;
    return;
  }

  container.innerHTML = roadmaps
    .map(
      (r) => `
      <div style="border:1px solid var(--border-light); border-radius:var(--radius-sm); padding:0.9rem; display:flex; justify-content:space-between; align-items:center; gap:0.75rem; flex-wrap:wrap;">
        <div>
          <div style="font-weight:700; font-size:0.95rem;">
            ${escapeHtml(r.roadmap_json?.career_title || "Career Roadmap")}
            <span class="badge ${r.status === "active" ? "badge-success" : "badge-neutral"}">v${r.version} · ${escapeHtml(r.status)}</span>
          </div>
          <div style="font-size:0.78rem; color:var(--text-muted);">${new Date(r.created_at).toLocaleString()}</div>
        </div>
        <div style="display:flex; gap:0.45rem;">
          <a href="/roadmap.html?id=${encodeURIComponent(r.id)}" class="btn btn-secondary btn-sm">Open</a>
          ${r.status !== "active" ? `<button type="button" class="btn btn-primary btn-sm activate-rm-btn" data-id="${escapeHtml(r.id)}">Set Active</button>` : ""}
          <button type="button" class="btn btn-ghost btn-sm delete-rm-btn" data-id="${escapeHtml(r.id)}" style="color:var(--danger);">Delete</button>
        </div>
      </div>`
    )
    .join("");

  container.querySelectorAll(".activate-rm-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await apiRequest(`/api/roadmaps/${encodeURIComponent(btn.dataset.id)}/activate`, { method: "POST" });
        showToast("Active roadmap updated.", "success");
        await renderRoadmapsList();
      } catch (err) {
        showToast(err.message || "Could not activate roadmap.", "error");
      }
    });
  });

  container.querySelectorAll(".delete-rm-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      if (!window.confirm("Delete this roadmap version and its progress?")) return;
      try {
        await apiRequest(`/api/roadmaps/${encodeURIComponent(btn.dataset.id)}`, { method: "DELETE" });
        showToast("Roadmap deleted.", "success");
        await renderRoadmapsList();
      } catch (err) {
        showToast(err.message || "Could not delete roadmap.", "error");
      }
    });
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  const careersPromise = fetchCareersCached().catch(() => []);
  await initWorkspacePage("settings", {
    requireProfile: false,
    onData: async (ws) => {
      const { user, profile, roadmaps } = ws;
      const careers = await careersPromise;
      const goalSelect = document.getElementById("s-goal");
      goalSelect.innerHTML = careers
        .map((c) => `<option value="${escapeHtml(c.title)}">${escapeHtml(c.title)}</option>`)
        .join("");

      if (profile) {
        document.getElementById("s-name").value = profile.student_name;
        document.getElementById("s-branch").value = profile.engineering_branch;
        document.getElementById("s-year").value = profile.academic_year;
        document.getElementById("s-sem").value = String(profile.semester);
        goalSelect.value = profile.career_goal;
        document.getElementById("s-exp").value = profile.experience_level;
        document.getElementById("s-skill").value = profile.technical_skill_level;
        document.getElementById("s-langs").value = (profile.known_languages || []).join(", ");
        document.getElementById("s-pref").value = profile.preferred_language || "";
        document.getElementById("s-interests").value = (profile.interests || []).join(", ");
        document.getElementById("s-hours").value = String(profile.weekly_learning_hours);
        document.getElementById("s-approach").value = profile.learning_approach;
        document.getElementById("s-challenges").value = profile.current_challenges || "";
      } else {
        document.getElementById("s-name").value = user.name;
        document.getElementById("s-hours").value = "10";
        document.getElementById("s-approach").value = "Project-based hands-on learning";
      }

      await renderRoadmapsList(roadmaps || []);
    },
  });

  document.getElementById("settings-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const alertBox = document.getElementById("settings-alert");
    const btn = document.getElementById("save-settings-btn");
    alertBox.classList.add("hidden");

    const interests = splitCsv(document.getElementById("s-interests").value);
    if (!interests.length) {
      alertBox.textContent = "Please provide at least one interest.";
      alertBox.className = "alert alert-error";
      return;
    }

    const payload = {
      student_name: document.getElementById("s-name").value.trim(),
      engineering_branch: document.getElementById("s-branch").value,
      academic_year: document.getElementById("s-year").value,
      semester: Number(document.getElementById("s-sem").value),
      career_goal: document.getElementById("s-goal").value,
      experience_level: document.getElementById("s-exp").value,
      known_languages: splitCsv(document.getElementById("s-langs").value),
      technical_skill_level: document.getElementById("s-skill").value,
      preferred_language: document.getElementById("s-pref").value.trim() || null,
      weekly_learning_hours: Number(document.getElementById("s-hours").value),
      interests,
      current_challenges: document.getElementById("s-challenges").value.trim() || null,
      learning_approach: document.getElementById("s-approach").value.trim(),
    };

    setButtonLoading(btn, true, "Saving...");
    try {
      await apiRequest("/api/profile", { method: "PUT", body: payload });
      alertBox.textContent = "Profile updated successfully!";
      alertBox.className = "alert alert-success";
      showToast("Profile updated!", "success");
    } catch (err) {
      alertBox.textContent = err.message || "Update failed.";
      alertBox.className = "alert alert-error";
    } finally {
      setButtonLoading(btn, false);
    }
  });

  document.getElementById("delete-account-btn").addEventListener("click", async () => {
    const confirmed = window.prompt('Type DELETE to permanently erase your account and all data:');
    if (confirmed !== "DELETE") return;
    try {
      await apiRequest("/api/auth/account", { method: "DELETE" });
      setCsrfToken("");
      clearWorkspaceCache();
      window.location.href = "/index.html";
    } catch (err) {
      showToast(err.message || "Could not delete account.", "error");
    }
  });

  refreshIcons();
});
