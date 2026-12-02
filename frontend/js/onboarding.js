import { apiRequest } from "./api.js";
import { escapeHtml, refreshIcons, setButtonLoading } from "./ui.js";

let currentStep = 1;
const TOTAL_STEPS = 4;
let careerCatalog = [];
const selectedInterests = new Set();
const selectedLanguages = new Set();

const alertEl = document.getElementById("onboarding-alert");
const prevBtn = document.getElementById("prev-step-btn");
const nextBtn = document.getElementById("next-step-btn");
const submitBtn = document.getElementById("submit-onboarding-btn");
const stepCounter = document.getElementById("step-counter");

function showError(msg) {
  alertEl.textContent = msg;
  alertEl.className = "alert alert-error";
}

function clearError() {
  alertEl.className = "alert hidden";
  alertEl.textContent = "";
}

function updateWizardUI() {
  clearError();
  document.querySelectorAll(".wizard-step").forEach((el) => {
    el.classList.toggle("hidden", Number(el.dataset.step) !== currentStep);
  });

  document.querySelectorAll("#step-indicators .step-pill").forEach((pill) => {
    const s = Number(pill.dataset.step);
    pill.classList.toggle("active", s === currentStep);
    pill.classList.toggle("done", s < currentStep);
  });

  prevBtn.classList.toggle("hidden", currentStep === 1);
  nextBtn.classList.toggle("hidden", currentStep === TOTAL_STEPS);
  submitBtn.classList.toggle("hidden", currentStep !== TOTAL_STEPS);
  stepCounter.textContent = `Step ${currentStep} of ${TOTAL_STEPS}`;
}

function getAllInterests() {
  const result = Array.from(selectedInterests);
  const custom = document.getElementById("custom_interest").value.trim();
  if (custom) {
    for (const part of custom.split(",")) {
      const cleaned = part.trim();
      if (cleaned && !result.includes(cleaned)) result.push(cleaned);
    }
  }
  return result;
}

function validateStep(step) {
  if (step === 1) {
    const name = document.getElementById("student_name").value.trim();
    const branch = document.getElementById("engineering_branch").value;
    const year = document.getElementById("academic_year").value;
    if (name.length < 2) {
      showError("Please enter your full name (at least 2 characters).");
      return false;
    }
    if (!branch) {
      showError("Please select your B.Tech engineering branch.");
      return false;
    }
    if (!year) {
      showError("Please select your current academic year.");
      return false;
    }
  } else if (step === 2) {
    const goal = document.getElementById("career_goal").value;
    if (!goal) {
      showError("Please choose a target career goal.");
      return false;
    }
    if (getAllInterests().length === 0) {
      showError("Please select or enter at least one main interest.");
      return false;
    }
  }
  return true;
}

function setupChips(containerId, targetSet, exclusiveNone = false) {
  const container = document.getElementById(containerId);
  if (!container) return;
  container.querySelectorAll(".choice-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const val = chip.dataset.value;
      if (exclusiveNone && val === "None yet") {
        targetSet.clear();
        container.querySelectorAll(".choice-chip").forEach((c) => c.classList.remove("selected"));
        chip.classList.add("selected");
        targetSet.add(val);
        return;
      }
      if (exclusiveNone && targetSet.has("None yet")) {
        targetSet.delete("None yet");
        container.querySelector('[data-value="None yet"]')?.classList.remove("selected");
      }
      if (targetSet.has(val)) {
        targetSet.delete(val);
        chip.classList.remove("selected");
      } else {
        targetSet.add(val);
        chip.classList.add("selected");
      }
    });
  });
}

function syncChipSelections(containerId, values, targetSet) {
  const container = document.getElementById(containerId);
  if (!container) return;
  targetSet.clear();
  const normalized = new Set((values || []).map((v) => v.toLowerCase()));
  container.querySelectorAll(".choice-chip").forEach((chip) => {
    const matched = normalized.has(chip.dataset.value.toLowerCase());
    chip.classList.toggle("selected", matched);
    if (matched) targetSet.add(chip.dataset.value);
  });
}

async function loadCareersDropdown(preselectIdOrTitle) {
  const select = document.getElementById("career_goal");
  const preview = document.getElementById("career-goal-preview");
  try {
    careerCatalog = await apiRequest("/api/careers");
    const byCategory = new Map();
    for (const c of careerCatalog) {
      if (!byCategory.has(c.category)) byCategory.set(c.category, []);
      byCategory.get(c.category).push(c);
    }

    select.innerHTML = `<option value="">Select a career goal...</option>`;
    for (const [cat, items] of byCategory.entries()) {
      const optgroup = document.createElement("optgroup");
      optgroup.label = cat;
      for (const item of items) {
        const opt = document.createElement("option");
        opt.value = item.title;
        opt.dataset.careerId = item.id;
        opt.textContent = item.title;
        optgroup.appendChild(opt);
      }
      select.appendChild(optgroup);
    }

    if (preselectIdOrTitle) {
      const match = careerCatalog.find(
        (c) =>
          c.id === preselectIdOrTitle ||
          c.title.toLowerCase() === preselectIdOrTitle.toLowerCase()
      );
      if (match) {
        select.value = match.title;
        updateCareerPreview(match.title);
      }
    }

    select.addEventListener("change", () => updateCareerPreview(select.value));
  } catch (err) {
    select.innerHTML = `<option value="Software Engineer">Software Engineer</option>`;
    showError("Could not load full career catalog from backend.");
  }

  function updateCareerPreview(title) {
    const item = careerCatalog.find((c) => c.title === title);
    if (!item) {
      preview.classList.add("hidden");
      return;
    }
    preview.innerHTML = `<div><strong>${escapeHtml(item.title)}:</strong> ${escapeHtml(item.description)}<div style="margin-top:0.35rem; font-size:0.82rem;">Key skills: ${escapeHtml(item.required_skills.join(", "))}</div></div>`;
    preview.classList.remove("hidden");
  }
}

document.getElementById("academic_year").addEventListener("change", (e) => {
  const semSelect = document.getElementById("semester");
  const map = { "First Year": "1", "Second Year": "3", "Third Year": "5", "Fourth Year": "7" };
  if (map[e.target.value]) {
    semSelect.value = map[e.target.value];
  }
});

document.getElementById("weekly_learning_hours").addEventListener("input", (e) => {
  document.getElementById("hours-display").textContent = `${e.target.value} hours/week`;
});

prevBtn.addEventListener("click", () => {
  if (currentStep > 1) {
    currentStep -= 1;
    updateWizardUI();
  }
});

nextBtn.addEventListener("click", () => {
  if (validateStep(currentStep) && currentStep < TOTAL_STEPS) {
    currentStep += 1;
    updateWizardUI();
  }
});

document.getElementById("onboarding-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!validateStep(1) || !validateStep(2)) return;

  const knownLangs = Array.from(selectedLanguages).filter((l) => l !== "None yet");
  const payload = {
    student_name: document.getElementById("student_name").value.trim(),
    engineering_branch: document.getElementById("engineering_branch").value,
    academic_year: document.getElementById("academic_year").value,
    semester: Number(document.getElementById("semester").value),
    career_goal: document.getElementById("career_goal").value,
    experience_level: document.getElementById("experience_level").value,
    known_languages: knownLangs,
    technical_skill_level: document.getElementById("technical_skill_level").value,
    preferred_language: document.getElementById("preferred_language").value.trim() || null,
    weekly_learning_hours: Number(document.getElementById("weekly_learning_hours").value),
    interests: getAllInterests(),
    current_challenges: document.getElementById("current_challenges").value.trim() || null,
    learning_approach: document.getElementById("learning_approach").value,
  };

  setButtonLoading(submitBtn, true, "Saving profile...");
  try {
    await apiRequest("/api/profile", { method: "POST", body: payload });
    const matchedCareer = careerCatalog.find((c) => c.title === payload.career_goal);
    const targetUrl = matchedCareer
      ? `/generate.html?career=${encodeURIComponent(matchedCareer.id)}`
      : "/generate.html";
    window.location.href = targetUrl;
  } catch (err) {
    showError(err.message || "Failed to save student profile.");
    setButtonLoading(submitBtn, false);
  }
});

document.addEventListener("DOMContentLoaded", async () => {
  refreshIcons();
  setupChips("interests-chips", selectedInterests, false);
  setupChips("languages-chips", selectedLanguages, true);

  let session;
  try {
    session = await apiRequest("/api/auth/me", { redirectOn401: true });
  } catch {
    return;
  }

  document.getElementById("student_name").value = session.user.name || "";

  const params = new URLSearchParams(window.location.search);
  let preselectCareer = params.get("career") || "";

  try {
    const existingProfile = await apiRequest("/api/profile");
    if (existingProfile) {
      document.getElementById("student_name").value = existingProfile.student_name;
      document.getElementById("engineering_branch").value = existingProfile.engineering_branch;
      document.getElementById("academic_year").value = existingProfile.academic_year;
      document.getElementById("semester").value = String(existingProfile.semester);
      document.getElementById("experience_level").value = existingProfile.experience_level;
      document.getElementById("technical_skill_level").value = existingProfile.technical_skill_level;
      document.getElementById("preferred_language").value = existingProfile.preferred_language || "";
      document.getElementById("weekly_learning_hours").value = String(existingProfile.weekly_learning_hours);
      document.getElementById("hours-display").textContent = `${existingProfile.weekly_learning_hours} hours/week`;
      document.getElementById("learning_approach").value = existingProfile.learning_approach;
      document.getElementById("current_challenges").value = existingProfile.current_challenges || "";
      syncChipSelections("interests-chips", existingProfile.interests, selectedInterests);
      syncChipSelections("languages-chips", existingProfile.known_languages, selectedLanguages);
      if (!preselectCareer) preselectCareer = existingProfile.career_goal;
    }
  } catch {
    // New profile
  }

  await loadCareersDropdown(preselectCareer);
  updateWizardUI();
});
