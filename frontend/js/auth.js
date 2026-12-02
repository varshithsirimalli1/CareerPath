import { apiRequest } from "./api.js";
import { refreshIcons, setButtonLoading } from "./ui.js";

const loginTab = document.getElementById("tab-login");
const registerTab = document.getElementById("tab-register");
const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");
const alertBox = document.getElementById("auth-alert");

function showAlert(message, type = "error") {
  alertBox.textContent = message;
  alertBox.className = `alert alert-${type}`;
}

function clearAlert() {
  alertBox.className = "alert hidden";
  alertBox.textContent = "";
}

function switchMode(mode) {
  clearAlert();
  const isRegister = mode === "register";
  loginTab.classList.toggle("active", !isRegister);
  registerTab.classList.toggle("active", isRegister);
  loginForm.classList.toggle("hidden", isRegister);
  registerForm.classList.toggle("hidden", !isRegister);
}

function routeAfterAuth(user) {
  const params = new URLSearchParams(window.location.search);
  const selectedCareer = params.get("career");
  if (!user.has_profile) {
    window.location.href = selectedCareer
      ? `/onboarding.html?career=${encodeURIComponent(selectedCareer)}`
      : "/onboarding.html";
  } else {
    window.location.href = "/dashboard.html";
  }
}

loginTab.addEventListener("click", () => switchMode("login"));
registerTab.addEventListener("click", () => switchMode("register"));

loginForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearAlert();

  const email = document.getElementById("login-email").value.trim();
  const password = document.getElementById("login-password").value;
  const btn = document.getElementById("login-submit-btn");

  if (!email || !password) {
    showAlert("Please enter both email and password.");
    return;
  }

  setButtonLoading(btn, true, "Signing in...");
  try {
    const res = await apiRequest("/api/auth/login", {
      method: "POST",
      body: { email, password },
    });
    routeAfterAuth(res.user);
  } catch (err) {
    showAlert(err.message || "Unable to sign in.");
    setButtonLoading(btn, false);
  }
});

registerForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  clearAlert();

  const name = document.getElementById("reg-name").value.trim();
  const email = document.getElementById("reg-email").value.trim();
  const password = document.getElementById("reg-password").value;
  const confirm = document.getElementById("reg-confirm").value;
  const btn = document.getElementById("reg-submit-btn");

  if (name.length < 2) {
    showAlert("Please enter your full name (at least 2 characters).");
    return;
  }
  if (password.length < 8 || !/[a-zA-Z]/.test(password) || !/[0-9]/.test(password)) {
    showAlert("Password must be at least 8 characters and contain both letters and numbers.");
    return;
  }
  if (password !== confirm) {
    showAlert("Passwords do not match.");
    return;
  }

  setButtonLoading(btn, true, "Creating account...");
  try {
    const res = await apiRequest("/api/auth/register", {
      method: "POST",
      body: { name, email, password },
    });
    routeAfterAuth(res.user);
  } catch (err) {
    showAlert(err.message || "Unable to create account.");
    setButtonLoading(btn, false);
  }
});

document.addEventListener("DOMContentLoaded", async () => {
  refreshIcons();
  const params = new URLSearchParams(window.location.search);
  if (params.get("mode") === "register") {
    switchMode("register");
  }
  try {
    const session = await apiRequest("/api/auth/me");
    if (session?.user) {
      routeAfterAuth(session.user);
    }
  } catch {
    // Not signed in yet
  }
});
