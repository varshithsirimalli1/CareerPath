import { apiRequest } from "./api.js";
import { escapeHtml, initAppShell, refreshIcons, setButtonLoading, showToast } from "./ui.js";

let roadmapsList = [];
let activeRoadmap = null;
let completedSet = new Set();

function renderTimeline() {
  const container = document.getElementById("tab-timeline");
  const stages = activeRoadmap?.roadmap_json?.roadmap || [];
  if (stages.length === 0) {
    container.innerHTML = `<p>No semester stages found.</p>`;
    return;
  }

  container.innerHTML = `
    <div class="timeline-list">
      ${stages
        .map((stage, idx) => {
          const milestones = stage.milestones || [];
          const doneCount = milestones.filter((m) => completedSet.has(m.id)).length;
          const isOpen = idx === 0;
          return `
          <div class="semester-card">
            <button type="button" class="semester-header" data-sem-idx="${idx}">
              <div>
                <div style="display:flex; align-items:center; gap:0.6rem; flex-wrap:wrap;">
                  <span class="badge">Semester ${escapeHtml(stage.semester)}</span>
                  <strong style="font-size:1.05rem;">${escapeHtml(stage.title)}</strong>
                </div>
                <div style="font-size:0.83rem; color:var(--text-muted); margin-top:0.25rem;">
                  ${doneCount} / ${milestones.length} milestones completed · ${(stage.skills || []).slice(0, 3).map(escapeHtml).join(", ")}
                </div>
              </div>
              <i data-lucide="chevron-down" width="18" height="18"></i>
            </button>
            <div class="semester-body ${isOpen ? "" : "hidden"}" id="sem-body-${idx}">
              <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap:1rem; padding-top:1rem;">
                <div>
                  <h4 style="font-size:0.88rem; color:var(--text-muted); text-transform:uppercase;">Objectives</h4>
                  <ul style="padding-left:1.1rem; font-size:0.9rem; margin:0;">
                    ${(stage.objectives || []).map((o) => `<li>${escapeHtml(o)}</li>`).join("")}
                  </ul>
                </div>
                <div>
                  <h4 style="font-size:0.88rem; color:var(--text-muted); text-transform:uppercase;">Topics to Study</h4>
                  <ul style="padding-left:1.1rem; font-size:0.9rem; margin:0;">
                    ${(stage.topics || []).map((t) => `<li>${escapeHtml(t)}</li>`).join("")}
                  </ul>
                </div>
                <div>
                  <h4 style="font-size:0.88rem; color:var(--text-muted); text-transform:uppercase;">Skills &amp; Mini-Projects</h4>
                  <div class="tag-cloud" style="margin-top:0.3rem;">
                    ${(stage.skills || []).map((s) => `<span class="tag-pill">${escapeHtml(s)}</span>`).join("")}
                  </div>
                  ${(stage.projects || []).length ? `<ul style="padding-left:1.1rem; font-size:0.86rem; color:var(--text-secondary); margin:0;">${stage.projects.map((p) => `<li>${escapeHtml(p)}</li>`).join("")}</ul>` : ""}
                </div>
              </div>

              <div style="margin-top:1.2rem;">
                <h4 style="font-size:0.9rem;">Learning Milestones (Check off as you complete)</h4>
                ${milestones
                  .map((ms) => {
                    const checked = completedSet.has(ms.id);
                    return `
                    <label class="milestone-row ${checked ? "completed" : ""}">
                      <input type="checkbox" class="milestone-checkbox" data-milestone-id="${escapeHtml(ms.id)}" ${checked ? "checked" : ""} />
                      <div>
                        <div style="font-weight:600; font-size:0.92rem;">${escapeHtml(ms.title)}</div>
                        <div style="font-size:0.84rem; color:var(--text-secondary);">${escapeHtml(ms.description)}</div>
                      </div>
                    </label>`;
                  })
                  .join("")}
              </div>
            </div>
          </div>`;
        })
        .join("")}
    </div>`;

  container.querySelectorAll(".semester-header").forEach((btn) => {
    btn.addEventListener("click", () => {
      const body = document.getElementById(`sem-body-${btn.dataset.semIdx}`);
      if (body) body.classList.toggle("hidden");
    });
  });

  container.querySelectorAll(".milestone-checkbox").forEach((cb) => {
    cb.addEventListener("change", async () => {
      const milestoneId = cb.dataset.milestoneId;
      const isCompleted = cb.checked;
      cb.disabled = true;
      try {
        await apiRequest("/api/progress/complete", {
          method: "POST",
          body: {
            roadmap_id: activeRoadmap.id,
            milestone_id: milestoneId,
            is_completed: isCompleted,
          },
        });
        if (isCompleted) completedSet.add(milestoneId);
        else completedSet.delete(milestoneId);
        cb.closest(".milestone-row")?.classList.toggle("completed", isCompleted);
        updateProgressBanner();
        showToast(isCompleted ? "Milestone marked complete!" : "Milestone marked incomplete.", "success");
      } catch (err) {
        cb.checked = !isCompleted;
        showToast(err.message || "Could not update milestone.", "error");
      } finally {
        cb.disabled = false;
      }
    });
  });
}

function renderOverview() {
  const rj = activeRoadmap.roadmap_json || {};
  document.getElementById("tab-overview").innerHTML = `
    <div class="grid-2" style="display:grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap:1.25rem;">
      <div class="card">
        <h3>Career Overview</h3>
        <p style="color:var(--text-secondary);">${escapeHtml(rj.career_overview)}</p>
        <h4 style="margin-top:1rem;">What Professionals Actually Do</h4>
        <ul style="padding-left:1.2rem; color:var(--text-secondary); font-size:0.92rem;">
          ${(rj.what_professionals_do || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
        </ul>
        <h4 style="margin-top:1rem;">Opportunities</h4>
        <ul style="padding-left:1.2rem; color:var(--text-secondary); font-size:0.92rem;">
          ${(rj.career_opportunities || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
        </ul>
      </div>

      <div class="card">
        <h3>Primary Language Recommendation</h3>
        <div class="alert alert-info" style="margin-top:0.5rem;">
          <div>
            <strong>Recommended Focus: ${escapeHtml(rj.recommended_primary_language)}</strong>
            <div style="font-size:0.88rem; margin-top:0.25rem;">${escapeHtml(rj.language_reason)}</div>
          </div>
        </div>
        <h4>What to Learn First</h4>
        <ul style="padding-left:1.2rem; color:var(--text-secondary); font-size:0.92rem;">
          ${(rj.what_to_learn_first || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
        </ul>
        <h4>What to Learn Next</h4>
        <ul style="padding-left:1.2rem; color:var(--text-secondary); font-size:0.92rem;">
          ${(rj.what_to_learn_next || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("")}
        </ul>
        <div style="margin-top:1rem; padding:0.85rem; background:var(--bg-page); border-radius:var(--radius-sm); font-size:0.84rem; color:var(--text-muted);">
          <strong>Estimated Timeline:</strong> ${escapeHtml(rj.estimated_preparation_timeline)}<br/>
          ${escapeHtml(rj.disclaimer)}
        </div>
      </div>
    </div>`;
}

function renderSkills() {
  const skills = activeRoadmap.roadmap_json?.skills || [];
  document.getElementById("tab-skills").innerHTML = `
    <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap:1.15rem;">
      ${skills
        .map(
          (sk) => `
        <div class="card">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; margin-bottom:0.5rem;">
            <h3 style="margin:0; font-size:1.08rem;">${escapeHtml(sk.name)}</h3>
            <span class="badge ${sk.priority === "High" ? "badge-danger" : sk.priority === "Medium" ? "badge-warning" : "badge-neutral"}">${escapeHtml(sk.priority)} Priority</span>
          </div>
          <div style="font-size:0.8rem; color:var(--text-muted); margin-bottom:0.65rem;">Expected Period: ${escapeHtml(sk.estimated_duration)}</div>
          <p style="font-size:0.9rem; color:var(--text-secondary);">${escapeHtml(sk.reason)}</p>
          <div style="font-size:0.86rem; margin-bottom:0.5rem;"><strong>Prerequisites:</strong> ${sk.prerequisites?.length ? escapeHtml(sk.prerequisites.join(", ")) : "None"}</div>
          <div style="font-size:0.86rem; margin-bottom:0.5rem;"><strong>Topics:</strong> ${escapeHtml((sk.topics || []).join(", "))}</div>
          <div style="font-size:0.86rem; margin-bottom:0.5rem;"><strong>Practice Exercises:</strong>
            <ul style="padding-left:1.1rem; margin:0.25rem 0;">${(sk.practical_exercises || []).map((ex) => `<li>${escapeHtml(ex)}</li>`).join("")}</ul>
          </div>
          <div style="font-size:0.84rem; background:var(--bg-page); padding:0.65rem; border-radius:var(--radius-sm);">
            <strong>How to Evaluate:</strong> ${escapeHtml(sk.evaluation_criteria)}
          </div>
        </div>`
        )
        .join("")}
    </div>`;
}

function renderResourcesAndPrep() {
  const rj = activeRoadmap.roadmap_json || {};
  const prep = rj.internship_preparation || {};

  document.getElementById("tab-resources").innerHTML = `
    <div style="display:flex; flex-direction:column; gap:1.25rem;">
      <div class="card">
        <h3>Recommended Learning Resources</h3>
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap:0.9rem; margin-top:0.85rem;">
          ${(rj.resources || [])
            .map(
              (res) => `
            <div style="border:1px solid var(--border-light); border-radius:var(--radius-sm); padding:1rem;">
              <div style="display:flex; justify-content:space-between; gap:0.5rem; margin-bottom:0.4rem;">
                <span class="badge badge-neutral">${escapeHtml(res.category)}</span>
                <span class="badge ${res.cost_type === "Free" ? "badge-success" : "badge-warning"}">${escapeHtml(res.cost_type)}</span>
              </div>
              <div style="font-weight:700; font-size:0.95rem;">${escapeHtml(res.title)}</div>
              <div style="font-size:0.82rem; color:var(--text-muted); margin-bottom:0.45rem;">${escapeHtml(res.platform)}</div>
              <p style="font-size:0.85rem; color:var(--text-secondary); margin-bottom:0.5rem;">${escapeHtml(res.why_useful)}</p>
              ${res.url ? `<a href="${escapeHtml(res.url)}" target="_blank" rel="noopener noreferrer" style="font-size:0.84rem; color:var(--brand-primary); font-weight:600;">Visit Resource ↗</a>` : ""}
            </div>`
            )
            .join("")}
        </div>
      </div>

      <div class="card">
        <h3>Realistic Weekly Learning Plan</h3>
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap:0.85rem; margin-top:0.75rem;">
          ${(rj.weekly_plan || [])
            .map(
              (w) => `
            <div style="background:var(--bg-page); border:1px solid var(--border-light); border-radius:var(--radius-sm); padding:0.9rem;">
              <div style="display:flex; justify-content:space-between; font-size:0.8rem; font-weight:700; color:var(--brand-primary);">
                <span>${escapeHtml(w.day_or_block)}</span>
                <span>${escapeHtml(w.duration_hours)} hrs</span>
              </div>
              <div style="font-weight:600; margin:0.25rem 0;">${escapeHtml(w.focus_area)}</div>
              <div style="font-size:0.85rem; color:var(--text-secondary);">${escapeHtml(w.activity)}</div>
              <span class="badge badge-neutral" style="margin-top:0.45rem;">${escapeHtml(w.session_type)}</span>
            </div>`
            )
            .join("")}
        </div>
      </div>

      <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap:1.25rem;">
        <div class="card">
          <h3>Internship &amp; Placement Preparation</h3>
          <p style="font-size:0.88rem; color:var(--text-muted);">Suggested Timeline: ${escapeHtml(prep.timeline || "")}</p>
          <p><strong>Skills Needed Before Applying:</strong></p>
          <ul style="padding-left:1.1rem; font-size:0.89rem; color:var(--text-secondary);">${(prep.skills_needed_before_applying || []).map((x) => `<li>${escapeHtml(x)}</li>`).join("")}</ul>
          <p><strong>Resume &amp; GitHub Expectations:</strong></p>
          <ul style="padding-left:1.1rem; font-size:0.89rem; color:var(--text-secondary);">${[...(prep.resume_milestones || []), ...(prep.github_expectations || [])].map((x) => `<li>${escapeHtml(x)}</li>`).join("")}</ul>
          <p><strong>Interview &amp; Communication Prep:</strong></p>
          <ul style="padding-left:1.1rem; font-size:0.89rem; color:var(--text-secondary);">${[...(prep.interview_preparation || []), ...(prep.communication_skills || [])].map((x) => `<li>${escapeHtml(x)}</li>`).join("")}</ul>
        </div>

        <div class="card">
          <h3>Common Mistakes to Avoid</h3>
          <div style="display:flex; flex-direction:column; gap:0.85rem; margin-top:0.65rem;">
            ${(rj.common_mistakes || [])
              .map(
                (m) => `
              <div style="border-left:3px solid var(--warning); padding-left:0.85rem;">
                <div style="font-weight:700; font-size:0.93rem;">${escapeHtml(m.mistake)}</div>
                <div style="font-size:0.84rem; color:var(--text-secondary);">Why: ${escapeHtml(m.why_it_happens)}</div>
                <div style="font-size:0.84rem; color:#047857; margin-top:0.2rem;"><strong>Avoid it:</strong> ${escapeHtml(m.how_to_avoid)}</div>
              </div>`
              )
              .join("")}
          </div>
          <h4 style="margin-top:1.25rem;">Immediate Next Steps</h4>
          <ol style="padding-left:1.2rem; font-size:0.9rem; color:var(--text-secondary); margin:0;">
            ${(rj.next_steps || []).map((s) => `<li>${escapeHtml(s)}</li>`).join("")}
          </ol>
        </div>
      </div>
    </div>`;
}

function updateProgressBanner() {
  const stages = activeRoadmap?.roadmap_json?.roadmap || [];
  let total = 0;
  let done = 0;
  for (const st of stages) {
    for (const ms of st.milestones || []) {
      total += 1;
      if (completedSet.has(ms.id)) done += 1;
    }
  }
  const pct = total > 0 ? Math.round((done / total) * 1000) / 10 : 0;
  document.getElementById("roadmap-progress-label").textContent = `${pct}% (${done} / ${total})`;
  document.getElementById("roadmap-progress-fill").style.width = `${pct}%`;
}

async function loadSelectedRoadmap(roadmap) {
  activeRoadmap = roadmap;
  const rj = roadmap.roadmap_json || {};
  document.getElementById("roadmap-title").textContent = rj.career_title || "Your Career Roadmap";
  document.getElementById("roadmap-version-badge").textContent = `v${roadmap.version} (${roadmap.status})`;
  document.getElementById("roadmap-subtitle").textContent = rj.estimated_preparation_timeline || "";
  document.getElementById("primary-lang-badge").textContent = `Primary: ${rj.recommended_primary_language || "—"}`;
  document.getElementById("timeline-badge").textContent = `${(rj.roadmap || []).length} Semester Stages`;

  const noteBanner = document.getElementById("modification-note-banner");
  if (roadmap.modification_note) {
    noteBanner.textContent = `Revised based on request: "${roadmap.modification_note}"`;
    noteBanner.classList.remove("hidden");
  } else {
    noteBanner.classList.add("hidden");
  }

  const prog = await apiRequest(`/api/progress?roadmap_id=${encodeURIComponent(roadmap.id)}`);
  completedSet = new Set(prog.completed_milestone_ids || []);
  updateProgressBanner();

  renderTimeline();
  renderOverview();
  renderSkills();
  renderResourcesAndPrep();
  refreshIcons();
}

document.addEventListener("DOMContentLoaded", async () => {
  const shellPromise = initAppShell("roadmap", { requireProfile: true });
  const roadmapsPromise = apiRequest("/api/roadmaps").catch(() => null);
  const progressPromise = apiRequest("/api/progress").catch(() => null);

  const ctx = await shellPromise;
  if (!ctx) return;

  try {
    roadmapsList = await roadmapsPromise.then((r) => r ?? apiRequest("/api/roadmaps"));
    if (roadmapsList.length === 0) {
      document.getElementById("roadmap-empty").classList.remove("hidden");
      refreshIcons();
      return;
    }

    document.getElementById("roadmap-workspace").classList.remove("hidden");

    const params = new URLSearchParams(window.location.search);
    const paramId = params.get("id");
    const initial =
      roadmapsList.find((r) => r.id === paramId) ||
      roadmapsList.find((r) => r.status === "active") ||
      roadmapsList[0];

    const versionSelect = document.getElementById("version-selector");
    versionSelect.innerHTML = roadmapsList
      .map(
        (r) =>
          `<option value="${escapeHtml(r.id)}">v${r.version} — ${escapeHtml(r.roadmap_json?.career_title || "Roadmap")} (${escapeHtml(r.status)})</option>`
      )
      .join("");
    versionSelect.value = initial.id;

    versionSelect.addEventListener("change", async () => {
      const target = roadmapsList.find((r) => r.id === versionSelect.value);
      if (target) {
        await loadSelectedRoadmap(target);
      }
    });

    const preloadedProg = initial.status === "active" ? await progressPromise : null;
    if (preloadedProg && preloadedProg.roadmap_id === initial.id) {
      activeRoadmap = initial;
      const rj = initial.roadmap_json || {};
      document.getElementById("roadmap-title").textContent = rj.career_title || "Your Career Roadmap";
      document.getElementById("roadmap-version-badge").textContent = `v${initial.version} (${initial.status})`;
      document.getElementById("roadmap-subtitle").textContent = rj.estimated_preparation_timeline || "";
      document.getElementById("primary-lang-badge").textContent = `Primary: ${rj.recommended_primary_language || "—"}`;
      document.getElementById("timeline-badge").textContent = `${(rj.roadmap || []).length} Semester Stages`;
      const noteBanner = document.getElementById("modification-note-banner");
      if (initial.modification_note) {
        noteBanner.textContent = `Revised based on request: "${initial.modification_note}"`;
        noteBanner.classList.remove("hidden");
      } else {
        noteBanner.classList.add("hidden");
      }
      completedSet = new Set(preloadedProg.completed_milestone_ids || []);
      updateProgressBanner();
      renderTimeline();
      renderOverview();
      renderSkills();
      renderResourcesAndPrep();
      refreshIcons();
    } else {
      await loadSelectedRoadmap(initial);
    }
  } catch (err) {
    showToast(err.message || "Failed to load roadmap.", "error");
  }

  // Tabs
  document.querySelectorAll("#roadmap-tabs .tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#roadmap-tabs .tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const tab = btn.dataset.tab;
      ["timeline", "overview", "skills", "resources"].forEach((t) => {
        document.getElementById(`tab-${t}`).classList.toggle("hidden", t !== tab);
      });
    });
  });

  // Modify Modal
  const modifyModal = document.getElementById("modify-modal");
  document.getElementById("open-modify-btn").addEventListener("click", () => {
    if (!activeRoadmap) {
      showToast("Generate a roadmap first.", "warning");
      return;
    }
    modifyModal.classList.remove("hidden");
  });
  const closeMod = () => modifyModal.classList.add("hidden");
  document.getElementById("close-modify-modal").addEventListener("click", closeMod);
  document.getElementById("cancel-modify-btn").addEventListener("click", closeMod);

  document.querySelectorAll("#modify-presets .choice-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.getElementById("modification_request").value = chip.dataset.text;
    });
  });

  document.getElementById("modify-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errBox = document.getElementById("modify-error");
    const submitBtn = document.getElementById("submit-modify-btn");
    const reqText = document.getElementById("modification_request").value.trim();
    errBox.classList.add("hidden");

    setButtonLoading(submitBtn, true, "Revising Roadmap...");
    try {
      const revised = await apiRequest("/api/ai/modify-roadmap", {
        method: "POST",
        body: {
          roadmap_id: activeRoadmap.id,
          modification_request: reqText,
        },
      });
      showToast(`Created revised roadmap v${revised.version}!`, "success");
      window.location.href = `/roadmap.html?id=${encodeURIComponent(revised.id)}`;
    } catch (err) {
      errBox.textContent = err.message || "Failed to modify roadmap.";
      errBox.classList.remove("hidden");
      setButtonLoading(submitBtn, false);
    }
  });

  refreshIcons();
});
