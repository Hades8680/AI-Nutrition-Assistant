// This service (analysis) and Macros Calculator (accounts, profile, allergies).
// The extension logs in to Macros Calculator directly and sends the token it
// gets to both; this service never sees a password.
const API_BASE = "http://localhost:8000/api";
const MACROS_BASE = "http://localhost:8001/api";

// The same page is the toolbar popup and the side panel. The popup needs its fixed
// 480px (that is what sizes the popup window); anywhere else (side panel, a tab)
// the page follows the available width. See html.sidepanel in popup.css.
(function markLayout() {
  let isPopup = false;
  try {
    isPopup = typeof chrome !== "undefined" && chrome.extension && chrome.extension.getViews
      && chrome.extension.getViews({ type: "popup" }).includes(window);
  } catch (e) { isPopup = false; }
  const asked = new URLSearchParams(location.search).get("view");
  if (asked === "sidepanel" || (!isPopup && asked !== "popup")) {
    document.documentElement.classList.add("sidepanel");
  }
})();

let currentToken = null;
let currentRecipeId = null;
let currentSelectedServing = 1.0;
let cachedRecipeData = null;
let detectedRecipesList = [];
let currentActiveRecipeIndex = 0;
let currentAnalysisData = null;
let currentHistoryId = null;
let goalSwapsRequest = 0; // newest request wins when recipes are switched quickly

// Goal mapping dictionary
const GOAL_NAMES_VN = {
  slow_weight_loss: "Giảm cân chậm",
  moderate_weight_loss: "Giảm cân vừa",
  aggressive_weight_loss: "Giảm cân nhanh",
  weight_loss: "Giảm cân",
  lose_weight: "Giảm cân",
  maintenance: "Duy trì cân nặng",
  maintain_weight: "Duy trì cân nặng",
  slow_weight_gain: "Tăng cân chậm",
  moderate_weight_gain: "Tăng cân vừa",
  weight_gain: "Tăng cân",
  gain_weight: "Tăng cân",
  muscle_gain: "Tăng cơ"
};

// DOM Elements
const authSection = document.getElementById("auth-section");
const mainSection = document.getElementById("main-section");
const notRecipeSection = document.getElementById("not-recipe-section");
const profileDrawer = document.getElementById("profile-drawer");
const historyDrawer = document.getElementById("history-drawer");
const substitutionsDrawer = document.getElementById("substitutions-drawer");

const historyListContainer = document.getElementById("history-list-container");
const historyUserEmail = document.getElementById("history-user-email");
const btnHistory = document.getElementById("btn-history");
const btnCloseHistoryDrawer = document.getElementById("btn-close-history-drawer");

const btnSubstitutions = document.getElementById("btn-substitutions");
const btnCloseSubstitutionsDrawer = document.getElementById("btn-close-substitutions-drawer");
const substitutionsListEl = document.getElementById("substitutions-list");
const shoppingListItemsEl = document.getElementById("shopping-list-items");
const btnCopyShopping = document.getElementById("btn-copy-shopping");
const btnOpenSidepanel = document.getElementById("btn-open-sidepanel");

const multiRecipeBanner = document.getElementById("multi-recipe-banner");
const multiRecipeCountEl = document.getElementById("multi-recipe-count");
const multiRecipeSelect = document.getElementById("multi-recipe-select");

const btnLogMeal = document.getElementById("btn-log-meal");
const mealTypeSelect = document.getElementById("meal-type-select");
const mealLogStatus = document.getElementById("meal-log-status");

const recipeNameEl = document.getElementById("recipe-name");
const servingValEl = document.getElementById("serving-value");
const btnDecServing = document.getElementById("btn-dec-serving");
const btnIncServing = document.getElementById("btn-inc-serving");

const valCalEl = document.getElementById("val-calories");
const valProtEl = document.getElementById("val-protein");
const valCarbEl = document.getElementById("val-carbs");
const valFatEl = document.getElementById("val-fat");

const pctCalEl = document.getElementById("pct-calories");
const pctProtEl = document.getElementById("pct-protein");
const pctCarbEl = document.getElementById("pct-carbs");
const pctFatEl = document.getElementById("pct-fat");

const userGoalLabel = document.getElementById("user-goal-label");
const userCalorieBudget = document.getElementById("user-calorie-budget");
const calorieProgress = document.getElementById("calorie-progress");

const scoreCircle = document.getElementById("score-circle");
const scoreNumber = document.getElementById("score-number");
const scoreTier = document.getElementById("score-tier");
const scoreSubtext = document.getElementById("score-subtext");

const aiExplanation = document.getElementById("ai-explanation");
const aiRecsList = document.getElementById("ai-recommendations-list");

const btnExportJson = document.getElementById("btn-export-json");
const btnExportCsv = document.getElementById("btn-export-csv");
const btnRefresh = document.getElementById("btn-refresh");

// Initialize Popup
document.addEventListener("DOMContentLoaded", async () => {
  setupEventListeners();
  await renderSavedAccounts();

  // Check for Context Menu Quick Analyze Payload
  if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
    try {
      const stored = await chrome.storage.local.get(["quick_analyze_payload"]);
      if (stored.quick_analyze_payload && (Date.now() - stored.quick_analyze_payload.timestamp < 300000)) {
        const quickData = stored.quick_analyze_payload;
        await chrome.storage.local.remove(["quick_analyze_payload"]);
        await checkAuthAndLoad();
        showMain();
        cachedRecipeData = quickData;
        analyzeRecipe(quickData);
        return;
      }
    } catch (e) {
      console.warn("Error reading quick analyze payload:", e);
    }
  }

  await checkAuthAndLoad();
});

function setupEventListeners() {
  document.getElementById("btn-data-center").addEventListener("click", () => {
    if (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.openOptionsPage) chrome.runtime.openOptionsPage();
  });
  document.getElementById("btn-settings").addEventListener("click", () => {
    historyDrawer.classList.add("hidden");
    if (substitutionsDrawer) substitutionsDrawer.classList.add("hidden");
    profileDrawer.classList.remove("hidden");
    loadUserProfileForm();
  });

  document.getElementById("btn-close-drawer").addEventListener("click", () => {
    profileDrawer.classList.add("hidden");
  });

  if (btnHistory) {
    btnHistory.addEventListener("click", () => {
      profileDrawer.classList.add("hidden");
      if (substitutionsDrawer) substitutionsDrawer.classList.add("hidden");
      historyDrawer.classList.remove("hidden");
      if (historyUserEmail) historyUserEmail.innerText = currentUserEmail;
      loadRecipeHistory();
    });
  }

  if (btnCloseHistoryDrawer) {
    btnCloseHistoryDrawer.addEventListener("click", () => {
      historyDrawer.classList.add("hidden");
    });
  }

  // Side Panel Launcher Button
  if (btnOpenSidepanel) {
    // Already inside the side panel: pinning is pointless there.
    if (document.documentElement.classList.contains("sidepanel")) {
      btnOpenSidepanel.hidden = true;
    }
    btnOpenSidepanel.addEventListener("click", async () => {
      const label = btnOpenSidepanel.textContent;
      function flash(text) {
        btnOpenSidepanel.textContent = text;
        setTimeout(() => { btnOpenSidepanel.textContent = label; }, 2500);
      }
      if (typeof chrome === "undefined" || !chrome.sidePanel || !chrome.sidePanel.open || !chrome.tabs) {
        flash("Chrome không hỗ trợ Side Panel");
        return;
      }
      try {
        // The popup has no tab of its own, so the service worker cannot work out which tab
        // to open the panel on (that was the bug: nothing opened and the popup closed anyway).
        // Open it here, from the click, on the tab the person is looking at.
        const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
        const tab = tabs && tabs[0];
        if (!tab || tab.id == null) throw new Error("Không tìm thấy tab đang mở.");
        await chrome.sidePanel.open({ tabId: tab.id });
        window.close(); // only after it opened, so a failure leaves the popup visible
      } catch (err) {
        console.warn("[AI Nutrition] Không mở được Side Panel:", err);
        flash("Không mở được Side Panel");
      }
    });
  }

  // Substitutions & Shopping List Drawer
  if (btnSubstitutions) {
    btnSubstitutions.addEventListener("click", () => openSubstitutionsDrawer(false));
  }

  const btnAddToPlan = document.getElementById("btn-add-to-plan");
  if (btnAddToPlan) btnAddToPlan.addEventListener("click", handleAddToPlan);
  const planDateInput = document.getElementById("plan-date-input");
  if (planDateInput && !planDateInput.value) planDateInput.value = localIsoDate(new Date());

  const btnRunAgent = document.getElementById("btn-run-agent");
  if (btnRunAgent) btnRunAgent.addEventListener("click", runSubstitutionAgent);
  const btnBannerSubstitute = document.getElementById("btn-banner-substitute");
  if (btnBannerSubstitute) btnBannerSubstitute.addEventListener("click", () => openSubstitutionsDrawer(true));

  if (btnCloseSubstitutionsDrawer) {
    btnCloseSubstitutionsDrawer.addEventListener("click", () => {
      if (substitutionsDrawer) substitutionsDrawer.classList.add("hidden");
    });
  }

  if (btnCopyShopping) {
    btnCopyShopping.addEventListener("click", handleCopyShoppingList);
  }

  // 1-Click Meal Logging
  if (btnLogMeal) {
    btnLogMeal.addEventListener("click", handleLogMealToMacros);
  }

  // Multi-Recipe Dropdown Switcher
  if (multiRecipeSelect) {
    multiRecipeSelect.addEventListener("change", () => {
      const idx = parseInt(multiRecipeSelect.value, 10);
      if (!isNaN(idx) && detectedRecipesList[idx]) {
        currentActiveRecipeIndex = idx;
        cachedRecipeData = detectedRecipesList[idx];
        currentSelectedServing = 1.0; // one person's serving, not the recipe's yield
        servingValEl.innerText = currentSelectedServing;
        analyzeRecipe(cachedRecipeData);

        // Tell content script the active index
        if (typeof chrome !== "undefined" && chrome.tabs && chrome.tabs.query) {
          chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
            if (tabs[0]?.id) {
              chrome.tabs.sendMessage(tabs[0].id, { action: "SELECT_RECIPE_INDEX", index: idx });
            }
          });
        }
      }
    });
  }

  document.getElementById("btn-login").addEventListener("click", handleLogin);
  document.getElementById("btn-register").addEventListener("click", handleRegister);
  document.getElementById("btn-logout").addEventListener("click", handleLogout);
  document.getElementById("btn-save-profile").addEventListener("click", handleSaveProfile);

  // Password visibility toggle
  const btnTogglePassword = document.getElementById("btn-toggle-password");
  const loginPasswordInput = document.getElementById("login-password");
  if (btnTogglePassword && loginPasswordInput) {
    btnTogglePassword.addEventListener("click", () => {
      if (loginPasswordInput.type === "password") {
        loginPasswordInput.type = "text";
        btnTogglePassword.innerText = "🙈";
        btnTogglePassword.title = "Bấm để Ẩn mật khẩu";
      } else {
        loginPasswordInput.type = "password";
        btnTogglePassword.innerText = "👁️";
        btnTogglePassword.title = "Bấm để Hiện mật khẩu";
      }
    });
  }

  btnDecServing.addEventListener("click", () => {
    if (currentSelectedServing > 0.5) {
      currentSelectedServing = Math.max(0.5, currentSelectedServing - 0.5);
      servingValEl.innerText = currentSelectedServing;
      reAnalyzeServing();
    }
  });

  btnIncServing.addEventListener("click", () => {
    currentSelectedServing += 0.5;
    servingValEl.innerText = currentSelectedServing;
    reAnalyzeServing();
  });

  btnRefresh.addEventListener("click", triggerPageExtraction);
  btnExportJson.addEventListener("click", () => handleExport("json"));
  btnExportCsv.addEventListener("click", () => handleExport("csv"));
  
  const btnLoadDemo = document.getElementById("btn-load-demo");
  if (btnLoadDemo) {
    btnLoadDemo.addEventListener("click", fallbackDemoRecipe);
  }

  const btnRescanPage = document.getElementById("btn-rescan-page");
  if (btnRescanPage) {
    btnRescanPage.addEventListener("click", triggerPageExtraction);
  }

  const btnClearAccounts = document.getElementById("btn-clear-accounts");
  if (btnClearAccounts) {
    btnClearAccounts.addEventListener("click", clearAllSavedAccounts);
  }

  const btnClearHistory = document.getElementById("btn-clear-history");
  if (btnClearHistory) {
    btnClearHistory.addEventListener("click", handleClearAllHistory);
  }
}



// Only e-mail addresses are remembered, never passwords. Earlier versions kept
// passwords here, and some were hard-coded; they are purged the first time the
// list is read.
const LEGACY_SEEDED_EMAILS = [
  "lequangthinh171004@gmail.com", "demouser@example.com", "user_cut@example.com", "user_bulk@example.com"
];

function hasChromeStorage() {
  return typeof chrome !== "undefined" && chrome.storage && chrome.storage.local;
}

async function writeSavedAccounts(list) {
  if (hasChromeStorage()) {
    await chrome.storage.local.set({ saved_accounts: list });
  } else {
    localStorage.setItem("saved_accounts", JSON.stringify(list));
  }
}

async function getSavedAccounts() {
  let stored = [];
  if (hasChromeStorage()) {
    const res = await chrome.storage.local.get(["saved_accounts"]);
    stored = res.saved_accounts || [];
  } else {
    try { stored = JSON.parse(localStorage.getItem("saved_accounts") || "[]"); } catch (e) { stored = []; }
  }
  if (!Array.isArray(stored)) stored = [];

  const legacy = stored.some(a => a && Object.prototype.hasOwnProperty.call(a, "password"));
  let accounts = stored
    .filter(a => a && typeof a.email === "string" && a.email)
    .map(a => ({ email: a.email }));
  if (legacy) {
    accounts = accounts.filter(a => !LEGACY_SEEDED_EMAILS.includes(a.email.toLowerCase()));
    await writeSavedAccounts(accounts);
  }
  return accounts;
}

async function saveAccountToList(email) {
  let accounts = await getSavedAccounts();
  accounts = accounts.filter(a => a.email.toLowerCase() !== email.toLowerCase());
  accounts.unshift({ email });
  await writeSavedAccounts(accounts.slice(0, 8));
  renderSavedAccounts();
}

async function renderSavedAccounts() {
  const accounts = await getSavedAccounts();
  const datalist = document.getElementById("saved-emails-list");
  const chipsContainer = document.getElementById("saved-accounts-chips");

  if (datalist) {
    datalist.innerHTML = "";
    accounts.forEach(acc => {
      const opt = document.createElement("option");
      opt.value = acc.email;
      datalist.appendChild(opt);
    });
  }

  if (chipsContainer) {
    chipsContainer.innerHTML = "";
    accounts.forEach(acc => {
      const chip = document.createElement("div");
      chip.className = "account-chip";

      const labelSpan = document.createElement("span");
      labelSpan.innerText = `👤 ${acc.email.split('@')[0]}`;
      labelSpan.title = `Chọn: ${acc.email}`;
      labelSpan.style.cursor = "pointer";
      labelSpan.addEventListener("click", () => {
        document.getElementById("login-email").value = acc.email;
        document.getElementById("login-password").focus();
      });
      chip.appendChild(labelSpan);

      const delSpan = document.createElement("span");
      delSpan.className = "account-chip-del";
      delSpan.innerText = "✕";
      delSpan.title = `Xóa ${acc.email} khỏi danh sách`;
      delSpan.addEventListener("click", (e) => {
        e.stopPropagation();
        deleteAccountFromList(acc.email);
      });
      chip.appendChild(delSpan);

      chipsContainer.appendChild(chip);
    });
  }
}

async function deleteAccountFromList(email) {
  const accounts = (await getSavedAccounts()).filter(a => a.email.toLowerCase() !== email.toLowerCase());
  await writeSavedAccounts(accounts);
  renderSavedAccounts();
}

async function clearAllSavedAccounts() {
  if (confirm("Bạn có chắc muốn xóa danh sách email đã dùng?")) {
    await writeSavedAccounts([]);
    renderSavedAccounts();
  }
}

// --------------------------------------------------------------- escaping
// Recipe names, ingredient lines and AI text all originate on web pages or from
// a model. This popup is a privileged page, so none of it may reach innerHTML raw.
function esc(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, ch => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]
  ));
}

// ------------------------------------------------------------------ session
async function readStoredToken() {
  if (hasChromeStorage()) {
    const data = await chrome.storage.local.get(["jwt_token"]);
    return data.jwt_token || null;
  }
  return localStorage.getItem("jwt_token");
}

async function clearSession() {
  currentToken = null;
  // The header showed the previous account's email after logging out.
  currentUserEmail = "";
  Object.keys(dietaryDrafts).forEach(k => { delete dietaryDrafts[k]; });
  for (const id of ["current-user-email", "drawer-user-email", "history-user-email"]) {
    const el = document.getElementById(id);
    if (el) el.innerText = "—";
  }
  if (hasChromeStorage()) {
    await chrome.storage.local.remove(["jwt_token", "cached_user_profile", "cached_nut_profile"]);
  } else {
    localStorage.removeItem("jwt_token");
    localStorage.removeItem("cached_user_profile");
    localStorage.removeItem("cached_nut_profile");
  }
}

// fetch() that adds the bearer token and, when the server says the token is no
// longer good (expired, or revoked by a password change in Macros), ends the
// session instead of leaving every panel failing quietly.
async function apiFetch(url, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (currentToken && !headers.Authorization) headers.Authorization = `Bearer ${currentToken}`;
  const res = await fetch(url, { ...options, headers });
  if (res.status === 401 && currentToken) {
    await handleSessionExpired();
  }
  return res;
}

async function handleSessionExpired() {
  await clearSession();
  clearPageHighlights();
  profileDrawer.classList.add("hidden");
  historyDrawer.classList.add("hidden");
  if (substitutionsDrawer) substitutionsDrawer.classList.add("hidden");
  showAuth();
  const statusEl = document.getElementById("auth-status");
  if (statusEl) {
    statusEl.innerText = "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.";
    statusEl.style.color = "#FBBF24";
  }
}

async function checkAuthAndLoad() {
  currentToken = await readStoredToken();

  // A stored token is only trusted after the server accepts it. A network error
  // (backend not running) keeps it: that is an outage, not a logout.
  if (currentToken) {
    try {
      const res = await apiFetch(`${API_BASE}/users/me`, { headers: { Authorization: `Bearer ${currentToken}` } });
      if (res.status === 401) await clearSession();
    } catch (e) {
      // keep the token and carry on
    }
  }

  if (!currentToken) {
    showAuth();
    return;
  }
  showMain();
  await loadUserProfile();
  triggerPageExtraction();
}

async function saveToken(token) {
  currentToken = token;
  if (hasChromeStorage()) {
    await chrome.storage.local.set({ jwt_token: token });
  } else {
    localStorage.setItem("jwt_token", token);
  }
}

function showAuth() {
  authSection.classList.remove("hidden");
  mainSection.classList.add("hidden");
  if (notRecipeSection) notRecipeSection.classList.add("hidden");
  renderSavedAccounts();
}

function showMain() {
  authSection.classList.add("hidden");
  if (notRecipeSection) notRecipeSection.classList.add("hidden");
  mainSection.classList.remove("hidden");
}

function showNotRecipe() {
  authSection.classList.add("hidden");
  mainSection.classList.add("hidden");
  if (notRecipeSection) notRecipeSection.classList.remove("hidden");
}


let currentUserEmail = "";

function updateUserEmailUI(email) {
  if (!email) return;
  currentUserEmail = email;
  const currentEmailEl = document.getElementById("current-user-email");
  const drawerEmailEl = document.getElementById("drawer-user-email");
  if (currentEmailEl) currentEmailEl.innerText = email;
  if (drawerEmailEl) drawerEmailEl.innerText = email;
}

function describeAuthError(mode, status, body) {
  const detail = body && body.detail;
  if (status === 401) return "Email hoặc mật khẩu không chính xác.";
  if (status === 409) return "Email này đã được đăng ký. Hãy đăng nhập.";
  if (status === 429) return "Quá nhiều lần thử. Vui lòng đợi một phút rồi thử lại.";
  if (status === 422 && Array.isArray(detail)) {
    const fields = detail.map(d => (d.loc || []).join("."));
    if (fields.some(f => f.includes("password"))) return "Mật khẩu cần tối thiểu 8 ký tự.";
    if (fields.some(f => f.includes("email"))) return "Email không hợp lệ.";
  }
  if (typeof detail === "string") return detail;
  return mode === "register" ? "Đăng ký không thành công." : "Đăng nhập không thành công.";
}

// Logs in to (or signs up with) Macros Calculator itself. The password goes to
// Macros Calculator and nowhere else; the token it returns is what this
// extension then presents to both services.
async function authenticate(mode) {
  const emailInput = document.getElementById("login-email");
  const passwordInput = document.getElementById("login-password");
  const statusEl = document.getElementById("auth-status");
  const email = emailInput.value.trim();
  const password = passwordInput.value;
  const buttons = [document.getElementById("btn-login"), document.getElementById("btn-register")];

  if (!email || !password) {
    statusEl.innerText = "Vui lòng nhập email và mật khẩu.";
    statusEl.style.color = "#F87171";
    return;
  }
  buttons.forEach(b => { b.disabled = true; });
  statusEl.innerText = "⏳ Đang kết nối Macros Calculator...";
  statusEl.style.color = "#38BDF8";

  try {
    const res = await fetch(`${MACROS_BASE}/auth/${mode === "register" ? "signup" : "login"}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(describeAuthError(mode, res.status, body));

    await saveToken(body.access_token);
    updateUserEmailUI((body.user && body.user.email) || email);
    await saveAccountToList(email);
    passwordInput.value = "";
    statusEl.innerText = "";
    showMain();
    await loadUserProfile();
    triggerPageExtraction();
  } catch (err) {
    statusEl.innerText = err instanceof TypeError
      ? "Không kết nối được tới Macros Calculator (http://localhost:8001). Hãy kiểm tra máy chủ đang chạy."
      : err.message;
    statusEl.style.color = "#F87171";
  } finally {
    buttons.forEach(b => { b.disabled = false; });
  }
}

function handleLogin() { return authenticate("login"); }
function handleRegister() { return authenticate("register"); }

async function handleLogout() {
  await clearSession();
  clearPageHighlights();
  profileDrawer.classList.add("hidden");
  historyDrawer.classList.add("hidden");
  if (substitutionsDrawer) substitutionsDrawer.classList.add("hidden");
  const statusEl = document.getElementById("auth-status");
  if (statusEl) statusEl.innerText = "";
  showAuth();
}

async function loadUserProfile() {
  if (!currentToken) return;
  try {
    const [meRes, profRes, nutRes] = await Promise.all([
      apiFetch(`${API_BASE}/users/me`, { headers: { Authorization: `Bearer ${currentToken}` } }),
      apiFetch(`${API_BASE}/users/me/profile`, { headers: { Authorization: `Bearer ${currentToken}` } }),
      apiFetch(`${API_BASE}/users/me/nutrition-profile`, { headers: { Authorization: `Bearer ${currentToken}` } })
    ]);

    if (meRes.ok) {
      const meData = await meRes.json();
      if (meData.email) updateUserEmailUI(meData.email);
    }

    if (profRes.ok && nutRes.ok) {
      const prof = await profRes.json();
      const nut = await nutRes.json();

      userGoalLabel.innerText = GOAL_NAMES_VN[prof.goal] || prof.goal;
      userCalorieBudget.innerText = `${Math.round(nut.daily_calories)} kcal / ${Math.round(nut.protein_g)}g Prot`;

      if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
        chrome.storage.local.set({ cached_user_profile: prof, cached_nut_profile: nut });
      }
    }
  } catch (e) {
    console.warn("Failed to load user profile", e);
  }
}


async function loadUserProfileForm() {
  if (!currentToken) return;

  try {
    const res = await apiFetch(`${API_BASE}/users/me/profile`);
    if (res.ok) {
      const data = await res.json();
      document.getElementById("prof-age").value = data.age || 25;
      document.getElementById("prof-sex").value = data.sex || "male";
      document.getElementById("prof-height").value = data.height_cm || 170;
      document.getElementById("prof-weight").value = data.weight_kg || 65;
      document.getElementById("prof-activity").value = data.activity_level || "moderately_active";
      document.getElementById("prof-goal").value = data.goal || "maintenance";
      document.getElementById("prof-weekly-rate").value = (data.weekly_weight_change_goal !== null && data.weekly_weight_change_goal !== undefined) ? data.weekly_weight_change_goal : "";
      // Read back what the browser put in the fields (a value it rejected, such as a goal
      // this form has no option for, shows as something else), so "changed" means changed by the person.
      bodySnapshot = readBodyForm();

      if (hasChromeStorage()) {
        chrome.storage.local.set({ cached_user_profile: data });
      }
    }
  } catch (e) {
    console.warn("Error fetching user profile form:", e);
  }
  await loadDietary();
}

// The body profile (age, sex, height, weight, activity, goal, weekly rate).
// PUT /users/me/profile recalculates and overwrites the calorie/macro goals in Macros,
// and it used to be sent on every save with whatever the form held (defaults included).
// So it is sent only when the person changed a field, and only after they confirm.
const BODY_FIELDS = [
  ["age", "prof-age"], ["sex", "prof-sex"], ["height_cm", "prof-height"], ["weight_kg", "prof-weight"],
  ["activity_level", "prof-activity"], ["goal", "prof-goal"], ["weekly", "prof-weekly-rate"]
];
let bodySnapshot = null;

function readBodyForm() {
  const out = {};
  BODY_FIELDS.forEach(([key, id]) => { out[key] = document.getElementById(id).value.trim(); });
  return out;
}

function bodyDirty() {
  if (!bodySnapshot) return false; // never loaded: nothing to compare, so never send
  const now = readBodyForm();
  return BODY_FIELDS.some(([key]) => now[key] !== bodySnapshot[key]);
}

/** Returns an error message, or "" when the form is valid. Same ranges as the server. */
function validateBodyForm(f) {
  const rng = (v, lo, hi) => v !== "" && Number.isFinite(Number(v)) && Number(v) >= lo && Number(v) <= hi;
  if (!rng(f.age, 10, 120) || !Number.isInteger(Number(f.age))) return "Tuổi phải là số nguyên từ 10 đến 120.";
  if (!rng(f.height_cm, 50, 250)) return "Chiều cao phải từ 50 đến 250 cm.";
  if (!rng(f.weight_kg, 20, 300)) return "Cân nặng phải từ 20 đến 300 kg.";
  if (f.weekly !== "" && !rng(f.weekly, -2, 2)) return "Tốc độ đổi cân phải từ -2 đến 2 kg/tuần (hoặc để trống).";
  return "";
}

/** Saves the body profile if it changed. Returns true when there was nothing to save or the save worked. */
async function saveBodyProfile() {
  const statusEl = document.getElementById("profile-status");
  function show(text, color) { if (statusEl) { statusEl.textContent = text; statusEl.style.color = color || ""; } }
  show("");
  if (!bodyDirty()) return true;

  const f = readBodyForm();
  const problem = validateBodyForm(f);
  if (problem) { show("⚠️ " + problem, "#F87171"); return false; }
  if (!window.confirm("Lưu hồ sơ cơ thể?\n\nMục tiêu calo và macro trong Macros Calculator sẽ được tính lại theo hồ sơ mới. Nếu đổi cân nặng, một lần cân hôm nay cũng được ghi lại.")) return false;

  try {
    // Only the profile fields: the dietary lists are left out on purpose, so the server keeps
    // the ones Macros holds (they are saved separately, only when changed).
    const res = await apiFetch(`${API_BASE}/users/me/profile`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        age: Number(f.age), sex: f.sex, height_cm: Number(f.height_cm), weight_kg: Number(f.weight_kg),
        activity_level: f.activity_level, goal: f.goal,
        weekly_weight_change_goal: f.weekly === "" ? null : Number(f.weekly)
      })
    });
    if (res.ok) {
      const data = await res.json();
      if (hasChromeStorage()) chrome.storage.local.set({ cached_user_profile: data });
      await loadUserProfileForm(); // show what Macros actually stored, and reset the snapshot
      return true;
    }
    if (res.status === 401) return false; // session ended; the auth screen is showing
    const body = await res.json().catch(() => ({}));
    show("⚠️ " + (res.status === 422 ? "Máy chủ từ chối một giá trị trong hồ sơ." : (typeof body.detail === "string" ? body.detail : "Không lưu được hồ sơ.")), "#F87171");
  } catch (e) {
    show("⚠️ Không kết nối được máy chủ nên chưa lưu hồ sơ.", "#F87171");
  }
  return false;
}

async function handleSaveProfile() {
  const saveBtn = document.getElementById("btn-save-profile");
  const bodyChanged = bodyDirty();
  const dietChanged = dietaryLoaded && dietaryDirty();
  if (!bodyChanged && !dietaryLoaded) {
    const statusEl = document.getElementById("dietary-status");
    if (statusEl) {
      statusEl.textContent = "⚠️ Chưa tải được danh sách dị ứng từ Macros Calculator nên chưa thể lưu.";
      statusEl.style.color = "#F87171";
    }
    return;
  }

  saveBtn.disabled = true;
  try {
    if (!(await saveBodyProfile())) return;          // message shown, or cancelled; keep the drawer open
    if (!(await saveDietaryChanges())) return;       // message already shown; keep the drawer open
    profileDrawer.classList.add("hidden");
    if (bodyChanged || dietChanged) {
      // Goals and allergy lists both change the score and the warnings: analyse again.
      reAnalyzeServing();
    }
  } finally {
    saveBtn.disabled = false;
  }
}

function triggerPageExtraction() {
  recipeNameEl.innerText = "Đang quét thông tin công thức...";
  const webLabelEl = document.getElementById("bridge-web-text");

  if (typeof chrome !== "undefined" && chrome.tabs && chrome.tabs.query) {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (tabs && tabs[0]) {
        const tab = tabs[0];
        try {
          if (tab.url) {
            const urlObj = new URL(tab.url);
            if (webLabelEl) webLabelEl.innerText = urlObj.hostname.replace('www.', '');
          }
        } catch(e){}

        const processExtractionResponse = (response) => {
          if (response && response.recipes && response.recipes.length > 0) {
            showMain();
            detectedRecipesList = response.recipes;
            currentActiveRecipeIndex = 0;

            if (response.is_multi && multiRecipeBanner && multiRecipeSelect) {
              multiRecipeBanner.classList.remove("hidden");
              if (multiRecipeCountEl) multiRecipeCountEl.innerText = response.count;
              multiRecipeSelect.replaceChildren(...response.recipes.map((r, i) => {
                const option = document.createElement("option");
                option.value = String(i);
                option.textContent = `${i + 1}. ${r.name}`;
                return option;
              }));
              multiRecipeSelect.value = "0";
            } else if (multiRecipeBanner) {
              multiRecipeBanner.classList.add("hidden");
            }

            cachedRecipeData = response.data || response.recipes[0];
            currentSelectedServing = 1.0; // one person's serving, not the recipe's yield
            servingValEl.innerText = currentSelectedServing;
            analyzeRecipe(cachedRecipeData);
            return true;
          } else if (response && response.data && response.data.raw_ingredients_text && response.data.raw_ingredients_text.length > 0) {
            showMain();
            detectedRecipesList = [response.data];
            currentActiveRecipeIndex = 0;
            if (multiRecipeBanner) multiRecipeBanner.classList.add("hidden");
            cachedRecipeData = response.data;
            currentSelectedServing = 1.0; // one person's serving, not the recipe's yield
            servingValEl.innerText = currentSelectedServing;
            analyzeRecipe(response.data);
            return true;
          }
          return false;
        };

        // First attempt message to already injected content script
        chrome.tabs.sendMessage(tab.id, { action: "EXTRACT_RECIPES" }, (response) => {
          if (!chrome.runtime.lastError && processExtractionResponse(response)) {
            // Succeeded
          } else {
            // Programmatically inject and execute if content script wasn't active on this tab
            if (chrome.scripting && chrome.scripting.executeScript && tab.id) {
              chrome.scripting.executeScript({
                target: { tabId: tab.id },
                files: ["src/shared/ingredient_filter.js", "src/shared/yield_parser.js", "src/shared/multi_recipe.js", "src/content/highlight.js", "src/content/content_script.js"]
              }, () => {
                // Retry sendMessage after injection
                chrome.tabs.sendMessage(tab.id, { action: "EXTRACT_RECIPES" }, (retryResponse) => {
                  if (!processExtractionResponse(retryResponse)) {
                    showNotRecipe();
                  }
                });
              });
            } else {
              showNotRecipe();
            }
          }
        });
      } else {
        showNotRecipe();
      }
    });
  } else {
    showNotRecipe();
  }
}

function fallbackDemoRecipe() {
  showMain();
  const demoRecipe = {

    name: "Mì Ý Ức Gà Địa Trung Hải (Mediterranean Chicken Pasta)",
    source_url: "https://example.com/recipes/chicken-pasta",
    servings: 2,
    raw_ingredients_text: [
      "200g ức gà",
      "100g mì ý",
      "1 tbsp dầu ô liu",
      "2 tép tỏi"
    ],
    instructions: [
      "Luộc mì ý trong nước sôi có chút muối đến khi vừa chín tới.",
      "Thái hạt lựu ức gà, xào áp chảo cùng dầu ô liu và tỏi băm thơm.",
      "Trộn đều mì ý cùng ức gà và thưởng thức."
    ]
  };
  cachedRecipeData = demoRecipe;
  currentSelectedServing = 1.0; // one person's serving, not the recipe's yield
  servingValEl.innerText = currentSelectedServing;
  analyzeRecipe(demoRecipe);
}

// The serving count each recipe was first analysed at. Shopping amounts are the ones written on the
// page at that count, and scale proportionally when the user changes the number of servings.
const baseServingsByRecipe = new WeakMap();
// The history entry each recipe's analysis was saved as. Analysing the same recipe
// again (another serving size, a changed allergy list) updates that entry instead of
// adding a new one each time [+] or [-] is clicked.
const historyIdByRecipe = new WeakMap();

// Back to "nothing analysed": no numbers, score or warnings from an earlier recipe,
// and nothing for "log meal" or "export" to act on by mistake.
function clearAnalysisView() {
  currentAnalysisData = null;
  currentRecipeId = null;
  currentHistoryId = null;
  goalSwapsRequest++;
  const swapsCard = document.getElementById("goal-swaps-card");
  if (swapsCard) swapsCard.classList.add("hidden");
  const planStatus = document.getElementById("plan-add-status");
  if (planStatus) planStatus.innerText = "";
  [valCalEl, valProtEl, valCarbEl, valFatEl].forEach(el => { el.innerText = "--"; });
  [pctCalEl, pctProtEl, pctCarbEl, pctFatEl].forEach(el => { el.innerText = "--% ngày"; });
  calorieProgress.style.width = "0%";
  scoreNumber.innerText = "--";
  scoreNumber.style.color = "";
  scoreTier.innerText = "ĐANG PHÂN TÍCH";
  scoreTier.style.color = "";
  scoreCircle.style.borderColor = "";
  scoreSubtext.innerText = "";
  aiExplanation.innerText = "Đang phân tích độ tương thích dựa trên hồ sơ mục tiêu của bạn...";
  aiRecsList.innerHTML = "";
  renderSafety(null);
  resetAgentResult();
}

async function analyzeRecipe(recipePayload) {
  // Ingredient amounts on the page are for the recipe's own yield: that is the base for scaling.
  if (!baseServingsByRecipe.has(recipePayload)) baseServingsByRecipe.set(recipePayload, Number(recipePayload.servings) || 1);
  // A serving change re-analyses the recipe on screen; anything else starts clean.
  const sameRecipe = currentAnalysisData && currentAnalysisData.__payload === recipePayload;
  if (!sameRecipe) clearAnalysisView();
  try {
    recipeNameEl.innerText = recipePayload.name || "Đang phân tích món ăn...";

    const res = await apiFetch(`${API_BASE}/recipes/analyze`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${currentToken}`
      },
      body: JSON.stringify({
        ...recipePayload,
        selected_serving: currentSelectedServing,
        update_history_id: historyIdByRecipe.get(recipePayload) || undefined
      })
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(typeof errData.detail === "string" ? errData.detail : "Không thể phân tích công thức");
    }
    const data = await res.json();
    if (data.history_id) historyIdByRecipe.set(recipePayload, data.history_id);
    Object.defineProperty(data, "__payload", { value: recipePayload, enumerable: false });
    renderAnalysisResult(data);
  } catch (err) {
    // Whatever was on screen belongs to another recipe or another serving size.
    clearAnalysisView();
    scoreTier.innerText = "CHƯA CÓ KẾT QUẢ";
    recipeNameEl.innerText = recipePayload.name || "Phân Tích Công Thức";
    if (err.message && err.message.includes("nguyên liệu")) {
      aiExplanation.innerText = "⚠️ Không tìm thấy danh sách nguyên liệu trên trang này. Hãy thử trang có cấu trúc công thức hoặc dùng công thức mẫu demo.";
    } else if (err.message && err.message.includes("Failed to fetch")) {
      aiExplanation.innerText = "⚠️ Không thể kết nối tới Backend. Hãy chắc chắn máy chủ backend đang chạy tại http://localhost:8000.";
    } else {
      aiExplanation.innerText = `⚠️ Lỗi: ${err.message}`;
    }
  }
}

function reAnalyzeServing() {
  if (cachedRecipeData) {
    analyzeRecipe(cachedRecipeData);
  }
}

function renderAnalysisResult(data) {
  currentAnalysisData = data;
  currentRecipeId = data.recipe_id;
  currentHistoryId = data.history_id || null;
  recipeNameEl.innerText = data.name;

  const nut = data.nutrition.per_serving;
  const pers = data.personalized_analysis;

  valCalEl.innerText = Math.round(nut.calories);
  valProtEl.innerText = Math.round(nut.protein);
  valCarbEl.innerText = Math.round(nut.carbs);
  valFatEl.innerText = Math.round(nut.fat);

  pctCalEl.innerText = `${pers.calories.percentage.toFixed(1)}% ngày`;
  pctProtEl.innerText = `${pers.protein.percentage.toFixed(1)}% ngày`;
  pctCarbEl.innerText = `${pers.carbs.percentage.toFixed(1)}% ngày`;
  pctFatEl.innerText = `${pers.fat.percentage.toFixed(1)}% ngày`;

  // Calorie progress bar vs daily target
  const calWidth = Math.min(100, Math.max(5, pers.calories.percentage));
  calorieProgress.style.width = `${calWidth}%`;

  // Score & Vietnamese tier
  const comp = pers.compatibility;
  scoreNumber.innerText = Math.round(comp.score);
  scoreTier.innerText = comp.tier.toUpperCase();
  scoreTier.style.color = comp.color;
  scoreCircle.style.borderColor = comp.color;
  scoreNumber.style.color = comp.color;
  scoreSubtext.innerText = comp.calorie_fit;

  renderSafety(pers.allergy_check);
  resetAgentResult();

  // AI Explanation
  aiExplanation.innerText = pers.ai_explanation || "Món ăn phù hợp với các chỉ số mục tiêu dinh dưỡng của bạn.";

  // Recommendations
  aiRecsList.innerHTML = "";
  if (pers.ai_recommendations && pers.ai_recommendations.length > 0) {
    pers.ai_recommendations.forEach(rec => {
      const div = document.createElement("div");
      div.className = "rec-item";
      div.innerText = `💡 ${rec}`;
      aiRecsList.appendChild(div);
    });
  }

  // Reset meal log status
  if (mealLogStatus) {
    mealLogStatus.innerText = "";
  }

  const planStatus = document.getElementById("plan-add-status");
  if (planStatus) planStatus.innerText = "";
  loadGoalSwaps();

  // If substitutions drawer is active, refresh it
  if (substitutionsDrawer && !substitutionsDrawer.classList.contains("hidden")) {
    loadSubstitutionsAndShopping();
  }
}

// ------------------------------------------------------- goal-based swaps
// "Đổi A sang B giảm 120 kcal, điểm tăng từ 62 lên 78": every number comes from
// the server, which re-scores the recipe with the same formula as the analysis.
function localIsoDate(d) {
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

function fmtSigned(n, unit) {
  const v = Math.round(Number(n) || 0);
  return (v > 0 ? "+" : v < 0 ? "−" : "±") + Math.abs(v) + (unit ? " " + unit : "");
}

async function loadGoalSwaps() {
  const card = document.getElementById("goal-swaps-card");
  const list = document.getElementById("goal-swaps-list");
  if (!card || !list || !currentRecipeId) return;
  const ticket = ++goalSwapsRequest;
  card.classList.remove("hidden");
  list.innerHTML = '<div class="goal-swaps-empty">⏳ Đang tính các phương án đổi nguyên liệu...</div>';
  document.getElementById("goal-swaps-combined").classList.add("hidden");
  try {
    const res = await apiFetch(`${API_BASE}/recipes/${currentRecipeId}/goal-swaps`);
    if (ticket !== goalSwapsRequest) return;
    if (!res.ok) throw new Error("HTTP " + res.status);
    const data = await res.json();
    if (ticket !== goalSwapsRequest) return;
    renderGoalSwaps(data);
  } catch (e) {
    if (ticket !== goalSwapsRequest) return;
    list.innerHTML = '<div class="goal-swaps-empty">⚠️ Chưa tính được gợi ý đổi nguyên liệu lúc này.</div>';
  }
}

function swapChips(s, kind) {
  const d = s.per_serving_delta || {};
  const chips = [];
  const kcal = Math.round(d.calories || 0);
  if (kcal !== 0) {
    const good = kind === "gain" ? kcal > 0 : kcal < 0;
    chips.push(`<span class="goal-chip ${good ? "good" : "neutral"}">${esc(fmtSigned(kcal, "kcal"))}/phần</span>`);
  }
  const prot = Math.round(d.protein_g || 0);
  if (prot !== 0) {
    chips.push(`<span class="goal-chip ${prot > 0 ? "good" : "neutral"}">${esc(fmtSigned(prot, "g"))} đạm</span>`);
  }
  const fat = Math.round(d.fat_g || 0);
  if (fat !== 0) {
    chips.push(`<span class="goal-chip ${fat < 0 ? "good" : "neutral"}">${esc(fmtSigned(fat, "g"))} béo</span>`);
  }
  const sb = Math.round(s.score_before), sa = Math.round(s.score_after);
  chips.push(`<span class="goal-chip score">Điểm ${sb} → ${sa}${sa > sb ? " (" + esc(fmtSigned(sa - sb)) + ")" : ""}</span>`);
  return chips.join("");
}

function renderGoalSwaps(r) {
  const list = document.getElementById("goal-swaps-list");
  const goalEl = document.getElementById("goal-swaps-goal");
  const combinedEl = document.getElementById("goal-swaps-combined");
  if (goalEl) goalEl.textContent = r.goal_vi ? `· ${r.goal_vi.toUpperCase()}` : "";
  const swaps = r.swaps || [];
  // When one serving is far off the 20-35 % a meal should be, the amount eaten is what moves
  // the score, not any single ingredient: that suggestion goes first.
  const p = r.portion;
  const portionHtml = p ? `
    <div class="goal-swap goal-portion">
      <div class="goal-swap-flow">
        <span class="from">${esc(fmtServ(p.servings_from))} phần</span>
        <span class="arrow">➜</span>
        <span class="to">${esc(fmtServ(p.servings_to))} phần</span>
        <button type="button" class="btn btn-outline btn-sm goal-portion-apply" data-servings="${esc(p.servings_to)}">Áp dụng</button>
      </div>
      <div class="goal-swap-chips">
        <span class="goal-chip ${(p.delta.calories < 0) === (r.goal_kind !== "gain") ? "good" : "neutral"}">${esc(fmtSigned(p.delta.calories, "kcal"))}</span>
        <span class="goal-chip score">Điểm ${Math.round(p.score_before)} → ${Math.round(p.score_after)} (${esc(fmtSigned(p.score_after - p.score_before))})</span>
      </div>
      <div class="goal-swap-why"><b>${esc(p.headline)}.</b></div>
    </div>` : "";
  const noteHtml = r.score_note ? `<div class="goal-swaps-explain">ℹ️ ${esc(r.score_note)}</div>` : "";
  if (!swaps.length) {
    list.innerHTML = portionHtml + noteHtml + (p ? "" : `<div class="goal-swaps-empty">✅ Không có phương án đổi nguyên liệu nào giúp món này hợp mục tiêu ${esc(r.goal_vi || "")} hơn. Điểm hiện tại ${Math.round(r.score_before)}/100.</div>`);
    combinedEl.classList.add("hidden");
    bindPortionApply(list);
    return;
  }
  // Swaps that only count once the portion is right are labelled as such.
  const basisHtml = r.swaps_basis_servings
    ? `<div class="goal-swaps-basis">Sau khi ăn ${esc(fmtServ(r.swaps_basis_servings))} phần, đổi thêm để tăng điểm:</div>` : "";
  list.innerHTML = portionHtml + noteHtml + basisHtml + swaps.slice(0, 3).map(s => `
    <div class="goal-swap">
      <div class="goal-swap-flow">
        <span class="from">${esc(s.original_name)}</span>
        <span class="arrow">➜</span>
        <span class="to">${esc(s.substitute_name)}</span>
        <span class="goal-swap-why">(${esc(Math.round(s.amount_g))} g${s.amount_estimated ? ", ước lượng" : ""})</span>
      </div>
      <div class="goal-swap-chips">${swapChips(s, r.goal_kind)}</div>
      <div class="goal-swap-why"><b>${esc(s.headline)}.</b>${s.why && s.why.length ? " " + esc(s.why.join("; ")) : ""}</div>
    </div>`).join("");
  bindPortionApply(list);
  const c = r.combined;
  if (c) {
    const kcal = Math.round((c.per_serving_delta || {}).calories || 0);
    combinedEl.innerHTML = `🔁 Đổi cùng lúc ${esc((c.applied_names || []).join(" và "))}: <b>${esc(fmtSigned(kcal, "kcal"))}/phần</b>, điểm <b>${Math.round(r.score_before)} → ${Math.round(c.score_after)}</b> (${esc(c.tier_after)}).`;
    combinedEl.classList.remove("hidden");
  } else {
    combinedEl.classList.add("hidden");
  }
}

function fmtServ(n) {
  return String(Number(n)).replace(".", ",");
}

function bindPortionApply(list) {
  const btn = list.querySelector(".goal-portion-apply");
  if (!btn) return;
  btn.addEventListener("click", () => {
    currentSelectedServing = Number(btn.dataset.servings) || currentSelectedServing;
    if (servingValEl) servingValEl.innerText = currentSelectedServing;
    reAnalyzeServing();
  });
}

// ------------------------------------------------------- weekly plan
async function handleAddToPlan() {
  const statusEl = document.getElementById("plan-add-status");
  const dateEl = document.getElementById("plan-date-input");
  const btn = document.getElementById("btn-add-to-plan");
  const show = (text, color) => { if (statusEl) { statusEl.innerText = text; statusEl.style.color = color; } };
  if (!currentHistoryId) { show("⚠️ Chưa có công thức món ăn nào được phân tích.", "#F87171"); return; }
  const day = (dateEl && dateEl.value) || localIsoDate(new Date());
  if (btn) btn.disabled = true;
  show("⏳ Đang thêm vào kế hoạch...", "#818CF8");
  try {
    const res = await apiFetch(`${API_BASE}/me/meal-plan/entries`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        date: day,
        meal_type: mealTypeSelect ? mealTypeSelect.value : "lunch",
        history_id: currentHistoryId,
        servings: currentSelectedServing
      })
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Không thêm được vào kế hoạch");
    const [, m, d] = day.split("-");
    show(`✅ Đã thêm “${data.recipe_name}” (${Math.round(data.calories)} kcal) vào ${String(data.meal_vi).toLowerCase()} ngày ${d}/${m}. Xem ở 🗂️ Dữ liệu → Kế hoạch tuần.`, "#10B981");
    try { chrome.storage.local.set({ data_changed_at: Date.now() }); } catch (e) { /* not in the extension */ }
  } catch (err) {
    show(`⚠️ ${err.message}`, "#F87171");
  } finally {
    if (btn) btn.disabled = false;
  }
}

// 1-Click Meal Logging to Macros-Calculator (Phase 2)
async function handleLogMealToMacros() {
  if (!currentRecipeId) {
    if (mealLogStatus) {
      mealLogStatus.innerText = "⚠️ Chưa có công thức món ăn nào được phân tích.";
      mealLogStatus.style.color = "#F87171";
    }
    return;
  }

  const mealType = mealTypeSelect ? mealTypeSelect.value : "lunch";
  if (mealLogStatus) {
    mealLogStatus.innerText = "⏳ Đang gửi dữ liệu tới Macros Calculator...";
    mealLogStatus.style.color = "#818CF8";
  }

  // One request at a time: a double click used to log the same meal twice.
  if (btnLogMeal) btnLogMeal.disabled = true;
  try {
    const send = (force) => apiFetch(`${API_BASE}/recipes/${currentRecipeId}/log-meal`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${currentToken}`
      },
      body: JSON.stringify({
        servings: currentSelectedServing,
        meal_type: mealType,
        force: force
      })
    });

    let res = await send(false);
    if (res.status === 409) {
      // Already logged today, or an implausibly large portion. Nothing was sent: ask, then send again.
      const errData = await res.json().catch(() => ({}));
      const d = errData.detail || {};
      const lines = (d.warnings || []).map((w) => "• " + w.message).join("\n") || d.message || "";
      if (!window.confirm("Kiểm tra trước khi ghi:\n\n" + lines + "\n\nVẫn ghi vào bữa ăn?")) {
        if (mealLogStatus) {
          mealLogStatus.innerText = "Chưa ghi. Bạn có thể đổi số phần rồi ghi lại.";
          mealLogStatus.style.color = "#9CA3AF";
        }
        return;
      }
      res = await send(true);
    }

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      const detail = errData.detail;
      throw new Error((detail && detail.message) || (typeof detail === "string" ? detail : "") || "Không thể ghi nhận bữa ăn");
    }

    const data = await res.json();
    if (mealLogStatus) {
      mealLogStatus.innerText = `✅ ${data.message}` + (data.meal_log_id ? " Đã lưu vào mục “Đã ăn” (🗂️ Dữ liệu)." : "");
      mealLogStatus.style.color = "#10B981";
    }
    // Tell an open Trung Tâm Dữ Liệu to redraw its statistics.
    try { chrome.storage.local.set({ data_changed_at: Date.now() }); } catch (e) { /* not in the extension */ }
  } catch (err) {
    if (mealLogStatus) {
      mealLogStatus.innerText = `⚠️ ${err.message}`;
      mealLogStatus.style.color = "#F87171";
    }
  } finally {
    if (btnLogMeal) btnLogMeal.disabled = false;
  }
}

// Smart Substitutions & Shopping List (Phase 3)
async function loadSubstitutionsAndShopping() {
  if (!currentRecipeId) return;

  // 1. Fetch Substitutions
  if (substitutionsListEl) {
    substitutionsListEl.innerHTML = '<div class="history-loading">⏳ Đang tải gợi ý thay thế thông minh...</div>';
    try {
      const res = await apiFetch(`${API_BASE}/recipes/${currentRecipeId}/substitutions`, {
        headers: { Authorization: `Bearer ${currentToken}` }
      });
      if (res.ok) {
        const data = await res.json();
        renderSubstitutions(data.substitutions || []);
      } else {
        substitutionsListEl.innerHTML = '<div class="history-empty">Chưa có dữ liệu thay thế cho món ăn này.</div>';
      }
    } catch (e) {
      substitutionsListEl.innerHTML = '<div class="history-empty">⚠️ Lỗi kết nối khi tải gợi ý thay thế.</div>';
    }
  }

  // 2. Render Shopping List from ingredients detail
  renderShoppingList();
}

function renderSubstitutions(subs) {
  if (!substitutionsListEl) return;
  if (!subs || subs.length === 0) {
    substitutionsListEl.innerHTML = '<div class="history-empty">Nguyên liệu đã rất tối ưu cho mục tiêu của bạn!</div>';
    return;
  }

  substitutionsListEl.innerHTML = subs.map(s => `
    <div class="substitution-card">
      <div class="sub-flow-row">
        <span class="sub-orig">${esc(s.original_ingredient)}</span>
        <span class="sub-arrow">➔</span>
        <span class="sub-new">${esc(s.substitute_name)}</span>
        <span class="sub-badge-cal">${esc(s.calorie_delta)}</span>
      </div>
      <div class="sub-benefit">💡 ${esc(s.benefit)}</div>
    </div>
  `).join("");
}

function renderShoppingList() {
  if (!shoppingListItemsEl) return;
  const ings = currentAnalysisData?.nutrition?.ingredients_detail || cachedRecipeData?.raw_ingredients_text || [];
  if (ings.length === 0) {
    shoppingListItemsEl.innerHTML = '<div class="history-empty">Chưa có danh sách nguyên liệu.</div>';
    return;
  }

  shoppingListItemsEl.innerHTML = ings.map((item, idx) => {
    const isObj = typeof item === 'object';
    const name = isObj ? item.name : item;
    // Amounts are for the whole recipe; show them for the selected number of servings.
    const displayQty = isObj
      ? ShoppingQuantity.format(item, currentSelectedServing, baseServingsByRecipe.get(cachedRecipeData) || currentSelectedServing)
      : '';

    return `
      <label class="shopping-item" data-idx="${idx}">
        <input type="checkbox" class="shopping-checkbox">
        <span class="shopping-name">${esc(name)}</span>
        <span class="shopping-qty">${esc(displayQty)}</span>
      </label>
    `;
  }).join("");

  shoppingListItemsEl.querySelectorAll(".shopping-item").forEach(label => {
    const cb = label.querySelector(".shopping-checkbox");
    cb.addEventListener("change", () => {
      if (cb.checked) label.classList.add("checked");
      else label.classList.remove("checked");
    });
  });
}

function handleCopyShoppingList() {
  if (!shoppingListItemsEl) return;
  const items = shoppingListItemsEl.querySelectorAll(".shopping-item");
  if (!items || items.length === 0) return;

  const recipeName = currentAnalysisData?.name || cachedRecipeData?.name || "Món ăn";
  let text = `🛒 DANH SÁCH ĐI CHỢ - ${recipeName} (${currentSelectedServing} phần)\n\n`;

  items.forEach(item => {
    const checked = item.querySelector(".shopping-checkbox").checked;
    const name = item.querySelector(".shopping-name").innerText;
    const qty = item.querySelector(".shopping-qty").innerText;
    text += `${checked ? "[x]" : "[ ]"} ${name} ${qty ? "— " + qty : ""}\n`;
  });

  text += `\n(Tạo tự động bởi AI Personalized Nutrition Assistant)`;

  navigator.clipboard.writeText(text).then(() => {
    if (btnCopyShopping) {
      const oldText = btnCopyShopping.innerText;
      btnCopyShopping.innerText = "✅ Đã sao chép!";
      setTimeout(() => { btnCopyShopping.innerText = oldText; }, 2000);
    }
  });
}

// "Cá hấp / xì dầu" -> "Cá_hấp_xì_dầu_nutrition.json": the recipe's own name
// (Vietnamese letters kept), without characters a file name cannot hold.
function exportFileName(name, format) {
  const base = String(name || "")
    .normalize("NFC")
    .replace(/[^\p{L}\p{N}]+/gu, "_")
    .replace(/^_+|_+$/g, "")
    .slice(0, 60) || "cong_thuc";
  return `${base}_nutrition.${format}`;
}

async function handleExport(format) {
  if (!currentAnalysisData && !currentRecipeId) {
    alert("Vui lòng quét hoặc phân tích món ăn trước khi xuất file.");
    return;
  }

  // 1. Try server-side export first
  if (currentRecipeId) {
    try {
      const url = `${API_BASE}/recipes/${currentRecipeId}/export?format=${format}`;
      const res = await fetch(url, {
        headers: { Authorization: `Bearer ${currentToken}` }
      });
      if (res.ok) {
        const blob = await res.blob();
        const blobUrl = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = blobUrl;
        a.download = exportFileName(currentAnalysisData && currentAnalysisData.name, format);
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(blobUrl);
        return;
      }
    } catch (e) {
      console.warn("Server export fallback to client export:", e);
    }
  }

  // 2. Client-side Guaranteed Export (Always works even offline/fallback)
  try {
    const data = currentAnalysisData || {};
    
    if (format === "json") {
      const jsonStr = JSON.stringify(data, null, 2);
      const blob = new Blob([jsonStr], { type: "application/json;charset=utf-8" });
      const blobUrl = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = exportFileName(data.name, "json");
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(blobUrl);
    } else {
      // CSV format with UTF-8 BOM
      const nut = data.nutrition ? data.nutrition.per_serving : {};
      const pers = data.personalized_analysis || {};
      const comp = pers.compatibility || {};
      const ings = (data.nutrition && data.nutrition.ingredients_detail) ? data.nutrition.ingredients_detail : [];
      
      const ingLines = ings.map(ing => 
        `"${ing.name}","${ing.quantity}","${ing.unit}","${ing.calories}","${ing.protein}","${ing.carbs}","${ing.fat}"`
      ).join("\n");

      const csvContent = 
`\uFEFF"Tên món ăn","${data.name || 'Công thức'}"
"Khẩu phần phân tích","${data.selected_serving || 1}"
"Năng lượng (kcal)","${nut.calories || 0}"
"Protein (g)","${nut.protein || 0}"
"Carbohydrate (g)","${nut.carbs || 0}"
"Chất béo (g)","${nut.fat || 0}"
"Điểm tương thích cá nhân","${comp.score || 0}"
"Đánh giá mức độ phù hợp","${comp.tier || 'Chưa xếp hạng'}"
"Nhận xét AI","${pers.ai_explanation ? pers.ai_explanation.replace(/"/g, '""') : ''}"

"DANH SÁCH NGUYÊN LIỆU"
"Nguyên liệu","Số lượng","Đơn vị","Calories (kcal)","Protein (g)","Carbs (g)","Fat (g)"
${ingLines}`;

      const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8" });
      const blobUrl = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = exportFileName(data.name, "csv");
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(blobUrl);
    }
  } catch (err) {
    alert(`Lỗi xuất file: ${err.message}`);
  }
}

async function loadRecipeHistory() {
  if (!historyListContainer) return;
  historyListContainer.innerHTML = '<div class="history-loading">⏳ Đang tải lịch sử...</div>';

  try {
    const res = await apiFetch(`${API_BASE}/recipes/history`, {
      headers: { Authorization: `Bearer ${currentToken}` }
    });
    if (!res.ok) throw new Error("Không thể tải lịch sử món ăn.");
    const historyItems = await res.json();

    if (!historyItems || historyItems.length === 0) {
      historyListContainer.innerHTML = `
        <div class="history-empty">
          <p style="font-weight: 600; margin-bottom: 4px;">Chưa có món ăn nào được phân tích.</p>
          <span style="font-size: 11px; opacity: 0.75;">Duyệt qua các trang công thức như Bách Hóa Xanh, Cookpad để AI tự động quét và lưu lại lịch sử cho tài khoản này!</span>
        </div>
      `;
      return;
    }

    historyListContainer.innerHTML = "";
    historyItems.forEach(item => {
      const card = document.createElement("div");
      card.className = "history-card";
      
      const score = Math.round(item.compatibility_score || 0);
      const tier = item.compatibility_tier || "Phù hợp";
      let badgeColor = "#10B981";
      if (score < 50) badgeColor = "#EF4444";
      else if (score < 70) badgeColor = "#F59E0B";

      // Server times are UTC; one sent without a zone (older backend) must not be
      // read as local time, which put every entry 7 hours early in Vietnam.
      const stamp = item.analyzed_at && !/(Z|[+-]\d\d:?\d\d)$/.test(item.analyzed_at) ? item.analyzed_at + "Z" : item.analyzed_at;
      const dateStr = stamp ? new Date(stamp).toLocaleString("vi-VN") : "Gần đây";

      card.innerHTML = `
        <div class="history-header-row">
          <strong class="history-recipe-name">${esc(item.recipe_name)}</strong>
          <div class="history-card-actions">
            <span class="history-score-badge" style="background: ${badgeColor}22; color: ${badgeColor}; border: 1px solid ${badgeColor}55;">
              ${score}/100 • ${esc(tier)}
            </span>
            <button type="button" class="history-del-btn" title="Xóa món ăn này khỏi lịch sử">🗑️</button>
          </div>
        </div>
        <div class="history-metrics-row">
          <span class="history-metric-pill">🔥 ${Math.round(item.calories_per_serving)} kcal</span>
          <span class="history-metric-pill">💪 ${Math.round(item.protein_per_serving)}g Prot</span>
          <span class="history-metric-pill">🍽️ ${item.servings_analyzed || 1} phần</span>
        </div>
        <div class="history-date">🕒 ${dateStr}</div>
      `;

      const delBtn = card.querySelector(".history-del-btn");
      if (delBtn) {
        delBtn.addEventListener("click", async (e) => {
          e.stopPropagation();
          await deleteHistoryItem(item.id);
        });
      }

      card.title = "Bấm để xem lại chi tiết phân tích món ăn này";
      card.addEventListener("click", () => {
        historyDrawer.classList.add("hidden");
        fetchRecipeDetails(item.recipe_id, item.id);
      });

      historyListContainer.appendChild(card);
    });
  } catch (err) {
    historyListContainer.innerHTML = `<div class="history-empty" style="color: #F87171;">⚠️ Lỗi: ${esc(err.message)}</div>`;
  }
}

async function deleteHistoryItem(historyId) {
  if (!historyId) return;
  try {
    const res = await apiFetch(`${API_BASE}/recipes/history/${historyId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${currentToken}` }
    });
    if (res.ok) {
      await loadRecipeHistory();
    }
  } catch (e) {
    console.warn("Could not delete history item:", e);
  }
}

async function handleClearAllHistory() {
  if (confirm("Bạn có chắc chắn muốn xóa toàn bộ lịch sử phân tích món ăn của tài khoản này?")) {
    try {
      const res = await apiFetch(`${API_BASE}/recipes/history`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${currentToken}` }
      });
      if (res.ok) {
        await loadRecipeHistory();
      }
    } catch (e) {
      console.warn("Could not clear history:", e);
    }
  }
}

// Reopens a recipe from the history. The analysis runs again (the profile may have
// changed since), but it refreshes that history entry rather than adding another.
async function fetchRecipeDetails(recipeId, historyId) {
  if (!recipeId) return;
  try {
    const res = await apiFetch(`${API_BASE}/recipes/${recipeId}`, {
      headers: { Authorization: `Bearer ${currentToken}` }
    });
    if (res.ok) {
      const rec = await res.json();
      showMain();
      cachedRecipeData = {
        name: rec.name,
        source_url: rec.source_url,
        servings: rec.servings,
        raw_ingredients_text: (rec.ingredients || []).map(i => i.raw_text || `${i.quantity} ${i.unit} ${i.name}`.trim()),
        instructions: rec.instructions
      };
      if (historyId) historyIdByRecipe.set(cachedRecipeData, historyId);
      analyzeRecipe(cachedRecipeData);
    }
  } catch (e) {
    console.warn("Could not fetch recipe details:", e);
  }
}





// ====================================================================
// Allergy & Health Guard: banner, status strips, in-page highlights
// ====================================================================
const SEVERITY_LABEL = { CRITICAL: "Dị ứng", WARNING: "Sức khỏe", NOTICE: "Khẩu vị" };

const PARTIAL_REASONS = {
  LLM_NOT_CONFIGURED: "AI kiểm tra chưa được cấu hình",
  LLM_DISABLED: "AI kiểm tra đang tắt",
  LLM_TIMEOUT: "AI kiểm tra phản hồi quá chậm",
  LLM_HTTP_ERROR: "không kết nối được dịch vụ AI",
  LLM_INVALID_RESPONSE: "AI trả về kết quả không hợp lệ",
  INTERNAL_ERROR: "lỗi nội bộ khi kiểm tra"
};

function partialReasonText(code) {
  return PARTIAL_REASONS[code] || "AI kiểm tra không khả dụng";
}

function setHidden(el, hidden) {
  if (el) el.classList.toggle("hidden", hidden);
}

function renderSafety(check) {
  const section = document.getElementById("safety-section");
  const banner = document.getElementById("allergy-banner");
  const partial = document.getElementById("allergy-partial");
  const ok = document.getElementById("allergy-ok");
  if (!section) return;

  const conflicts = (check && check.conflicts) || [];
  if (!check || check.status === "NOT_APPLICABLE") {
    setHidden(section, true);
    clearPageHighlights();
    return;
  }
  setHidden(section, false);

  if (conflicts.length) {
    const sureAllergy = conflicts.some(c => c.severity === "CRITICAL" && c.confidence === "HIGH");
    const top = check.highest_severity;
    const view = {
      CRITICAL: sureAllergy
        ? { icon: "🚨", title: "CẢNH BÁO DỊ ỨNG NGUY HIỂM", cls: "sev-critical" }
        : { icon: "🚨", title: "CÓ THỂ CHỨA CHẤT GÂY DỊ ỨNG", cls: "sev-critical" },
      WARNING: { icon: "⚠️", title: "XUNG ĐỘT VỚI TÌNH TRẠNG SỨC KHỎE", cls: "sev-warning" },
      NOTICE: { icon: "ℹ️", title: "LƯU Ý THEO KHẨU VỊ CỦA BẠN", cls: "sev-notice" }
    }[top] || { icon: "ℹ️", title: "LƯU Ý", cls: "sev-notice" };

    banner.className = `allergy-banner ${view.cls}`;
    document.getElementById("allergy-banner-icon").textContent = view.icon;
    document.getElementById("allergy-banner-title").textContent = view.title;
    document.getElementById("allergy-banner-sub").textContent =
      `Phát hiện ${conflicts.length} điểm cần chú ý với hồ sơ của bạn:`;

    const list = document.getElementById("allergy-banner-list");
    list.replaceChildren();
    conflicts.slice(0, 6).forEach(c => {
      const li = document.createElement("li");
      li.className = `sev-${String(c.severity).toLowerCase()}`;
      const tag = document.createElement("span");
      tag.className = "allergy-tag";
      tag.textContent = SEVERITY_LABEL[c.severity] || "";
      li.appendChild(tag);
      li.appendChild(document.createTextNode(` “${c.ingredient_on_web}” ➔ ${c.reason}`));
      if (c.confidence === "LOW") {
        const maybe = document.createElement("em");
        maybe.textContent = " (chưa chắc chắn)";
        li.appendChild(maybe);
      }
      list.appendChild(li);
    });
    if (conflicts.length > 6) {
      const more = document.createElement("li");
      more.className = "allergy-more";
      more.textContent = `… và ${conflicts.length - 6} mục khác`;
      list.appendChild(more);
    }
    setHidden(banner, false);
  } else {
    setHidden(banner, true);
  }

  if (check.status === "PARTIAL") {
    partial.textContent = `ℹ️ Chưa kiểm tra đầy đủ thành phần ẩn trong gia vị/nước sốt (${partialReasonText(check.partial_reason)}).` +
      (conflicts.length ? "" : " Chưa phát hiện xung đột rõ ràng, nhưng hãy tự đọc kỹ thành phần nếu bạn bị dị ứng.");
    setHidden(partial, false);
  } else {
    setHidden(partial, true);
  }

  if (check.status === "OK" && !conflicts.length) {
    ok.textContent = `✓ Không phát hiện xung đột với ${check.checked_items} mục trong hồ sơ của bạn.`;
    setHidden(ok, false);
  } else {
    setHidden(ok, true);
  }

  highlightOnPage(conflicts);
}

function sendToActiveTab(message) {
  return new Promise(resolve => {
    if (typeof chrome === "undefined" || !chrome.tabs || !chrome.tabs.query) return resolve(null);
    chrome.tabs.query({ active: true, currentWindow: true }, tabs => {
      if (!tabs || !tabs[0] || !tabs[0].id) return resolve(null);
      chrome.tabs.sendMessage(tabs[0].id, message, response => {
        void (chrome.runtime && chrome.runtime.lastError); // no content script on this tab: fine
        resolve(response || null);
      });
    });
  });
}

async function highlightOnPage(conflicts) {
  if (!conflicts || !conflicts.length) {
    clearPageHighlights();
    return;
  }
  const items = conflicts.map(c => ({
    text: c.ingredient_on_web, severity: c.severity, item: c.matched_profile_item, reason: c.reason
  }));
  const result = await sendToActiveTab({ action: "HIGHLIGHT_INGREDIENTS", items });
  const sub = document.getElementById("allergy-banner-sub");
  if (result && result.matched && sub) {
    sub.textContent += ` (đã đánh dấu ${result.matched} nguyên liệu trên trang)`;
  }
}

function clearPageHighlights() {
  return sendToActiveTab({ action: "CLEAR_HIGHLIGHTS" });
}

// ====================================================================
// Dietary profile chips (saved straight to Macros Calculator)
// ====================================================================
let dietaryLists = DietaryRules.fromServer(null);
let dietarySnapshot = DietaryRules.fromServer(null);
let dietaryLoaded = false;
const dietaryErrors = {};

function copyLists(lists) {
  const out = {};
  DietaryRules.keys().forEach(k => { out[k] = [...lists[k]]; });
  return out;
}

async function loadDietary() {
  const statusEl = document.getElementById("dietary-status");
  const groupsEl = document.getElementById("dietary-groups");
  if (!groupsEl) return;
  try {
    const res = await apiFetch(`${MACROS_BASE}/settings/dietary`);
    if (!res.ok) throw new Error(String(res.status));
    dietarySnapshot = DietaryRules.fromServer(await res.json());
    dietaryLists = copyLists(dietarySnapshot);
    dietaryLoaded = true;
    if (statusEl) statusEl.textContent = "";
    renderDietary();
  } catch (e) {
    dietaryLoaded = false;
    groupsEl.replaceChildren();
    if (statusEl) {
      statusEl.textContent = "⚠️ Không tải được danh sách dị ứng từ Macros Calculator. Hãy kiểm tra máy chủ Macros đang chạy.";
      statusEl.style.color = "#F87171";
    }
  }
}

function dietaryDirty() {
  return Object.keys(DietaryRules.buildPatch(dietarySnapshot, dietaryLists)).length > 0;
}

function refreshDietaryStatus() {
  const statusEl = document.getElementById("dietary-status");
  if (!statusEl) return;
  if (dietaryDirty()) {
    statusEl.textContent = "● Có thay đổi chưa lưu. Bấm “Lưu Dị Ứng & Kiêng Khem” để áp dụng.";
    statusEl.style.color = "#FBBF24";
  } else {
    statusEl.textContent = "";
  }
}

function addDietaryItem(key, raw, input) {
  const result = DietaryRules.addItem(dietaryLists[key], raw);
  if (!result.ok) {
    if (result.error) dietaryErrors[key] = result.error;
    // Keep what was typed so it can be corrected (the re-render below used to
    // empty the box along with the error).
    if (result.error) dietaryDrafts[key] = raw;
    renderDietary(key);
    return;
  }
  delete dietaryErrors[key];
  delete dietaryDrafts[key];
  dietaryLists[key] = result.list;
  renderDietary(key);
}

// Text typed in a list's box that was not added (rejected), shown again after a re-render.
const dietaryDrafts = {};

function renderDietary(focusKey) {
  const groupsEl = document.getElementById("dietary-groups");
  if (!groupsEl) return;
  groupsEl.replaceChildren();

  DietaryRules.LISTS.forEach(def => {
    const group = document.createElement("div");
    group.className = "dietary-group";
    group.dataset.key = def.key;

    const head = document.createElement("div");
    head.className = "dietary-group-head";
    const label = document.createElement("span");
    label.className = "dietary-label";
    label.textContent = def.label;
    const count = document.createElement("span");
    count.className = "dietary-count";
    count.textContent = `${dietaryLists[def.key].length}/${DietaryRules.MAX_ITEMS}`;
    head.append(label, count);
    group.appendChild(head);

    const chips = document.createElement("div");
    chips.className = "dietary-chips";
    dietaryLists[def.key].forEach(value => {
      const chip = document.createElement("span");
      chip.className = `dietary-chip chip-${def.key}`;
      const text = document.createElement("span");
      text.textContent = value;
      const del = document.createElement("button");
      del.type = "button";
      del.className = "dietary-chip-del";
      del.textContent = "✕";
      del.title = `Xóa “${value}”`;
      del.setAttribute("aria-label", `Xóa ${value}`);
      del.addEventListener("click", () => {
        dietaryLists[def.key] = DietaryRules.removeItem(dietaryLists[def.key], value);
        delete dietaryErrors[def.key];
        renderDietary(def.key);
      });
      chip.append(text, del);
      chips.appendChild(chip);
    });
    group.appendChild(chips);

    const row = document.createElement("div");
    row.className = "dietary-add-row";
    const input = document.createElement("input");
    input.type = "text";
    input.className = "dietary-input";
    input.placeholder = def.hint;
    input.maxLength = 120;
    input.setAttribute("aria-label", `Thêm vào ${def.label}`);
    if (dietaryDrafts[def.key]) input.value = dietaryDrafts[def.key];
    input.addEventListener("input", () => { dietaryDrafts[def.key] = input.value; });
    const add = document.createElement("button");
    add.type = "button";
    add.className = "btn btn-secondary btn-sm dietary-add-btn";
    add.textContent = "+ Thêm";
    const submit = () => addDietaryItem(def.key, input.value, input);
    add.addEventListener("click", submit);
    input.addEventListener("keydown", e => {
      if (e.key === "Enter") { e.preventDefault(); submit(); }
    });
    row.append(input, add);
    group.appendChild(row);

    const error = document.createElement("div");
    error.className = "dietary-error";
    error.textContent = dietaryErrors[def.key] || "";
    group.appendChild(error);

    const quick = def.suggestions.filter(x => !dietaryLists[def.key].some(v => v.toLowerCase() === x.toLowerCase()));
    if (quick.length) {
      const sug = document.createElement("div");
      sug.className = "dietary-suggestions";
      quick.forEach(x => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "dietary-suggestion";
        b.textContent = `+ ${x}`;
        b.addEventListener("click", () => addDietaryItem(def.key, x));
        sug.appendChild(b);
      });
      group.appendChild(sug);
    }
    groupsEl.appendChild(group);
  });

  refreshDietaryStatus();
  if (focusKey) {
    const input = groupsEl.querySelector(`[data-key="${focusKey}"] .dietary-input`);
    if (input) input.focus();
  }
}

// Sends only the lists that changed. Returns true if there was nothing to save
// or the save succeeded.
async function saveDietaryChanges() {
  const statusEl = document.getElementById("dietary-status");
  if (!dietaryLoaded) return true;
  const patch = DietaryRules.buildPatch(dietarySnapshot, dietaryLists);
  if (!Object.keys(patch).length) return true;

  try {
    const res = await apiFetch(`${MACROS_BASE}/settings/dietary`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch)
    });
    if (res.ok) {
      dietarySnapshot = DietaryRules.fromServer(await res.json());
      dietaryLists = copyLists(dietarySnapshot);
      renderDietary();
      return true;
    }
    if (res.status === 401) return false; // session ended; the auth screen is showing
    const body = await res.json().catch(() => ({}));
    if (statusEl) {
      statusEl.textContent = res.status === 422
        ? "⚠️ Macros Calculator từ chối một mục (quá dài, trùng hoặc có ký tự không hợp lệ)."
        : `⚠️ ${typeof body.detail === "string" ? body.detail : "Không lưu được dị ứng/kiêng khem."}`;
      statusEl.style.color = "#F87171";
    }
  } catch (e) {
    if (statusEl) {
      statusEl.textContent = "⚠️ Không kết nối được Macros Calculator nên chưa lưu dị ứng/kiêng khem.";
      statusEl.style.color = "#F87171";
    }
  }
  return false;
}

// ====================================================================
// Substitution Agent panel
// ====================================================================
const ROLE_LABEL = {
  protein: "đạm chính", starch: "tinh bột", fat: "chất béo", dairy: "sữa/chế phẩm từ sữa",
  sweetener: "chất tạo ngọt", seasoning: "gia vị/nước chấm", vegetable: "rau củ",
  fruit: "trái cây", nuts: "hạt", other: "khác"
};
const AGENT_DEGRADED = {
  LLM_NOT_CONFIGURED: "AI chưa được cấu hình",
  LLM_DISABLED: "AI đang tắt",
  TIMEOUT: "AI phản hồi quá chậm",
  TOOL_BUDGET_EXHAUSTED: "AI không đưa ra kết luận kịp",
  LLM_INVALID_RESPONSE: "AI trả về kết quả không hợp lệ"
};

let agentResult = null;
let agentSelection = {};

function openSubstitutionsDrawer(runAgent) {
  profileDrawer.classList.add("hidden");
  historyDrawer.classList.add("hidden");
  if (!substitutionsDrawer) return;
  substitutionsDrawer.classList.remove("hidden");
  loadSubstitutionsAndShopping();
  if (runAgent) runSubstitutionAgent();
}

function resetAgentResult() {
  agentResult = null;
  agentSelection = {};
  const el = document.getElementById("agent-result");
  if (el) el.replaceChildren();
}

function agentMessage(text, color) {
  const el = document.getElementById("agent-result");
  if (!el) return;
  const p = document.createElement("div");
  p.className = "history-empty";
  if (color) p.style.color = color;
  p.textContent = text;
  el.replaceChildren(p);
}

async function runSubstitutionAgent() {
  const btn = document.getElementById("btn-run-agent");
  if (!currentRecipeId) {
    agentMessage("Hãy phân tích một công thức trước.", "#FBBF24");
    return;
  }
  if (btn) btn.disabled = true;
  agentMessage("⏳ Đang tìm nguyên liệu thay thế phù hợp với hồ sơ của bạn...");
  try {
    const res = await apiFetch(`${API_BASE}/recipes/${currentRecipeId}/substitution-agent`, { method: "POST" });
    if (res.status === 401) return;
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      const detail = typeof body.detail === "string" ? body.detail : null;
      agentMessage(detail || "Không thể tìm nguyên liệu thay thế lúc này.", "#F87171");
      return;
    }
    agentResult = await res.json();
    agentSelection = {};
    (agentResult.substitutions || []).forEach(it => { if (it.options.length) agentSelection[it.ingredient_number] = 0; });
    renderAgentResult();
  } catch (e) {
    agentMessage("⚠️ Không kết nối được máy chủ phân tích.", "#F87171");
  } finally {
    if (btn) btn.disabled = false;
  }
}

function signed(n, unit) {
  const v = Math.round(n);
  return `${v > 0 ? "+" : v < 0 ? "−" : "±"}${Math.abs(v)}${unit}`;
}

function renderAgentResult() {
  const el = document.getElementById("agent-result");
  if (!el || !agentResult) return;
  const r = agentResult;
  el.replaceChildren();

  if (r.status === "NO_CONFLICT") {
    agentMessage("✅ Không có nguyên liệu nào xung đột với hồ sơ của bạn nên không cần thay thế.", "#10B981");
    return;
  }

  if (r.mode === "rules") {
    const note = document.createElement("div");
    note.className = "agent-note";
    note.textContent = `Gợi ý theo bộ lọc cơ bản${r.degraded_reason ? ` (${AGENT_DEGRADED[r.degraded_reason] || "AI không khả dụng"})` : ""}.`;
    el.appendChild(note);
  }

  r.substitutions.forEach(item => {
    const card = document.createElement("div");
    card.className = `agent-card sev-${item.severity.toLowerCase()}`;

    const head = document.createElement("div");
    head.className = "agent-card-head";
    const orig = document.createElement("strong");
    orig.textContent = `❌ ${item.original}`;
    const role = document.createElement("span");
    role.className = "agent-role";
    role.textContent = ROLE_LABEL[item.role] || item.role;
    head.append(orig, role);
    card.appendChild(head);

    const why = document.createElement("div");
    why.className = "agent-violates";
    why.textContent = `Xung đột với: ${item.violates.join("; ")}`;
    card.appendChild(why);

    if (!item.options.length) {
      const advice = document.createElement("div");
      advice.className = "agent-advice";
      advice.textContent = item.advice || "Không có thực phẩm thay thế phù hợp.";
      card.appendChild(advice);
    }

    item.options.forEach((opt, idx) => {
      const label = document.createElement("label");
      label.className = "agent-option";
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = `agent-opt-${item.ingredient_number}`;
      radio.checked = agentSelection[item.ingredient_number] === idx;
      radio.addEventListener("change", () => {
        agentSelection[item.ingredient_number] = idx;
        renderAgentSummary();
      });

      const body = document.createElement("div");
      body.className = "agent-option-body";
      const title = document.createElement("div");
      title.className = "agent-option-title";
      const name = document.createElement("strong");
      name.textContent = opt.name_vi;
      const amount = document.createElement("span");
      amount.className = "agent-amount";
      amount.textContent = ` ${Math.round(opt.amount_g)} g${opt.amount_estimated ? " (ước lượng)" : ""}`;
      title.append(name, amount);

      const badges = document.createElement("div");
      badges.className = "agent-badges";
      const safe = document.createElement("span");
      safe.className = "agent-badge badge-safe";
      safe.textContent = "✓ Đã kiểm tra an toàn với hồ sơ";
      const src = document.createElement("span");
      src.className = "agent-badge";
      src.textContent = opt.source === "AGENT" ? "AI chọn" : "Bộ lọc";
      badges.append(safe, src);

      const reason = document.createElement("div");
      reason.className = "agent-why";
      reason.textContent = opt.why;
      const delta = document.createElement("div");
      delta.className = "agent-delta";
      delta.textContent = `${signed(opt.nutrition_delta.calories, " kcal")} · ${signed(opt.nutrition_delta.protein_g, " g đạm")} · ${signed(opt.nutrition_delta.carbs_g, " g carb")} · ${signed(opt.nutrition_delta.fat_g, " g béo")}`;

      body.append(title, badges, reason, delta);
      label.append(radio, body);
      card.appendChild(label);
    });
    el.appendChild(card);
  });

  const summary = document.createElement("div");
  summary.id = "agent-summary";
  summary.className = "agent-summary";
  el.appendChild(summary);

  const disclaimer = document.createElement("p");
  disclaimer.className = "allergy-disclaimer";
  disclaimer.textContent = r.disclaimer || "Thông tin tham khảo, không thay thế tư vấn y tế.";
  el.appendChild(disclaimer);
  renderAgentSummary();
}

function renderAgentSummary() {
  const box = document.getElementById("agent-summary");
  if (!box || !agentResult) return;
  const r = agentResult;
  let cal = r.recipe_before.calories;
  let prot = r.recipe_before.protein_g;
  let allFirst = true;
  r.substitutions.forEach(item => {
    const idx = agentSelection[item.ingredient_number];
    if (idx === undefined) return;
    if (idx !== 0) allFirst = false;
    cal += item.options[idx].nutrition_delta.calories;
    prot += item.options[idx].nutrition_delta.protein_g;
  });
  box.replaceChildren();
  const line1 = document.createElement("div");
  line1.textContent = `Cả công thức: ${Math.round(r.recipe_before.calories)} → ${Math.round(cal)} kcal · đạm ${Math.round(r.recipe_before.protein_g)} → ${Math.round(prot)} g`;
  const line2 = document.createElement("div");
  line2.className = "agent-score";
  // The server scores the best option of each ingredient; any other pick has no server score.
  line2.textContent = allFirst && r.score_after !== null
    ? `Điểm phù hợp: ${Math.round(r.score_before)} → ${Math.round(r.score_after)}/100 (${r.tier_after})`
    : "Điểm phù hợp chỉ hiển thị khi chọn phương án đầu tiên cho mỗi nguyên liệu.";
  box.append(line1, line2);
}
