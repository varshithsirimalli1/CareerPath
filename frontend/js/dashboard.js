import { apiRequest } from "./api.js";
import { escapeHtml, initAppShell, refreshIcons, showToast } from "./ui.js";

let chartInstance = null;

function renderChart(semesterBreakdown) {
  const canvas = document.getElementById("dashboard-semester-chart");
  if (!canvas || !window.Chart) return;

  if (chartInstance) chartInstance.destroy();
  const labels = semesterBreakdown.map((s) => `Sem ${s.semester}`);
  const values = semesterBreakdown.map((s) => s.percentage);

  chartInstance = new window.Chart(canvas, {
    type: "bar",
    data: {
      labels: labels.length ? labels : ["No semesters"],
      datasets: [
        {
          label: "Completion (%)",
          data: values.length ? values : [0],
          backgroundColor: "rgba(79, 70, 229, 0.82)",
          borderRadius: 6,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: { beginAtZero: true, max: 100, ticks: { callback: (v) => `${v}%` } },
      },
      plugins: { legend: { display: false } },
    },
  });
}

function findNextMilestone(roadmapJson, completedIds) {
  const done = new Set(completedIds || []);
  for (const stage of roadmapJson?.roadmap || []) {
    for (const ms of stage.milestones || []) {
      if (!done.has(ms.id)) {
        return { semester: stage.semester, stageTitle: stage.title, milestone: ms };
      }
    }
  }
  return null;
}

document.addEventListener("DOMContentLoaded", async () => {
  const shellPromise = initAppShell("dashboard", { requireProfile: true });
  const roadmapsPromise = apiRequest("/api/roadmaps").catch(() => null);
  const progressPromise = apiRequest("/api/progress").catch(() => null);

  const ctx = await shellPromise;
  if (!ctx) return;
  const { user, profile } = ctx;

  document.getElementById("welcome-heading").textContent = `Welcome back, ${profile.student_name || user.name}`;
  document.getElementById("dashboard-subtitle").textContent = `${profile.engineering_branch} · ${profile.academic_year} (Semester ${profile.semester})`;
  document.getElementById("kpi-career").textContent = profile.career_goal;
  document.getElementById("kpi-semester").textContent = `${profile.academic_year} · Semester ${profile.semester}`;

  try {
    const [roadmaps, progress] = await Promise.all([
      roadmapsPromise.then((r) => r ?? apiRequest("/api/roadmaps")),
      progressPromise.then((p) => p ?? apiRequest("/api/progress")),
    ]);

    const activeRoadmap = roadmaps.find((r) => r.status === "active") || roadmaps[0] || null;

    document.getElementById("kpi-percent").textContent = `${progress.completion_percentage}%`;
    document.getElementById("kpi-progress-bar").style.width = `${progress.completion_percentage}%`;
    document.getElementById("kpi-completed").textContent = String(progress.completed_milestones);
    document.getElementById("kpi-remaining").textContent = String(progress.remaining_milestones);
    document.getElementById("kpi-projects").textContent = `${progress.completed_projects_count}/${progress.saved_projects_count} saved projects done`;

    if (!activeRoadmap) {
      document.getElementById("no-roadmap-banner").classList.remove("hidden");
      document.getElementById("next-activity-box").innerHTML = `<p>No roadmap yet. <a href="/generate.html" style="color:var(--brand-primary); font-weight:600;">Generate your first roadmap</a>.</p>`;
      document.getElementById("focus-skills-list").innerHTML = `<p style="color:var(--text-muted); font-size:0.9rem;">Skills will appear once your roadmap is generated.</p>`;
      document.getElementById("recent-activity-list").innerHTML = `<p style="color:var(--text-muted); font-size:0.9rem;">No activity recorded yet.</p>`;
      renderChart([]);
      refreshIcons();
      return;
    }

    const rj = activeRoadmap.roadmap_json || {};
    document.getElementById("kpi-career").textContent = rj.career_title || profile.career_goal;
    document.getElementById("kpi-language").textContent = `Primary: ${rj.recommended_primary_language || "—"}`;

    const next = findNextMilestone(rj, progress.completed_milestone_ids);
    const nextBox = document.getElementById("next-activity-box");
    if (next) {
      nextBox.innerHTML = `
        <div style="padding: 1rem; border-radius: var(--radius-sm); background: var(--brand-accent-soft); border: 1px solid #c7d2fe;">
          <div style="font-size: 0.78rem; font-weight: 700; color: var(--brand-primary); margin-bottom: 0.25rem;">
            SEMESTER ${escapeHtml(next.semester)} · ${escapeHtml(next.stageTitle)}
          </div>
          <div style="font-weight: 700; color: var(--text-primary); margin-bottom: 0.3rem;">${escapeHtml(next.milestone.title)}</div>
          <p style="font-size: 0.88rem; margin-bottom: 0.75rem;">${escapeHtml(next.milestone.description)}</p>
          <a href="/roadmap.html" class="btn btn-primary btn-sm">Go to Milestone →</a>
        </div>`;
    } else if (progress.total_milestones > 0) {
      nextBox.innerHTML = `<div class="alert alert-success" style="margin:0;">All current roadmap milestones are completed! Consider exploring advanced projects or revising your roadmap.</div>`;
    }

    const skills = (rj.skills || []).slice(0, 5);
    document.getElementById("focus-skills-list").innerHTML = skills
      .map(
        (s) => `
        <div style="display:flex; justify-content:space-between; align-items:center; padding: 0.65rem 0.8rem; border:1px solid var(--border-light); border-radius:var(--radius-sm);">
          <div>
            <div style="font-weight:600; font-size:0.9rem;">${escapeHtml(s.name)}</div>
            <div style="font-size:0.78rem; color:var(--text-muted);">${escapeHtml(s.estimated_duration || "")}</div>
          </div>
          <span class="badge ${s.priority === "High" ? "badge-danger" : s.priority === "Medium" ? "badge-warning" : "badge-neutral"}">${escapeHtml(s.priority)}</span>
        </div>`
      )
      .join("");

    const recentEl = document.getElementById("recent-activity-list");
    if (progress.recent_activity.length === 0) {
      recentEl.innerHTML = `<p style="color:var(--text-muted); font-size:0.9rem; margin:0;">Complete milestones in your roadmap or projects to track recent activity here.</p>`;
    } else {
      recentEl.innerHTML = progress.recent_activity
        .slice(0, 5)
        .map(
          (act) => `
          <div style="display:flex; align-items:center; gap:0.65rem; font-size:0.88rem; padding: 0.55rem 0.7rem; background:var(--bg-page); border-radius:var(--radius-sm);">
            <i data-lucide="${act.type === "project" ? "folder-check" : "check-circle-2"}" width="16" height="16" style="color:var(--success); flex-shrink:0;"></i>
            <span style="flex:1;">${escapeHtml(act.title)}</span>
            ${act.semester ? `<span class="badge badge-neutral">Sem ${escapeHtml(act.semester)}</span>` : ""}
          </div>`
        )
        .join("");
    }

    renderChart(progress.semester_breakdown);
  } catch (err) {
    showToast(err.message || "Failed to load dashboard data.", "error");
  }

  refreshIcons();
});
