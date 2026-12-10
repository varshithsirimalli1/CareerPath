import { apiRequest, fetchCareersCached } from "./api.js";
import { escapeHtml, initAppShell, refreshIcons, setButtonLoading, showToast } from "./ui.js";

function renderComparison(data) {
  const container = document.getElementById("compare-result");
  container.classList.remove("hidden");
  container.innerHTML = `
    <div class="card" style="margin-bottom:1.25rem;">
      <h2>${escapeHtml(data.career_a)} vs ${escapeHtml(data.career_b)}</h2>
      <p style="color:var(--text-secondary);">${escapeHtml(data.summary)}</p>
      <div class="alert alert-info" style="margin-bottom:0;">
        <div><strong>Fit for Your Profile:</strong> ${escapeHtml(data.suitability_for_profile)}</div>
      </div>
    </div>

    <div class="card" style="margin-bottom:1.25rem; overflow-x:auto;">
      <h3 style="margin-bottom:0.85rem;">Side-by-Side Comparison</h3>
      <table style="width:100%; border-collapse:collapse; font-size:0.9rem;">
        <thead>
          <tr style="background:var(--bg-subtle); text-align:left;">
            <th style="padding:0.75rem; border-bottom:1px solid var(--border-light);">Dimension</th>
            <th style="padding:0.75rem; border-bottom:1px solid var(--border-light);">${escapeHtml(data.career_a)}</th>
            <th style="padding:0.75rem; border-bottom:1px solid var(--border-light);">${escapeHtml(data.career_b)}</th>
          </tr>
        </thead>
        <tbody>
          ${(data.comparison_matrix || [])
            .map(
              (row) => `
            <tr>
              <td style="padding:0.75rem; border-bottom:1px solid var(--border-light); font-weight:600;">${escapeHtml(row.dimension)}</td>
              <td style="padding:0.75rem; border-bottom:1px solid var(--border-light); color:var(--text-secondary);">${escapeHtml(row.career_a_detail)}</td>
              <td style="padding:0.75rem; border-bottom:1px solid var(--border-light); color:var(--text-secondary);">${escapeHtml(row.career_b_detail)}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>

    <div class="dashboard-grid">
      <div class="card">
        <h3>Learning Sequence: ${escapeHtml(data.career_a)}</h3>
        <ol style="padding-left:1.2rem; color:var(--text-secondary); font-size:0.9rem;">
          ${(data.learning_sequence_a || []).map((s) => `<li>${escapeHtml(s)}</li>`).join("")}
        </ol>
      </div>
      <div class="card">
        <h3>Learning Sequence: ${escapeHtml(data.career_b)}</h3>
        <ol style="padding-left:1.2rem; color:var(--text-secondary); font-size:0.9rem;">
          ${(data.learning_sequence_b || []).map((s) => `<li>${escapeHtml(s)}</li>`).join("")}
        </ol>
      </div>
    </div>

    <div class="card" style="margin-top:1.25rem;">
      <p><strong>Project Differences:</strong> ${escapeHtml(data.project_differences)}</p>
      <p><strong>Relevant B.Tech Subjects:</strong> ${escapeHtml(data.relevant_subjects)}</p>
      <p style="margin-bottom:0; color:var(--text-muted); font-size:0.88rem;"><strong>Note:</strong> ${escapeHtml(data.recommendation_note)}</p>
    </div>
  `;
}

document.addEventListener("DOMContentLoaded", async () => {
  const selectA = document.getElementById("career-a");
  const selectB = document.getElementById("career-b");

  const shellPromise = initAppShell("compare", { requireProfile: true });
  const careersPromise = fetchCareersCached().catch((err) => {
    showToast(err.message || "Failed to load careers.", "error");
    return [];
  });

  const [ctx, careers] = await Promise.all([shellPromise, careersPromise]);
  if (!ctx) return;

  if (careers.length > 0) {
    const opts = careers
      .map((c) => `<option value="${escapeHtml(c.id)}">${escapeHtml(c.title)} (${escapeHtml(c.category)})</option>`)
      .join("");
    selectA.innerHTML = opts;
    selectB.innerHTML = opts;
    if (careers.length > 1) {
      const py = careers.find((c) => c.id === "python-developer");
      const jv = careers.find((c) => c.id === "java-developer");
      selectA.value = py ? py.id : careers[0].id;
      selectB.value = jv ? jv.id : careers[1].id;
    }
  }

  document.getElementById("compare-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errBox = document.getElementById("compare-error");
    const btn = document.getElementById("compare-submit-btn");
    errBox.classList.add("hidden");

    if (selectA.value === selectB.value) {
      errBox.textContent = "Please choose two different career paths to compare.";
      errBox.classList.remove("hidden");
      return;
    }

    setButtonLoading(btn, true, "Comparing...");
    try {
      const result = await apiRequest("/api/ai/compare-careers", {
        method: "POST",
        body: { career_a_id: selectA.value, career_b_id: selectB.value },
      });
      renderComparison(result);
    } catch (err) {
      errBox.textContent = err.message || "Comparison failed.";
      errBox.classList.remove("hidden");
    } finally {
      setButtonLoading(btn, false);
    }
  });

  refreshIcons();
});
