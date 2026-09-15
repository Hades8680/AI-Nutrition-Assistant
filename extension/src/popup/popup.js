const API_BASE = "http://localhost:8000/api";

let currentToken = null;
let currentRecipeId = null;
let currentSelectedServing = 1.0;
let cachedRecipeData = null;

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

const historyListContainer = document.getElementById("history-list-container");
const historyUserEmail = document.getElementById("history-user-email");
const btnHistory = document.getElementById("btn-history");
const btnCloseHistoryDrawer = document.getElementById("btn-close-history-drawer");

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
  await checkAuthAndLoad();
});

function setupEventListeners() {
  document.getElementById("btn-settings").addEventListener("click", () => {
    historyDrawer.classList.add("hidden");
    profileDrawer.classList.remove("hidden");
    loadUserProfileForm();
  });

  document.getElementById("btn-close-drawer").addEventListener("click", () => {
    profileDrawer.classList.add("hidden");
  });

  if (btnHistory) {
    btnHistory.addEventListener("click", () => {
      profileDrawer.classList.add("hidden");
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

  const btnSyncMacros = document.getElementById("btn-sync-macros");
  if (btnSyncMacros) {
    btnSyncMacros.addEventListener("click", handleSyncMacros);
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



async function getSavedAccounts() {
  let accounts = [];
  if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
    const res = await chrome.storage.local.get(["saved_accounts"]);
    accounts = res.saved_accounts || [];
  } else {
    try {
      accounts = JSON.parse(localStorage.getItem("saved_accounts") || "[]");
    } catch(e) {}
  }
  
  if (!accounts || accounts.length === 0) {
    accounts = [
      { email: "demouser@example.com", password: "secretpassword123" },
      { email: "user_cut@example.com", password: "password123" },
      { email: "user_bulk@example.com", password: "password123" }
    ];
  }
  return accounts;
}

async function saveAccountToList(email, password) {
  let accounts = await getSavedAccounts();
  const existingIdx = accounts.findIndex(a => a.email.toLowerCase() === email.toLowerCase());
  if (existingIdx >= 0) {
    accounts[existingIdx].password = password;
  } else {
    accounts.unshift({ email, password });
  }
  accounts = accounts.slice(0, 8);

  if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
    chrome.storage.local.set({ saved_accounts: accounts });
  } else {
    localStorage.setItem("saved_accounts", JSON.stringify(accounts));
  }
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
        document.getElementById("login-password").value = acc.password || "";
      });
      chip.appendChild(labelSpan);

      const delSpan = document.createElement("span");
      delSpan.className = "account-chip-del";
      delSpan.innerText = "✕";
      delSpan.title = `Xóa tài khoản ${acc.email} khỏi danh sách đã lưu`;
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
  let accounts = await getSavedAccounts();
  accounts = accounts.filter(a => a.email.toLowerCase() !== email.toLowerCase());
  if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
    chrome.storage.local.set({ saved_accounts: accounts });
  } else {
    localStorage.setItem("saved_accounts", JSON.stringify(accounts));
  }
  renderSavedAccounts();
}

async function clearAllSavedAccounts() {
  if (confirm("Bạn có chắc muốn xóa tất cả tài khoản đã lưu?")) {
    if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
      chrome.storage.local.set({ saved_accounts: [] });
    } else {
      localStorage.setItem("saved_accounts", "[]");
    }
    renderSavedAccounts();
  }
}


async function checkAuthAndLoad() {
  if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
    const data = await chrome.storage.local.get(["jwt_token"]);
    currentToken = data.jwt_token || null;
  } else {
    currentToken = localStorage.getItem("jwt_token");
  }

  // Validate existing token — nếu hết hạn thì xóa và re-login
  if (currentToken) {
    try {
      const validateRes = await fetch(`${API_BASE}/users/me`, {
        headers: { Authorization: `Bearer ${currentToken}` }
      });
      if (!validateRes.ok) {
        // Token hết hạn hoặc không hợp lệ → xóa đi
        currentToken = null;
        if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
          chrome.storage.local.remove(["jwt_token", "cached_user_profile", "cached_nut_profile"]);
        } else {
          localStorage.removeItem("jwt_token");
          localStorage.removeItem("cached_user_profile");
          localStorage.removeItem("cached_nut_profile");
        }
      }
    } catch (e) {
      // Nếu fetch lỗi (backend down) thì giữ token, tiếp tục
    }
  }

  if (!currentToken) {
    // Auto-login với demo account
    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: "demouser@example.com", password: "secretpassword123" })
      });
      if (res.ok) {
        const data = await res.json();
        saveToken(data.access_token);
        currentToken = data.access_token;
        updateUserEmailUI(data.email || "demouser@example.com");
      }
    } catch (e) {}
  }

  if (!currentToken) {
    showAuth();
  } else {
    showMain();
    await loadUserProfile();
    triggerPageExtraction();
  }
}

function saveToken(token) {
  currentToken = token;
  if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
    chrome.storage.local.set({ jwt_token: token });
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


let currentUserEmail = "demouser@example.com";

function updateUserEmailUI(email) {
  if (!email) return;
  currentUserEmail = email;
  const currentEmailEl = document.getElementById("current-user-email");
  const drawerEmailEl = document.getElementById("drawer-user-email");
  if (currentEmailEl) currentEmailEl.innerText = email;
  if (drawerEmailEl) drawerEmailEl.innerText = email;
}

async function handleLogin() {
  const email = document.getElementById("login-email").value.trim();
  const password = document.getElementById("login-password").value;
  const statusEl = document.getElementById("auth-status");

  try {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    });
    if (!res.ok) throw new Error("Email hoặc mật khẩu không chính xác.");
    const data = await res.json();
    saveToken(data.access_token);
    updateUserEmailUI(data.email || email);
    await saveAccountToList(email, password);
    showMain();
    await loadUserProfile();
    triggerPageExtraction();
  } catch (err) {
    statusEl.innerText = err.message;
    statusEl.style.color = "#F87171";
  }
}

async function handleRegister() {
  const email = document.getElementById("login-email").value.trim();
  const password = document.getElementById("login-password").value;
  const statusEl = document.getElementById("auth-status");

  try {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password })
    });
    if (!res.ok) throw new Error("Đăng ký không thành công hoặc email đã tồn tại.");
    const data = await res.json();
    saveToken(data.access_token);
    updateUserEmailUI(data.email || email);
    await saveAccountToList(email, password);
    showMain();
    await loadUserProfile();
    triggerPageExtraction();
  } catch (err) {
    statusEl.innerText = err.message;
    statusEl.style.color = "#F87171";
  }
}

function handleLogout() {
  currentToken = null;
  if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
    chrome.storage.local.remove(["jwt_token", "cached_user_profile", "cached_nut_profile"]);
  } else {
    localStorage.removeItem("jwt_token");
    localStorage.removeItem("cached_user_profile");
    localStorage.removeItem("cached_nut_profile");
  }
  profileDrawer.classList.add("hidden");
  showAuth();
}

async function loadUserProfile() {
  if (!currentToken) return;
  try {
    const [meRes, profRes, nutRes] = await Promise.all([
      fetch(`${API_BASE}/users/me`, { headers: { Authorization: `Bearer ${currentToken}` } }),
      fetch(`${API_BASE}/users/me/profile`, { headers: { Authorization: `Bearer ${currentToken}` } }),
      fetch(`${API_BASE}/users/me/nutrition-profile`, { headers: { Authorization: `Bearer ${currentToken}` } })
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
    const res = await fetch(`${API_BASE}/users/me/profile`, {
      headers: { Authorization: `Bearer ${currentToken}` }
    });
    if (res.ok) {
      const data = await res.json();
      document.getElementById("prof-age").value = data.age || 25;
      document.getElementById("prof-sex").value = data.sex || "male";
      document.getElementById("prof-height").value = data.height_cm || 170;
      document.getElementById("prof-weight").value = data.weight_kg || 65;
      document.getElementById("prof-activity").value = data.activity_level || "moderately_active";
      document.getElementById("prof-goal").value = data.goal || "maintenance";
      document.getElementById("prof-target-weight").value = data.target_weight || "";
      document.getElementById("prof-weekly-rate").value = (data.weekly_weight_change_goal !== null && data.weekly_weight_change_goal !== undefined) ? data.weekly_weight_change_goal : "";

      if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
        chrome.storage.local.set({ cached_user_profile: data });
      }
    }
  } catch (e) {
    console.warn("Error fetching user profile form:", e);
  }
}



async function handleSaveProfile() {
  const targetWeightVal = document.getElementById("prof-target-weight").value;
  const weeklyRateVal = document.getElementById("prof-weekly-rate").value;

  const payload = {
    age: parseInt(document.getElementById("prof-age").value, 10),
    sex: document.getElementById("prof-sex").value,
    height_cm: parseFloat(document.getElementById("prof-height").value),
    weight_kg: parseFloat(document.getElementById("prof-weight").value),
    activity_level: document.getElementById("prof-activity").value,
    goal: document.getElementById("prof-goal").value,
    target_weight: targetWeightVal ? parseFloat(targetWeightVal) : null,
    weekly_weight_change_goal: weeklyRateVal ? parseFloat(weeklyRateVal) : null,
    meal_frequency: 3,
    dietary_preferences: [],
    allergies: [],
    food_restrictions: [],
    disliked_foods: [],
    preferred_foods: []
  };

  try {
    const res = await fetch(`${API_BASE}/users/me/profile`, {
      method: "PUT",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${currentToken}`
      },
      body: JSON.stringify(payload)
    });
    if (res.ok) {
      const savedProf = await res.json();
      if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
        chrome.storage.local.set({ cached_user_profile: savedProf });
      }
      profileDrawer.classList.add("hidden");
      await loadUserProfile();
      reAnalyzeServing();
    } else {
      const err = await res.json().catch(() => ({}));
      alert(err.detail || "Không thể cập nhật hồ sơ.");
    }
  } catch (e) {
    alert("Không thể kết nối tới máy chủ khi lưu hồ sơ.");
  }

}

let currentAnalysisData = null;

async function handleSyncMacros() {
  const syncStatusEl = document.getElementById("sync-status");
  if (syncStatusEl) {
    syncStatusEl.innerText = "⏳ Đang kết nối Macros-Calculator...";
    syncStatusEl.style.color = "#38BDF8";
  }


  try {
    const res = await fetch(`${API_BASE}/users/sync-macros-calculator`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${currentToken}`
      },
      body: JSON.stringify({})
    });

    if (res.ok) {
      if (syncStatusEl) {
        syncStatusEl.innerText = "✅ Đã đồng bộ thành công!";
        syncStatusEl.style.color = "#10B981";
      }
      await loadUserProfile();
      loadUserProfileForm();
      reAnalyzeServing();
    } else {
      const err = await res.json().catch(() => ({}));
      if (syncStatusEl) {
        syncStatusEl.innerText = `⚠️ ${err.detail || "Không thể đồng bộ"}`;
        syncStatusEl.style.color = "#F87171";
      }
    }
  } catch (err) {
    if (syncStatusEl) {
      syncStatusEl.innerText = "⚠️ Lỗi kết nối tới Middleware/Macros-Calculator.";
      syncStatusEl.style.color = "#F87171";
    }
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

        // First attempt message to already injected content script
        chrome.tabs.sendMessage(tab.id, { action: "EXTRACT_RECIPE" }, (response) => {
          if (!chrome.runtime.lastError && response && response.data && response.data.raw_ingredients_text && response.data.raw_ingredients_text.length > 0) {
            showMain();
            cachedRecipeData = response.data;
            analyzeRecipe(response.data);
          } else {
            // Programmatically inject and execute if content script wasn't active on this tab
            if (chrome.scripting && chrome.scripting.executeScript && tab.id) {
              chrome.scripting.executeScript({
                target: { tabId: tab.id },
                files: ["src/content/content_script.js"]
              }, () => {
                // Retry sendMessage after injection
                chrome.tabs.sendMessage(tab.id, { action: "EXTRACT_RECIPE" }, (retryResponse) => {
                  if (retryResponse && retryResponse.data && retryResponse.data.raw_ingredients_text && retryResponse.data.raw_ingredients_text.length > 0) {
                    showMain();
                    cachedRecipeData = retryResponse.data;
                    analyzeRecipe(retryResponse.data);
                  } else {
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
  analyzeRecipe(demoRecipe);
}

async function analyzeRecipe(recipePayload) {
  try {
    recipeNameEl.innerText = recipePayload.name || "Đang phân tích món ăn...";

    const res = await fetch(`${API_BASE}/recipes/analyze`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${currentToken}`
      },
      body: JSON.stringify({
        ...recipePayload,
        selected_serving: currentSelectedServing
      })
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || "Không thể phân tích công thức");
    }
    const data = await res.json();
    renderAnalysisResult(data);
  } catch (err) {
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
        a.download = `recipe_nutrition_${currentRecipeId}.${format}`;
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
    const safeName = (data.name || "cong_thuc_mon_an").replace(/[^a-zA-Z0-9_\u00C0-\u1EF9]/g, "_");
    
    if (format === "json") {
      const jsonStr = JSON.stringify(data, null, 2);
      const blob = new Blob([jsonStr], { type: "application/json;charset=utf-8" });
      const blobUrl = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = blobUrl;
      a.download = `${safeName}_nutrition.json`;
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
      a.download = `${safeName}_nutrition.csv`;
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
    const res = await fetch(`${API_BASE}/recipes/history`, {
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

      const dateStr = item.analyzed_at ? new Date(item.analyzed_at).toLocaleString("vi-VN") : "Gần đây";

      card.innerHTML = `
        <div class="history-header-row">
          <strong class="history-recipe-name">${item.recipe_name}</strong>
          <div class="history-card-actions">
            <span class="history-score-badge" style="background: ${badgeColor}22; color: ${badgeColor}; border: 1px solid ${badgeColor}55;">
              ${score}/100 • ${tier}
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
        fetchRecipeDetails(item.recipe_id);
      });

      historyListContainer.appendChild(card);
    });
  } catch (err) {
    historyListContainer.innerHTML = `<div class="history-empty" style="color: #F87171;">⚠️ Lỗi: ${err.message}</div>`;
  }
}

async function deleteHistoryItem(historyId) {
  if (!historyId) return;
  try {
    const res = await fetch(`${API_BASE}/recipes/history/${historyId}`, {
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
      const res = await fetch(`${API_BASE}/recipes/history`, {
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

async function fetchRecipeDetails(recipeId) {
  if (!recipeId) return;
  try {
    const res = await fetch(`${API_BASE}/recipes/${recipeId}`, {
      headers: { Authorization: `Bearer ${currentToken}` }
    });
    if (res.ok) {
      const rec = await res.json();
      showMain();
      cachedRecipeData = {
        name: rec.name,
        source_url: rec.source_url,
        servings: rec.servings,
        raw_ingredients_text: (rec.ingredients || []).map(i => `${i.quantity} ${i.unit} ${i.name}`.trim()),
        instructions: rec.instructions
      };
      analyzeRecipe(cachedRecipeData);
    }
  } catch (e) {
    console.warn("Could not fetch recipe details:", e);
  }
}



