import { apiRequest } from "./api.js";
import { escapeHtml, initAppShell, refreshIcons, showToast } from "./ui.js";

let chartInstance = null;

function renderSemesterChart(breakdown) {
  const canvas = document.getElementById("progress-semester-chart");
  if (!canvas || !window.Chart) return;
  if (chartInstance) chartInstance.destroy();

  chartInstance = new window.Chart(canvas, {
    type: "bar",
    data: {
      labels: breakdown.length ? breakdown.map((s) => `Sem ${s.semester}`) : ["No Data"],
      datasets: [
        {
          label: "Completed %",
          data: breakdown.length ? breakdown.map((s) => s.percentage) : [0],
          backgroundColor: "rgba(124, 58, 237, 0.85)",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { beginAtZero: true, max: 100 } },
      plugins: { legend: { display: false } },
    },
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  const shellPromise = initAppShell("progress", { requireProfile: false });
  const progressPromise = apiRequest("/api/progress").catch(() => null);
  const savedPromise = apiRequest("/api/projects").catch(() => null);

  const ctx = await shellPromise;
  if (!ctx) return;

  try {
    const [progress, savedProjects] = await Promise.all([
      progressPromise.then((p) => p ?? apiRequest("/api/progress")),
      savedPromise.then((s) => s ?? apiRequest("/api/projects")),
    ]);

    document.getElementById("prog-overall").textContent = `${progress.completion_percentage}%`;
    document.getElementById("prog-bar").style.width = `${progress.completion_percentage}%`;
    document.getElementById("prog-done").textContent = `${progress.completed_milestones} / ${progress.total_milestones}`;
    document.getElementById("prog-projects").textContent = String(progress.completed_projects_count);
    document.getElementById("prog-saved").textContent = String(progress.saved_projects_count);

    renderSemesterChart(progress.semester_breakdown || []);

    const skillEl = document.getElementById("skill-progress-list");
    if (!progress.skill_progress?.length) {
      skillEl.innerHTML = `<p style="color:var(--text-muted);">Generate a roadmap to track skill progress.</p>`;
    } else {
      skillEl.innerHTML = progress.skill_progress
        .map(
          (sk) => `
          <div>
            <div style="display:flex; justify-content:space-between; font-size:0.86rem; font-weight:600; margin-bottom:0.3rem;">
              <span>${escapeHtml(sk.name)}</span>
              <span>${escapeHtml(sk.percentage)}%</span>
            </div>
            <div class="progress-track"><div class="progress-fill" style="width:${sk.percentage}%;"></div></div>
          </div>`
        )
        .join("");
    }

    const doneProjects = (savedProjects || []).filter((p) => p.is_completed);
    const doneEl = document.getElementById("completed-projects-list");
    if (doneProjects.length === 0) {
      doneEl.innerHTML = `<p style="color:var(--text-muted);">No completed projects yet. Visit <a href="/projects.html" style="color:var(--brand-primary); font-weight:600;">Project Explorer</a> to track builds.</p>`;
    } else {
      doneEl.innerHTML = doneProjects
        .map(
          (p) => `
          <div style="display:flex; justify-content:space-between; align-items:center; padding:0.65rem 0.85rem; background:var(--success-soft); border:1px solid #a7f3d0; border-radius:var(--radius-sm);">
            <strong>${escapeHtml(p.project_json?.title || "Project")}</strong>
            <span class="badge badge-success">${escapeHtml(p.project_json?.difficulty || "Done")}</span>
          </div>`
        )
        .join("");
    }

    const actEl = document.getElementById("activity-feed");
    if (!progress.recent_activity?.length) {
      actEl.innerHTML = `<p style="color:var(--text-muted);">No completed learning milestones recorded yet.</p>`;
    } else {
      actEl.innerHTML = progress.recent_activity
        .map(
          (a) => `
          <div style="display:flex; align-items:center; gap:0.65rem; padding:0.6rem 0.8rem; background:var(--bg-page); border-radius:var(--radius-sm); font-size:0.88rem;">
            <i data-lucide="check-circle-2" width="16" height="16" style="color:var(--success);"></i>
            <span style="flex:1;">${escapeHtml(a.title)}</span>
            ${a.timestamp ? `<span style="font-size:0.76rem; color:var(--text-muted);">${escapeHtml(new Date(a.timestamp).toLocaleDateString())}</span>` : ""}
          </div>`
        )
        .join("");
    }
  } catch (err) {
    showToast(err.message || "Failed to load progress analytics.", "error");
  }

  refreshIcons();
});
