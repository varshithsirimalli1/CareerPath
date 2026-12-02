import { apiRequest } from "./api.js";
import { escapeHtml, refreshIcons } from "./ui.js";

const FALLBACK_CATEGORIES = [
  {
    category: "Software Engineering",
    icon: "code-2",
    description: "Build web, mobile, and scalable backend software systems with strong DSA and engineering foundations.",
    subcategories: ["Software Engineer", "Full Stack Developer", "Frontend Developer", "Backend Developer", "Mobile Application Developer", "Java Developer", "Python Developer", "C++ Developer"],
  },
  {
    category: "Data and Analytics",
    icon: "bar-chart-3",
    description: "Turn raw data into business decisions, predictive models, and production AI pipelines.",
    subcategories: ["Data Analyst", "Data Scientist", "Data Engineer", "Business Intelligence Analyst", "Machine Learning Engineer", "AI Engineer"],
  },
  {
    category: "Competitive Examinations",
    icon: "graduation-cap",
    description: "Branch-aligned GATE preparation emphasizing Engineering Math, core subjects, and PYQ mastery.",
    subcategories: ["GATE CSE", "GATE ECE", "GATE EEE", "GATE Mechanical Engineering", "GATE Civil Engineering"],
  },
  {
    category: "Emerging Technologies",
    icon: "cpu",
    description: "Specialize in AI, Cybersecurity, Cloud Computing, DevOps, and Blockchain engineering.",
    subcategories: ["Artificial Intelligence", "Machine Learning", "Cybersecurity", "Cloud Computing", "DevOps Engineering", "Blockchain Development"],
  },
  {
    category: "Government and Higher Education",
    icon: "landmark",
    description: "Plan for PSU technical exams, M.Tech admissions, or MS/PhD research profiles.",
    subcategories: ["Government Technical Examinations", "M.Tech Preparation", "Research and Higher Studies"],
  },
];

const CATEGORY_META = {
  "Software Engineering": { icon: "code-2", desc: "Build web, mobile, and backend software systems with strong engineering fundamentals." },
  "Data and Analytics": { icon: "bar-chart-3", desc: "Analyze data, build predictive ML models, and engineer production AI pipelines." },
  "Competitive Examinations": { icon: "graduation-cap", desc: "Branch-specific GATE roadmaps focused on core engineering subjects and PYQs." },
  "Emerging Technologies": { icon: "sparkles", desc: "Develop deep specialization in AI, Security, Cloud, DevOps, and Blockchain." },
  "Government and Higher Education": { icon: "landmark", desc: "Structured plans for technical government exams, M.Tech, and academic research." },
};

async function loadLandingCategories() {
  const grid = document.getElementById("landing-categories-grid");
  if (!grid) return;

  let grouped = null;
  try {
    const careers = await apiRequest("/api/careers");
    if (Array.isArray(careers) && careers.length > 0) {
      const map = new Map();
      for (const c of careers) {
        if (!map.has(c.category)) map.set(c.category, []);
        map.get(c.category).push(c);
      }
      grouped = Array.from(map.entries()).map(([category, items]) => ({
        category,
        icon: CATEGORY_META[category]?.icon || "compass",
        description: CATEGORY_META[category]?.desc || items[0].description,
        items,
      }));
    }
  } catch {
    // Graceful fallback to static preview catalog when backend isn't reachable on static preview
  }

  if (!grouped) {
    grouped = FALLBACK_CATEGORIES.map((cat) => ({
      category: cat.category,
      icon: cat.icon,
      description: cat.description,
      items: cat.subcategories.map((title) => ({
        id: title.toLowerCase().replace(/[^a-z0-9]+/g, "-"),
        title,
      })),
    }));
  }

  grid.innerHTML = grouped
    .map((group, idx) => {
      const visibleItems = group.items.slice(0, 4);
      const extraItems = group.items.slice(4);
      return `
      <div class="card category-preview-card">
        <div>
          <div class="feature-icon-box"><i data-lucide="${escapeHtml(group.icon)}" width="22" height="22"></i></div>
          <h3>${escapeHtml(group.category)}</h3>
          <p style="color: var(--text-secondary); font-size: 0.9rem;">${escapeHtml(group.description)}</p>
          <div class="tag-cloud">
            ${visibleItems
              .map(
                (item) =>
                  `<a href="/careers.html?career=${encodeURIComponent(item.id)}" class="tag-pill">${escapeHtml(item.title)}</a>`
              )
              .join("")}
            <span class="hidden extra-tags-${idx}" style="display: contents;">
              ${extraItems
                .map(
                  (item) =>
                    `<a href="/careers.html?career=${encodeURIComponent(item.id)}" class="tag-pill">${escapeHtml(item.title)}</a>`
                )
                .join("")}
            </span>
          </div>
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center; gap: 0.5rem;">
          ${
            extraItems.length > 0
              ? `<button type="button" class="btn btn-ghost btn-sm toggle-subcats-btn" data-idx="${idx}">+${extraItems.length} more</button>`
              : `<span></span>`
          }
          <a href="/careers.html?category=${encodeURIComponent(group.category)}" class="btn btn-secondary btn-sm">
            Explore <i data-lucide="arrow-right" width="14" height="14"></i>
          </a>
        </div>
      </div>`;
    })
    .join("");

  grid.querySelectorAll(".toggle-subcats-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = btn.dataset.idx;
      const extra = grid.querySelector(`.extra-tags-${idx}`);
      if (!extra) return;
      const isHidden = extra.classList.contains("hidden");
      extra.classList.toggle("hidden");
      btn.textContent = isHidden ? "Show less" : `+${extra.querySelectorAll("a").length} more`;
    });
  });

  refreshIcons();
}

function initFaqAccordion() {
  document.querySelectorAll("#faq-list .faq-question").forEach((btn) => {
    btn.addEventListener("click", () => {
      const answer = btn.nextElementSibling;
      if (answer) {
        answer.classList.toggle("hidden");
      }
    });
  });
}

async function checkExistingSession() {
  try {
    const res = await apiRequest("/api/auth/me");
    if (res?.user) {
      const loginLink = document.getElementById("nav-login-link");
      const ctaLink = document.getElementById("nav-cta-link");
      if (loginLink) {
        loginLink.textContent = "Dashboard";
        loginLink.href = "/dashboard.html";
      }
      if (ctaLink) {
        ctaLink.textContent = "Open Workspace";
        ctaLink.href = "/dashboard.html";
      }
    }
  } catch {
    // Guest visitor
  }
}

document.addEventListener("DOMContentLoaded", () => {
  refreshIcons();
  initFaqAccordion();
  loadLandingCategories();
  checkExistingSession();
});
