/*
 * Trung Tâm Dữ Liệu - the page where a person manages their data from the extension.
 *
 * Two services, one account: Macros Calculator owns the account, profile, allergies,
 * meals and weights; the AI backend owns the analysis history. This page signs in to
 * Macros and sends the same token to both. All network access goes through
 * DataClient; nothing here builds a URL by hand.
 *
 * Rules the whole page follows:
 *  - Text from servers/files is only ever put in with textContent (helper h()).
 *  - A delete waits 8 s behind an Undo; the page flushes pending deletes when it closes.
 *  - The offline copy is read-only and labelled with its age. No edit is ever queued.
 *  - Bulk or irreversible actions need a typed confirmation.
 */
(function () {
  "use strict";

  var AI_BASE = "http://localhost:8000/api";
  var MACROS_BASE = "http://localhost:8001/api";
  var VERSION = (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.getManifest)
    ? chrome.runtime.getManifest().version : "dev";

  var storage = StorageAdapter.create();
  var cache = LocalCache.create({ storage: storage });
  var token = null;
  var me = null;
  var activeTab = null;

  // ------------------------------------------------------------------ helpers

  function h(tag, props, children) {
    var node = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) {
      var v = props[k];
      if (v === undefined || v === null || v === false) return;
      if (k === "text") node.textContent = v;
      else if (k === "class") node.className = v;
      else if (k.slice(0, 2) === "on") node.addEventListener(k.slice(2), v);
      else if (k === "value") node.value = v;
      else if (k === "checked" || k === "disabled" || k === "hidden") node[k] = !!v;
      else node.setAttribute(k, v === true ? "" : v);
    });
    [].concat(children || []).forEach(function (c) {
      if (c === null || c === undefined || c === false) return;
      node.appendChild(typeof c === "string" || typeof c === "number" ? document.createTextNode(String(c)) : c);
    });
    return node;
  }
  function $(id) { return document.getElementById(id); }
  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function fmtDate(iso) { return iso ? new Date(iso).toLocaleString("vi-VN") : "—"; }
  function fmtNum(n, d) { return n == null ? "—" : Number(n).toLocaleString("vi-VN", { maximumFractionDigits: d == null ? 1 : d }); }
  function todayIso() { var d = new Date(); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); }

  function toast(message, isError) {
    var t = h("div", { class: "toast" + (isError ? " error" : ""), text: message });
    $("toasts").appendChild(t);
    setTimeout(function () { t.remove(); }, isError ? 8000 : 4000);
  }
  function fail(e) { toast(e && e.message ? e.message : "Có lỗi xảy ra.", true); }

  function download(filename, text, type) {
    var url = URL.createObjectURL(new Blob([text], { type: type || "application/json" }));
    var a = h("a", { href: url, download: filename });
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  function showBanner(text) {
    var b = $("offline-banner");
    b.hidden = !text;
    b.textContent = text || "";
  }

  /** Fetch with offline fallback. Returns {value, savedAt|null, stale}. Throws only if there is no copy either. */
  async function cached(name, fetcher, trim) {
    try {
      var value = await fetcher();
      await cache.put(name, value, trim ? { trim: trim } : undefined);
      showBanner("");
      return { value: value, savedAt: null, stale: false };
    } catch (e) {
      if (e && (e.kind === "network" || e.isOutage)) {
        var copy = await cache.get(name);
        if (copy) {
          showBanner("Không kết nối được máy chủ. Đang hiển thị bản sao lưu tạm lúc " + fmtDate(copy.savedAt) + " ("
            + LocalCache.describeAge(copy.savedAt) + "). Dữ liệu này chỉ để xem — chưa thể chỉnh sửa.");
          return { value: copy.value, savedAt: copy.savedAt, stale: true };
        }
      }
      throw e;
    }
  }

  // ------------------------------------------------------------------- client

  var client = DataClient.create({
    aiBase: AI_BASE,
    macrosBase: MACROS_BASE,
    getToken: async function () { return token; },
    onUnauthorized: function () { showLogin("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại."); }
  });

  var undo = UndoQueue.create({
    delayMs: 8000,
    onChange: renderUndo,
    onError: function (item, err) {
      toast("Không xóa được “" + item.label + "”: " + err.message, true);
      if (activeTab) openTab(activeTab, true);
    },
    // Pages showing server-side totals: refresh them once the delete has really happened.
    onCommitted: function () { if (activeTab === "overview" || activeTab === "eaten" || activeTab === "plan") openTab(activeTab, true); }
  });
  var undoHidden = {}; // ids waiting behind the Undo bar, hidden from lists

  function renderUndo(list) {
    undoHidden = {};
    list.forEach(function (i) { undoHidden[i.id] = true; });
    var bar = $("undo");
    clear(bar);
    bar.hidden = list.length === 0;
    if (!list.length) return;
    var last = list[list.length - 1];
    bar.appendChild(h("span", { text: "Đã xóa “" + last.label + "”" + (list.length > 1 ? " (+" + (list.length - 1) + ")" : "") }));
    bar.appendChild(h("button", { type: "button", text: "Hoàn tác", onclick: function () {
      undo.undo(last.id);
      if (activeTab) openTab(activeTab, true);
    } }));
  }

  window.addEventListener("pagehide", function () { undo.flush(); });

  // -------------------------------------------------------------------- login

  function showLogin(message) {
    token = null;
    me = null;
    storage.remove(["jwt_token"]);
    $("app").hidden = true;
    $("account").hidden = true;
    $("login").hidden = false;
    $("login-error").textContent = message || "";
    $("login-password").value = "";
    $("login-email").focus();
  }

  $("login-form").addEventListener("submit", async function (e) {
    e.preventDefault();
    var btn = e.target.querySelector("button[type=submit]");
    btn.disabled = true;
    $("login-error").textContent = "";
    try {
      var res = await client.macros.login($("login-email").value.trim(), $("login-password").value);
      token = res.access_token;
      await storage.set({ jwt_token: token });
      $("login-password").value = "";
      await start();
    } catch (err) {
      $("login-error").textContent = err.kind === "auth" || err.status === 401 ? "Sai email hoặc mật khẩu." : err.message;
    } finally { btn.disabled = false; }
  });

  $("btn-logout").addEventListener("click", async function () {
    await undo.flush();
    await storage.remove(["jwt_token"]);
    await cache.clear();
    showLogin("Đã đăng xuất. Bản sao tạm trên máy đã được xóa.");
  });

  // --------------------------------------------------------------------- tabs

  var TABS = [
    { id: "overview", label: "Tổng quan", render: renderOverview },
    { id: "profile", label: "Hồ sơ & Dị ứng", render: renderProfile },
    { id: "recipes", label: "Công thức", render: renderRecipes },
    { id: "plan", label: "Kế hoạch tuần", render: renderPlan },
    { id: "eaten", label: "Đã ăn", render: renderEaten },
    { id: "history", label: "Lịch sử quét", render: renderHistory },
    { id: "meals", label: "Bữa ăn", render: renderMeals },
    { id: "stats", label: "Thống kê", render: renderStats },
    { id: "weights", label: "Cân nặng", render: renderWeights },
    { id: "backup", label: "Sao lưu & Khôi phục", render: renderBackup },
    { id: "privacy", label: "Quyền riêng tư", render: renderPrivacy }
  ];

  function buildTabs() {
    var nav = $("tabs");
    clear(nav);
    TABS.forEach(function (t, i) {
      nav.appendChild(h("button", {
        role: "tab", id: "tab-" + t.id, "aria-controls": "main", "aria-selected": "false", tabindex: i === 0 ? "0" : "-1",
        // Clicking the tab already shown reloads it: the hash does not change, so no hashchange fires.
        text: t.label, onclick: function () { if (location.hash.slice(1) === t.id) openTab(t.id, true); else location.hash = t.id; },
        onkeydown: function (e) {
          var idx = TABS.indexOf(t);
          var next = e.key === "ArrowRight" ? idx + 1 : e.key === "ArrowLeft" ? idx - 1 : e.key === "Home" ? 0 : e.key === "End" ? TABS.length - 1 : null;
          if (next === null) return;
          e.preventDefault();
          location.hash = TABS[(next + TABS.length) % TABS.length].id;
          $("tab-" + TABS[(next + TABS.length) % TABS.length].id).focus();
        }
      }));
    });
  }

  var renderToken = 0;
  async function openTab(id, keepScroll) {
    var tab = TABS.filter(function (t) { return t.id === id; })[0] || TABS[0];
    activeTab = tab.id;
    TABS.forEach(function (t) {
      var b = $("tab-" + t.id);
      b.setAttribute("aria-selected", String(t.id === tab.id));
      b.tabIndex = t.id === tab.id ? 0 : -1;
    });
    var main = $("main");
    main.setAttribute("aria-labelledby", "tab-" + tab.id);
    var my = ++renderToken;
    var y = window.scrollY;
    clear(main);
    main.appendChild(h("p", { class: "muted", text: "Đang tải…" }));
    try {
      var content = await tab.render();
      if (my !== renderToken) return; // the person already moved on
      clear(main);
      main.appendChild(content);
      if (keepScroll) window.scrollTo(0, y);
    } catch (e) {
      if (my !== renderToken) return;
      clear(main);
      if (e && e.kind === "auth") return;
      main.appendChild(h("div", { class: "card" }, [h("h2", { text: "Không tải được" }), h("p", { class: "error", text: e.message || "Lỗi không xác định." }),
        h("button", { class: "btn", type: "button", text: "Thử lại", onclick: function () { openTab(tab.id); } })]));
    }
  }
  window.addEventListener("hashchange", function () { if (me) openTab(location.hash.slice(1)); });

  // Meals are logged elsewhere too (the popup, the side panel, Macros itself), and a tab
  // drawn earlier would keep showing yesterday's numbers. Views with nothing to type into
  // are redrawn when the page is shown again, and when the popup says it logged a meal.
  var AUTO_REFRESH = { overview: true, stats: true, eaten: true };
  function refreshIfShown() {
    if (me && activeTab && AUTO_REFRESH[activeTab] && document.visibilityState === "visible") openTab(activeTab, true);
  }
  document.addEventListener("visibilitychange", refreshIfShown);
  if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.onChanged) {
    chrome.storage.onChanged.addListener(function (changes, area) {
      if (area !== "local" || !changes.data_changed_at) return;
      // The plan has pickers open while the person works, so it is not redrawn on every
      // focus change, only when something was logged or added from the popup.
      if (me && activeTab === "plan" && document.visibilityState === "visible") openTab("plan", true);
      else refreshIfShown();
    });
  }

  // --------------------------------------------------------------- status/boot

  async function checkServices() {
    function mark(id, name, p) {
      p.then(function () { $(id).className = "chip ok"; $(id).textContent = name + ": hoạt động"; },
        function () { $(id).className = "chip bad"; $(id).textContent = name + ": không kết nối"; });
    }
    mark("chip-ai", "AI", client.ai.health());
    mark("chip-macros", "Macros", client.macros.health());
  }

  async function start() {
    checkServices();
    // Before anything reads the cache: a copy saved for another account (the
    // popup can switch accounts without coming through here) is dropped.
    await cache.claim(LocalCache.ownerFromToken(token));
    try {
      me = await client.macros.me();
    } catch (e) {
      if (e.kind === "auth") return; // onUnauthorized already showed the login
      if (e.kind === "network") {
        var copy = await cache.get("me");
        if (copy) me = copy.value; else { showLogin("Không kết nối được Macros Calculator."); return; }
      } else { fail(e); return; }
    }
    await cache.put("me", { email: me.email });
    $("login").hidden = true;
    $("app").hidden = false;
    $("account").hidden = false;
    $("account-email").textContent = me.email;
    buildTabs();
    openTab(location.hash.slice(1));
  }

  // ----------------------------------------------------------------- Tổng quan

  async function renderOverview() {
    var results = await Promise.all([
      cached("summary", client.ai.summary).catch(function (e) { return { error: e }; }),
      cached("dietary", client.macros.dietary.get).catch(function (e) { return { error: e }; })
    ]);
    var summary = results[0], dietary = results[1];
    var usage = await cache.usage(); // after the fetches above have stored their copies
    var d = dietary.error ? null : DietaryRules.fromServer(dietary.value);
    var count = d ? DietaryRules.keys().reduce(function (n, k) { return n + d[k].length; }, 0) : null;
    var pct = Math.min(100, Math.round(usage.totalBytes / usage.maxBytes * 100));

    return h("div", {}, [
      h("div", { class: "card" }, [h("h2", { text: "Dữ liệu của bạn" }), h("div", { class: "grid" }, [
        stat(summary.error ? "—" : summary.value.history_count, "lần quét / phân tích"),
        stat(summary.error ? "—" : summary.value.recipe_count, "công thức đã lưu"),
        stat(summary.error ? "—" : (summary.value.eaten_count || 0), "bữa đã ăn (đã gửi sang Macros)"),
        stat(count === null ? "—" : count, "mục dị ứng / ăn kiêng")
      ]),
        summary.error ? null : h("p", { class: "muted", text: summary.value.eaten_count
          ? "Đã ăn " + summary.value.eaten_recipe_count + " món khác nhau · lần gần nhất: " + summary.value.last_eaten_on + ". Xem ở tab “Đã ăn”."
          : "Chưa ghi món nào vào bữa ăn. Quét một công thức chỉ lưu vào “Lịch sử quét”; bấm “Ghi vào bữa ăn” khi bạn thực sự ăn." }),
        summary.error ? h("p", { class: "error", text: "Lịch sử: " + summary.error.message }) :
          h("p", { class: "muted", text: summary.value.history_count
            ? "Phân tích đầu tiên: " + fmtDate(summary.value.oldest_analysis) + " · gần nhất: " + fmtDate(summary.value.newest_analysis)
            : "Chưa có phân tích nào." }),
        summary.error ? null : h("p", { class: "muted", text: "Trợ lý thay thế hôm nay: " + summary.value.agent_runs_today + "/" + summary.value.agent_daily_limit + " lượt." })
      ]),
      h("div", { class: "card" }, [h("h2", { text: "Bản sao tạm trên máy" }),
        h("p", { class: "muted", text: "Chỉ để xem khi mất kết nối. Dùng " + fmtNum(usage.totalBytes / 1024, 0) + " KB / " + fmtNum(usage.maxBytes / 1024, 0) + " KB." }),
        h("div", { class: "bar", role: "img", "aria-label": "Đã dùng " + pct + "%" }, [h("i", { style: "width:" + pct + "%" })])]),
      h("div", { class: "card" }, [h("h2", { text: "Dữ liệu nằm ở đâu?" }),
        h("p", { text: "Tài khoản, hồ sơ, dị ứng, bữa ăn, cân nặng: Macros Calculator. Lịch sử quét công thức và danh sách món đã ăn: máy chủ AI. Tiện ích không lưu mật khẩu của bạn." })])
    ]);
  }
  function stat(value, label) { return h("div", { class: "stat" }, [h("b", { text: String(value) }), label]); }

  // ---------------------------------------------------------- Hồ sơ & Dị ứng

  var dietaryDraft = null, dietarySnapshot = null;

  async function renderProfile() {
    var res = await cached("dietary", client.macros.dietary.get);
    var readOnly = res.stale;
    dietarySnapshot = DietaryRules.fromServer(res.value);
    dietaryDraft = JSON.parse(JSON.stringify(dietarySnapshot));

    var saveBtn = h("button", { class: "btn btn-primary", type: "button", text: "Lưu thay đổi", disabled: true });
    var dirty = h("span", { class: "muted", "aria-live": "polite" });
    var wrap = h("div", { class: "card" }, [h("h2", { text: "Dị ứng & chế độ ăn" }),
      h("p", { class: "muted", text: "Dùng để cảnh báo trên trang công thức và chấm điểm phù hợp. Lưu vào Macros Calculator." })]);

    function refresh() {
      var changed = Object.keys(DietaryRules.buildPatch(dietarySnapshot, dietaryDraft)).length > 0;
      saveBtn.disabled = !changed || readOnly;
      dirty.textContent = changed ? "● Có thay đổi chưa lưu" : "";
    }

    DietaryRules.LISTS.forEach(function (list) {
      var chips = h("div", { class: "chips", role: "list" });
      var err = h("p", { class: "error", role: "alert" });
      var input = h("input", { type: "text", id: "add-" + list.key, maxlength: "80", placeholder: list.hint, disabled: readOnly, "aria-describedby": "err-" + list.key, style: "min-width:260px" });
      err.id = "err-" + list.key;

      function draw() {
        clear(chips);
        dietaryDraft[list.key].forEach(function (item) {
          chips.appendChild(h("span", { class: "pill", role: "listitem" }, [item,
            h("button", { type: "button", "aria-label": "Xóa " + item, disabled: readOnly, text: "×", onclick: function () {
              dietaryDraft[list.key] = DietaryRules.removeItem(dietaryDraft[list.key], item);
              draw(); refresh();
            } })]));
        });
        if (!dietaryDraft[list.key].length) chips.appendChild(h("span", { class: "muted", text: "Chưa có mục nào." }));
      }
      function add() {
        var r = DietaryRules.addItem(dietaryDraft[list.key], input.value);
        err.textContent = r.error;
        if (!r.ok) return;
        dietaryDraft[list.key] = r.list;
        input.value = "";
        draw(); refresh();
      }
      input.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); add(); } });
      draw();
      wrap.appendChild(h("h3", { text: list.label + " (" + "tối đa " + DietaryRules.MAX_ITEMS + ")" }));
      wrap.appendChild(chips);
      wrap.appendChild(h("div", { class: "row" }, [input, h("button", { class: "btn", type: "button", text: "Thêm", disabled: readOnly, onclick: add })]));
      wrap.appendChild(err);
    });

    saveBtn.addEventListener("click", async function () {
      saveBtn.disabled = true;
      try {
        var saved = await client.macros.dietary.patch(DietaryRules.buildPatch(dietarySnapshot, dietaryDraft));
        await cache.put("dietary", saved);
        toast("Đã lưu hồ sơ dị ứng.");
        openTab("profile", true);
      } catch (e) { fail(e); refresh(); }
    });
    wrap.appendChild(h("div", { class: "row" }, [saveBtn, dirty]));
    refresh();

    var body = await cached("settings", client.macros.settings.get).catch(function () { return null; });
    var s = body && body.value;
    var sexLabel = { male: "Nam", female: "Nữ" };
    var info = h("div", { class: "card" }, [h("h2", { text: "Hồ sơ cơ thể" }),
      s ? h("div", { class: "grid" }, [stat(fmtNum(s.height_cm), "chiều cao (cm)"), stat(s.birth_date || "—", "ngày sinh"),
        stat(sexLabel[s.sex] || "—", "giới tính"), stat(fmtNum(s.calorie_goal, 0), "mục tiêu kcal/ngày")])
        : h("p", { class: "muted", text: "Chưa đọc được hồ sơ cơ thể." }),
      h("p", { class: "muted", text: "Muốn đổi chiều cao, mục tiêu, mức vận động? Mở Macros Calculator → Cài đặt. Phần này chỉ để xem." })]);
    return h("div", {}, [wrap, info]);
  }

  // -------------------------------------------------------- Lịch sử phân tích

  var historyState = { q: "", severity: "", scoreMin: "", scoreMax: "", from: "", to: "", sort: "analyzed_desc", offset: 0, limit: 20 };
  var historyFilterError = ""; // shown once above the list after a filter had to be dropped

  /** Why these filter values cannot be used, in Vietnamese, or "" when they can. */
  function filterProblem(scoreMin, scoreMax, from, to) {
    var lo = scoreMin === "" ? null : Number(scoreMin), hi = scoreMax === "" ? null : Number(scoreMax);
    if ((lo !== null && !(lo >= 0 && lo <= 100)) || (hi !== null && !(hi >= 0 && hi <= 100))) return "Điểm phải từ 0 đến 100.";
    if (lo !== null && hi !== null && lo > hi) return "“Điểm từ” không được lớn hơn “đến”.";
    if (from && to && from > to) return "“Từ ngày” không được sau “Đến ngày”.";
    return "";
  }
  var historySelected = {};

  // Must match `Severity` in backend/app/schemas/data_management.py: the server
  // rejects any other value (422) and returns these exact upper-case strings.
  var SEVERITY_OPTIONS = [["", "Tất cả"], ["NONE", "Không cảnh báo"], ["NOTICE", "Lưu ý"], ["WARNING", "Cảnh báo"], ["CRITICAL", "Nghiêm trọng"]];
  var SEVERITY_LABEL = { NOTICE: "Lưu ý", WARNING: "Cảnh báo", CRITICAL: "Nghiêm trọng" };

  /**
   * The allergy tag of a history row or recipe. "an toàn" only when every check ran
   * (status OK) and found nothing: PARTIAL means hidden ingredients were not
   * checked, and must never read as safe.
   */
  function allergyTag(it) {
    if (SEVERITY_LABEL[it.allergy_severity]) {
      return h("span", { class: it.allergy_severity === "NOTICE" ? "tag" : "tag danger", text: SEVERITY_LABEL[it.allergy_severity] });
    }
    if (it.allergy_status === "OK") return h("span", { class: "tag ok", text: "an toàn" });
    if (it.allergy_status === "PARTIAL") {
      return h("span", { class: "tag", text: "chưa kiểm tra đủ", title: "Chưa kiểm tra thành phần ẩn trong gia vị/nước sốt. Hãy tự đọc kỹ thành phần nếu bạn bị dị ứng." });
    }
    if (it.allergy_status === "NOT_APPLICABLE") return h("span", { class: "muted", text: "hồ sơ không có dị ứng" });
    return h("span", { class: "muted", text: "chưa kiểm tra" });
  }

  /** "đã ăn" when an analysis (or recipe) was sent to Macros as a meal; only scanned otherwise. */
  function eatenTag(n) {
    return n > 0 ? h("span", { class: "tag ok", text: n > 1 ? "đã ăn ×" + n : "đã ăn", title: "Đã ghi vào bữa ăn (Macros)" })
      : h("span", { class: "muted", text: "chỉ quét" });
  }

  function historyParamsHaveFilters() {
    var s = historyState;
    return !!(s.q || s.severity || s.scoreMin !== "" || s.scoreMax !== "" || s.from || s.to || s.offset);
  }

  function historyParams() {
    var s = historyState, p = { limit: s.limit, offset: s.offset, sort: s.sort };
    if (s.q) p.q = s.q;
    if (s.severity) p.severity = s.severity;
    if (s.scoreMin !== "") p.score_min = s.scoreMin;
    if (s.scoreMax !== "") p.score_max = s.scoreMax;
    if (s.from) p.from = s.from;
    if (s.to) p.to = s.to;
    return p;
  }

  async function renderHistory() {
    var res;
    try {
      res = await cached("history:page", function () { return client.ai.history.list(historyParams()); },
        function (v) { return Object.assign({}, v, { items: v.items.slice(0, Math.max(1, Math.floor(v.items.length / 2))) }); });
    } catch (e) {
      // The server refused the filters: drop them and show the list, rather than an
      // error page with no filter form to correct them from.
      if (e && e.status === 422 && historyParamsHaveFilters()) {
        historyState = { q: "", severity: "", scoreMin: "", scoreMax: "", from: "", to: "", sort: "analyzed_desc", offset: 0, limit: 20 };
        historyFilterError = "Bộ lọc không hợp lệ nên đã được bỏ. Hãy chọn lại.";
        return renderHistory();
      }
      throw e;
    }
    var page = res.value, readOnly = res.stale;
    var items = page.items.filter(function (i) { return !undoHidden[i.id]; });

    function field(label, node) { return h("div", {}, [h("label", { text: label, for: node.id }), node]); }
    var q = h("input", { id: "h-q", type: "search", value: historyState.q, placeholder: "Tên công thức…" });
    var sev = h("select", { id: "h-sev" }, SEVERITY_OPTIONS
      .map(function (o) { return h("option", { value: o[0], text: o[1], selected: historyState.severity === o[0] }); }));
    var smin = h("input", { id: "h-smin", type: "number", min: "0", max: "100", value: historyState.scoreMin, style: "width:80px" });
    var smax = h("input", { id: "h-smax", type: "number", min: "0", max: "100", value: historyState.scoreMax, style: "width:80px" });
    var from = h("input", { id: "h-from", type: "date", value: historyState.from });
    var to = h("input", { id: "h-to", type: "date", value: historyState.to });
    var sort = h("select", { id: "h-sort" }, [["analyzed_desc", "Mới nhất"], ["analyzed_asc", "Cũ nhất"], ["score_desc", "Điểm cao"], ["score_asc", "Điểm thấp"], ["name_asc", "Tên A-Z"]]
      .map(function (o) { return h("option", { value: o[0], text: o[1], selected: historyState.sort === o[0] }); }));
    var filterError = h("p", { class: "error", role: "alert", text: historyFilterError });
    historyFilterError = "";
    function apply() {
      // Checked here as well as on the server: a rejected filter used to replace the
      // whole tab with an error, taking the filter form (and the way out) with it.
      var problem = filterProblem(smin.value, smax.value, from.value, to.value);
      if (problem) { filterError.textContent = problem; return; }
      historyState = Object.assign(historyState, { q: q.value.trim(), severity: sev.value, scoreMin: smin.value, scoreMax: smax.value, from: from.value, to: to.value, sort: sort.value, offset: 0 });
      historySelected = {};
      openTab("history");
    }
    var filters = h("form", { class: "row", onsubmit: function (e) { e.preventDefault(); apply(); } }, [
      field("Tìm", q), field("Cảnh báo dị ứng", sev), field("Điểm từ", smin), field("đến", smax), field("Từ ngày", from), field("Đến ngày", to), field("Sắp xếp", sort),
      h("button", { class: "btn btn-primary", type: "submit", text: "Lọc" }),
      h("button", { class: "btn", type: "button", text: "Xóa bộ lọc", onclick: function () {
        historyState = { q: "", severity: "", scoreMin: "", scoreMax: "", from: "", to: "", sort: "analyzed_desc", offset: 0, limit: 20 };
        historySelected = {}; openTab("history");
      } })]);

    var bulk = h("button", { class: "btn btn-danger", type: "button", text: "Xóa đã chọn", disabled: true });
    function selectedIds() { return Object.keys(historySelected).filter(function (k) { return historySelected[k]; }); }
    function syncBulk() { var n = selectedIds().length; bulk.disabled = n === 0 || readOnly; bulk.textContent = n ? "Xóa " + n + " mục đã chọn" : "Xóa đã chọn"; }

    var tbody = h("tbody");
    items.forEach(function (it) {
      var cb = h("input", { type: "checkbox", "aria-label": "Chọn " + it.recipe_name, checked: !!historySelected[it.id], disabled: readOnly,
        onchange: function (e) { historySelected[it.id] = e.target.checked; syncBulk(); } });
      var detailRow = h("tr", { hidden: true }, [h("td", { colspan: "8" })]);
      var sevTag = allergyTag(it);
      tbody.appendChild(h("tr", {}, [
        h("td", {}, [cb]),
        h("td", {}, [h("button", { class: "btn-link", type: "button", text: it.recipe_name, "aria-expanded": "false", onclick: async function (e) {
          var btn = e.target;
          if (!detailRow.hidden) { detailRow.hidden = true; btn.setAttribute("aria-expanded", "false"); return; }
          detailRow.hidden = false; btn.setAttribute("aria-expanded", "true");
          var cell = detailRow.firstChild; clear(cell); cell.appendChild(h("span", { class: "muted", text: "Đang tải…" }));
          try { var d = await client.ai.history.detail(it.id); clear(cell); cell.appendChild(historyDetail(d, readOnly)); } catch (err) { clear(cell); cell.appendChild(h("span", { class: "error", text: err.message })); }
        } })]),
        h("td", { class: "num", text: fmtNum(it.compatibility_score, 0) }),
        h("td", {}, [sevTag]),
        h("td", { class: "num", text: fmtNum(it.calories_per_serving, 0) }),
        h("td", {}, [eatenTag(it.eaten_count)]),
        h("td", { text: fmtDate(it.analyzed_at) }),
        h("td", {}, [h("button", { class: "btn", type: "button", text: "Xóa", disabled: readOnly, "aria-label": "Xóa " + it.recipe_name, onclick: function () {
          undo.enqueue({ id: it.id, label: it.recipe_name, commit: function () { return client.ai.history.remove(it.id, true); } });
          openTab("history", true);
        } })])
      ]));
      tbody.appendChild(detailRow);
    });
    bulk.addEventListener("click", async function () {
      var ids = selectedIds();
      var ok = await ConfirmDialog.ask({ title: "Xóa " + ids.length + " lần phân tích?", message: "Không thể hoàn tác.", danger: true, requireText: "XOA", confirmLabel: "Xóa vĩnh viễn" });
      if (!ok.ok) return;
      try {
        var r = await client.ai.history.bulkRemove(ids);
        historySelected = {};
        toast("Đã xóa " + r.deleted + " lần phân tích.");
        openTab("history");
      } catch (e) { fail(e); }
    });
    syncBulk();

    var from1 = page.total ? page.offset + 1 : 0, to1 = page.offset + page.items.length;
    var pager = h("div", { class: "pager" }, [
      h("span", { class: "muted", text: from1 + "–" + to1 + " / " + page.total + (page.truncated ? " (đã giới hạn khi lọc)" : "") }),
      h("button", { class: "btn", type: "button", text: "← Trước", disabled: page.offset === 0 || readOnly, onclick: function () { historyState.offset = Math.max(0, page.offset - page.limit); openTab("history"); } }),
      h("button", { class: "btn", type: "button", text: "Sau →", disabled: page.offset + page.limit >= page.total || readOnly, onclick: function () { historyState.offset = page.offset + page.limit; openTab("history"); } })]);

    var exportBtn = h("button", { class: "btn", type: "button", text: "Tải lịch sử (JSON)", disabled: readOnly, onclick: async function () {
      try { download("lich-su-phan-tich-" + todayIso() + ".json", JSON.stringify(await client.ai.exportData(), null, 2)); toast("Đã tải lịch sử."); } catch (e) { fail(e); }
    } });

    return h("div", { class: "card" }, [h("h2", { text: "Lịch sử quét" }),
      h("p", { class: "muted", text: "Mọi lần bạn quét / phân tích một công thức, kể cả món chưa ăn. Món bạn đã ghi vào bữa ăn có nhãn “đã ăn” và nằm riêng ở tab “Đã ăn”." }),
      filters, filterError,
      h("div", { class: "row" }, [bulk, exportBtn]),
      items.length ? h("table", {}, [h("thead", {}, [h("tr", {}, [h("th", { text: "" }), h("th", { text: "Công thức" }), h("th", { class: "num", text: "Điểm" }),
        h("th", { text: "Dị ứng" }), h("th", { class: "num", text: "kcal/phần" }), h("th", { text: "Đã ăn?" }), h("th", { text: "Phân tích lúc" }), h("th", { text: "" })])]), tbody])
        : h("p", { class: "muted", text: "Không có lần phân tích nào khớp." }),
      pager]);
  }

  var PENALTY_LABEL = { HEALTH_CONDITION: "Tình trạng sức khỏe", PREFERENCE: "Kiêng / sở thích / không thích" };
  var MEAL_TYPES = [["breakfast", "Bữa sáng"], ["lunch", "Bữa trưa"], ["dinner", "Bữa tối"], ["snack", "Bữa phụ"]];

  function defaultMealType() {
    var hr = new Date().getHours();
    return hr < 10 ? "breakfast" : hr < 15 ? "lunch" : hr < 21 ? "dinner" : "snack";
  }

  function historyDetail(d, readOnly) {
    var rows = [];
    var r = d.recipe || {};

    // Score: what it is, and what took points off.
    var scoreLine = "Điểm phù hợp: " + fmtNum(d.compatibility_score, 0) + "/100" + (d.compatibility_tier ? " (" + d.compatibility_tier + ")" : "");
    if (d.score_before_penalty != null && d.score_before_penalty !== d.compatibility_score) scoreLine += " — trước khi trừ: " + fmtNum(d.score_before_penalty, 0);
    rows.push(h("p", { text: scoreLine }));
    (d.penalties || []).forEach(function (p) {
      var items = (p.items || []).join(", ");
      var text = p.type === "ALLERGY_CAP"
        ? "Dị ứng (" + items + "): điểm bị giới hạn tối đa " + fmtNum(p.cap, 0)
        : (PENALTY_LABEL[p.type] || p.type) + (items ? " (" + items + ")" : "") + ": " + fmtNum(p.points, 0) + " điểm";
      rows.push(h("p", { class: p.type === "ALLERGY_CAP" ? "error" : "muted", text: "• " + text }));
    });

    // Allergy check: every conflict found, and an honest note when the check was incomplete.
    var ac = d.allergy_check;
    if (ac) {
      if (ac.conflicts && ac.conflicts.length) {
        rows.push(h("h3", { text: "Cảnh báo dị ứng / ăn kiêng" }));
        rows.push(h("ul", {}, ac.conflicts.map(function (c) {
          var label = SEVERITY_LABEL[c.severity] || c.severity;
          return h("li", {}, [h("span", { class: c.severity === "NOTICE" ? "tag" : "tag danger", text: label }), " ",
            (c.ingredient_on_web || "?") + " → " + (c.matched_profile_item || "?") + (c.confidence === "LOW" ? " (có thể chứa)" : "") + (c.reason ? ": " + c.reason : "")]);
        })));
      }
      if (ac.status === "PARTIAL") rows.push(h("p", { class: "error", text: "Kiểm tra dị ứng chưa đầy đủ" + (ac.partial_reason ? " (" + ac.partial_reason + ")" : "") + " — có thể bỏ sót thành phần ẩn." }));
      if (ac.disclaimer) rows.push(h("p", { class: "muted", text: ac.disclaimer }));
    }

    // Nutrition per serving, from the stored recipe totals.
    var servings = Math.max(1, Number(r.servings) || 1);
    if (r.total_calories) {
      rows.push(h("p", { text: "Mỗi phần (công thức " + servings + " phần): " + fmtNum(r.total_calories / servings, 0) + " kcal · đạm " + fmtNum(r.total_protein / servings)
        + " g · carb " + fmtNum(r.total_carbs / servings) + " g · béo " + fmtNum(r.total_fat / servings) + " g" }));
    }
    // Only http(s) becomes a link: source_url can come from an imported file, and a javascript: URL must stay text.
    if (d.source_url) rows.push(h("p", { class: "muted" }, ["Nguồn: ", /^https?:\/\//i.test(d.source_url)
      ? h("a", { href: d.source_url, target: "_blank", rel: "noopener noreferrer", text: d.source_url }) : d.source_url]));
    if (d.ai_explanation) rows.push(h("p", { text: d.ai_explanation }));
    var ing = r.ingredients;
    if (ing && ing.length) {
      rows.push(h("h3", { text: "Nguyên liệu" }));
      rows.push(h("ul", {}, ing.map(function (i) { return h("li", { text: (i.raw_text || i.name || "") + (i.calories ? " — " + fmtNum(i.calories, 0) + " kcal" : "") }); })));
    }

    if (d.recipe_id && !readOnly) {
      rows.push(h("h3", { text: "🎯 Gợi ý đổi nguyên liệu theo mục tiêu" }));
      rows.push(goalSwapsBlock(d.recipe_id, 5));
    }
    rows.push(logMealForm(d, readOnly));
    return h("div", { class: "detail" }, rows);
  }

  /** "Ghi vào bữa ăn": logs this recipe to Macros through the AI backend (which scales it by servings). */
  function logMealForm(d, readOnly) {
    var uid = "lm-" + d.id;
    var servings = h("input", { type: "number", id: uid + "-s", min: "0.1", max: "20", step: "0.1", value: String(d.servings_analyzed || 1), required: true, style: "width:80px" });
    var type = h("select", { id: uid + "-t" }, MEAL_TYPES.map(function (o) { return h("option", { value: o[0], text: o[1], selected: o[0] === defaultMealType() }); }));
    var date = h("input", { type: "date", id: uid + "-d", value: todayIso(), max: todayIso(), required: true });
    var msg = h("p", { class: "muted", role: "status" });
    var btn = h("button", { class: "btn btn-primary", type: "submit", text: "Ghi vào bữa ăn", disabled: readOnly || !d.recipe_id });
    function lab(text, node) { return h("div", {}, [h("label", { for: node.id, text: text }), node]); }
    var form = h("form", { class: "row", onsubmit: async function (e) {
      e.preventDefault();
      var s = Number(servings.value);
      if (!(s >= 0.1 && s <= 20)) { msg.className = "error"; msg.textContent = "Số phần phải từ 0,1 đến 20."; return; }
      btn.disabled = true; msg.className = "muted"; msg.textContent = "Đang ghi…";
      try {
        var body = { servings: s, meal_type: type.value, date_str: date.value };
        var res;
        try {
          res = await client.ai.recipes.logMeal(d.recipe_id, body);
        } catch (err) {
          // Already logged that day, or an implausibly large portion: nothing was sent yet. Ask, then send again.
          if (!(err.status === 409 && err.data && err.data.code === "CONFIRM_NEEDED")) throw err;
          var ok = await ConfirmDialog.ask({ title: "Kiểm tra trước khi ghi “" + d.recipe_name + "”",
            details: (err.data.warnings || []).map(function (w) { return w.message; }), confirmLabel: "Vẫn ghi", cancelLabel: "Không ghi" });
          if (!ok.ok) { msg.className = "muted"; msg.textContent = "Chưa ghi. Bạn có thể sửa số phần hoặc ngày rồi ghi lại."; return; }
          res = await client.ai.recipes.logMeal(d.recipe_id, Object.assign({ force: true }, body));
        }
        msg.className = "muted"; msg.textContent = res && res.message ? res.message : "Đã ghi bữa ăn.";
        toast("Đã ghi “" + d.recipe_name + "” vào bữa ăn ngày " + date.value + ". Xem ở tab “Đã ăn”.");
        storage.set({ data_changed_at: Date.now() }); // other open Data Center pages redraw their totals
      } catch (err) { msg.className = "error"; msg.textContent = err.message; }
      finally { btn.disabled = readOnly; }
    } }, [lab("Số phần", servings), lab("Bữa", type), lab("Ngày", date), btn]);
    return h("div", {}, [h("h3", { text: "Ghi vào nhật ký bữa ăn" }), form, msg]);
  }

  // ------------------------------------------------------- Gợi ý đổi theo mục tiêu
  //
  // "Đổi A sang B giảm 120 kcal, điểm tăng từ 62 lên 78": the server re-scores the
  // recipe with the analysis' own formula, so the numbers here are never estimates.

  function signed(n, unit) {
    var v = Math.round(Number(n) || 0);
    return (v > 0 ? "+" : v < 0 ? "−" : "±") + fmtNum(Math.abs(v), 0) + (unit ? " " + unit : "");
  }

  function swapRow(s, kind) {
    var d = s.per_serving_delta || {};
    var kcal = Math.round(d.calories || 0), prot = Math.round(d.protein_g || 0);
    var sb = Math.round(s.score_before), sa = Math.round(s.score_after);
    var kcalGood = kind === "gain" ? kcal > 0 : kcal < 0;
    return h("li", { class: "swap" }, [
      h("div", { class: "swap-flow" }, [
        h("span", { class: "swap-from", text: s.original_name }), " → ",
        h("b", { class: "swap-to", text: s.substitute_name }),
        h("span", { class: "muted small", text: " (" + fmtNum(s.amount_g, 0) + " g" + (s.amount_estimated ? ", ước lượng" : "") + ")" })
      ]),
      h("div", { class: "chips" }, [
        kcal ? h("span", { class: "tag " + (kcalGood ? "ok" : ""), text: signed(kcal, "kcal") + "/phần" }) : null,
        prot ? h("span", { class: "tag " + (prot > 0 ? "ok" : ""), text: signed(prot, "g") + " đạm" }) : null,
        h("span", { class: "tag score", text: "Điểm " + sb + " → " + sa + (sa > sb ? " (" + signed(sa - sb) + ")" : "") })
      ]),
      h("div", { class: "small" }, [h("b", { text: s.headline + "." }), (s.why && s.why.length ? " " + s.why.join("; ") : "")])
    ]);
  }

  /** A block that loads and lists the goal swaps for one analysed recipe. */
  function goalSwapsBlock(recipeId, limit) {
    var box = h("div", { class: "swaps" }, [h("p", { class: "muted", text: "Đang tính các phương án đổi nguyên liệu…" })]);
    client.ai.recipes.goalSwaps(recipeId).then(function (r) {
      clear(box);
      var swaps = (r.swaps || []).slice(0, limit || 5);
      var p = r.portion;
      if (p) {
        box.appendChild(h("div", { class: "swap swap-portion" }, [
          h("div", { class: "swap-flow" }, [h("span", { class: "swap-from", text: fmtNum(p.servings_from) + " phần" }), " → ",
            h("b", { class: "swap-to", text: fmtNum(p.servings_to) + " phần" })]),
          h("div", { class: "chips" }, [h("span", { class: "tag", text: signed(p.delta.calories, "kcal") }),
            h("span", { class: "tag score", text: "Điểm " + Math.round(p.score_before) + " → " + Math.round(p.score_after) + " (" + signed(p.score_after - p.score_before) + ")" })]),
          h("div", { class: "small" }, [h("b", { text: p.headline + "." })])
        ]));
      }
      if (r.score_note) box.appendChild(h("p", { class: "swap-note", text: "ℹ️ " + r.score_note }));
      if (r.swaps_basis_servings && swaps.length) {
        box.appendChild(h("p", { class: "small" }, [h("b", { text: "Sau khi ăn " + fmtNum(r.swaps_basis_servings) + " phần, đổi thêm để tăng điểm:" })]));
      }
      if (!swaps.length && p) return;
      if (!swaps.length) {
        box.appendChild(h("p", { class: "muted", text: "Không có phương án đổi nguyên liệu nào giúp món này hợp mục tiêu " + r.goal_vi + " hơn (điểm hiện tại " + Math.round(r.score_before) + "/100)." }));
        return;
      }
      box.appendChild(h("ul", { class: "swap-list" }, swaps.map(function (s) { return swapRow(s, r.goal_kind); })));
      if (r.combined) {
        box.appendChild(h("p", { class: "swap-combined" }, ["Đổi cùng lúc " + (r.combined.applied_names || []).join(" và ") + ": ",
          h("b", { text: signed(r.combined.per_serving_delta.calories, "kcal") + "/phần" }), ", điểm ",
          h("b", { text: Math.round(r.score_before) + " → " + Math.round(r.combined.score_after) }), " (" + r.combined.tier_after + ")."]));
      }
      box.appendChild(h("p", { class: "muted small", text: "Mục tiêu: " + r.goal_vi + ". Tính cho khẩu phần đã phân tích; chỉ gợi ý thực phẩm an toàn với hồ sơ của bạn." }));
    }, function (e) {
      clear(box);
      box.appendChild(h("p", { class: "error", text: e.message || "Không tính được gợi ý." }));
    });
    return box;
  }

  // ------------------------------------------------------------- Kế hoạch tuần
  //
  // Monday-to-Sunday grid of the person's own recipes. Each day is measured against
  // the daily calorie target from Macros. Logging a planned meal goes through the
  // usual "Ghi vào bữa ăn", and "đã ăn" is read back from those logs.

  var planState = { start: "", mealTypes: { breakfast: true, lunch: true, dinner: true, snack: false } };
  var planRecipes = null; // picker list, loaded once per render
  var MEAL_LABEL = { breakfast: "Sáng", lunch: "Trưa", dinner: "Tối", snack: "Phụ" };
  var STATUS_LABEL = { on: "Đạt mục tiêu", under: "Thiếu", over: "Vượt", empty: "Chưa có món" };

  function isoAdd(iso, days) {
    var d = new Date(iso + "T00:00:00");
    d.setDate(d.getDate() + days);
    return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  }
  function dm(iso) { var p = iso.split("-"); return p[2] + "/" + p[1]; }

  async function renderPlan() {
    if (!planState.start) planState.start = todayIso();
    var res = await cached("plan:" + planState.start, function () { return client.ai.mealPlan.week(planState.start, todayIso()); });
    var w = res.value, readOnly = res.stale;
    planState.start = w.week_start;
    planRecipes = null;
    var t = w.targets, sm = w.summary;

    var nav = h("div", { class: "row" }, [
      h("button", { class: "btn", type: "button", text: "← Tuần trước", onclick: function () { planState.start = isoAdd(w.week_start, -7); openTab("plan"); } }),
      h("button", { class: "btn", type: "button", text: "Tuần này", onclick: function () { planState.start = todayIso(); openTab("plan"); } }),
      h("button", { class: "btn", type: "button", text: "Tuần sau →", onclick: function () { planState.start = isoAdd(w.week_start, 7); openTab("plan"); } }),
      h("b", { text: "Tuần " + dm(w.week_start) + " – " + dm(w.week_end) + "/" + w.week_end.slice(0, 4) })
    ]);

    var stats = h("div", { class: "grid" }, [
      stat(sm.entries, "món trong kế hoạch"),
      stat(sm.days_on_target + "/7", "ngày đạt mục tiêu calo (±10%)"),
      stat(fmtNum(sm.avg_calories, 0) + " / " + fmtNum(t.daily_calories, 0), "kcal TB mỗi ngày có món / mục tiêu"),
      stat(fmtNum(sm.avg_protein, 0) + " / " + fmtNum(t.protein_g, 0) + " g", "đạm TB / mục tiêu"),
      stat(sm.avg_score == null ? "—" : fmtNum(sm.avg_score, 0), "điểm phù hợp TB"),
      stat(sm.eaten + "/" + sm.entries, "món trong kế hoạch đã ăn"),
      stat(sm.logged || 0, "bữa đã ghi ăn trong tuần" + (sm.eaten_unplanned ? " (" + sm.eaten_unplanned + " ngoài kế hoạch)" : ""))
    ]);

    var typeBoxes = ["breakfast", "lunch", "dinner", "snack"].map(function (m) {
      var id = "plan-mt-" + m;
      return h("label", { class: "check", for: id }, [h("input", { type: "checkbox", id: id, checked: planState.mealTypes[m],
        onchange: function (e) { planState.mealTypes[m] = e.target.checked; } }), " " + MEAL_LABEL[m]]);
    });
    function chosenTypes() { return Object.keys(planState.mealTypes).filter(function (k) { return planState.mealTypes[k]; }); }
    async function generate(overwrite) {
      var types = chosenTypes();
      if (!types.length) { toast("Chọn ít nhất một bữa.", true); return; }
      if (overwrite) {
        var ok = await ConfirmDialog.ask({ title: "Lập lại kế hoạch tuần " + dm(w.week_start) + " – " + dm(w.week_end) + "?",
          message: "Các món đã lên kế hoạch từ hôm nay đến hết tuần sẽ bị thay bằng gợi ý mới. Ngày đã qua giữ nguyên.",
          confirmLabel: "Lập lại", cancelLabel: "Thôi" });
        if (!ok.ok) return;
      }
      try {
        var r = await client.ai.mealPlan.generate({ start: w.week_start, meal_types: types, overwrite: !!overwrite, today: todayIso() });
        toast(r.added ? "Đã thêm " + r.added + " món vào kế hoạch." : "Không còn ô trống nào để điền (ngày đã qua được giữ nguyên).");
        openTab("plan", true);
      } catch (e) { fail(e); }
    }
    var tools = h("div", { class: "card plan-tools" }, [
      h("h3", { text: "Tự lập kế hoạch từ công thức của bạn" }),
      h("p", { class: "muted small", text: "Chọn món điểm cao, chỉnh số phần để mỗi ngày gần " + fmtNum(t.daily_calories, 0)
        + " kcal (mục tiêu " + t.goal_vi + "), không lặp món trong ngày, bỏ qua món có cảnh báo dị ứng." }),
      h("div", { class: "row" }, typeBoxes.concat([
        h("button", { class: "btn btn-primary", type: "button", text: "Điền các ô trống", disabled: readOnly || !w.recipe_count, onclick: function () { generate(false); } }),
        h("button", { class: "btn", type: "button", text: "Lập lại cả tuần", disabled: readOnly || !w.recipe_count, onclick: function () { generate(true); } }),
        h("button", { class: "btn btn-danger", type: "button", text: "Xóa cả tuần", disabled: readOnly || !sm.entries, onclick: async function () {
          var ok = await ConfirmDialog.ask({ title: "Xóa kế hoạch tuần " + dm(w.week_start) + " – " + dm(w.week_end) + "?",
            message: "Xóa " + sm.entries + " món đã lên kế hoạch. Bữa đã ghi vào Macros không bị ảnh hưởng.", confirmLabel: "Xóa", cancelLabel: "Thôi", danger: true });
          if (!ok.ok) return;
          try { await client.ai.mealPlan.clearWeek(w.week_start); toast("Đã xóa kế hoạch tuần."); openTab("plan", true); } catch (e) { fail(e); }
        } })
      ])),
      w.recipe_count ? null : h("p", { class: "error", text: "Bạn chưa có công thức nào. Hãy phân tích vài trang công thức bằng popup trước." })
    ]);

    var grid = h("div", { class: "plan-grid" }, w.days.map(function (d) { return planDay(d, t, readOnly); }));

    return h("div", {}, [
      h("div", { class: "card" }, [h("h2", { text: "Kế hoạch bữa ăn theo tuần" }),
        h("p", { class: "muted", text: "Mục tiêu " + t.goal_vi + ": " + fmtNum(t.daily_calories, 0) + " kcal và " + fmtNum(t.protein_g, 0) + " g đạm mỗi ngày. Ngày xanh là đạt (±10%), đỏ là vượt." }),
        nav, stats]),
      tools,
      grid
    ]);
  }

  function planDay(d, t, readOnly) {
    var pct = Math.min(100, d.calorie_pct || 0);
    var body = [];
    ["breakfast", "lunch", "dinner", "snack"].forEach(function (m) {
      var entries = d.entries.filter(function (e) { return e.meal_type === m && !undoHidden[e.id]; });
      var extra = (d.eaten_unplanned || []).filter(function (x) { return x.meal_type === m; });
      if (!entries.length && !extra.length && !planState.mealTypes[m]) return;
      body.push(h("div", { class: "plan-slot" }, [
        h("div", { class: "plan-slot-head" }, [h("span", { text: MEAL_LABEL[m] }),
          readOnly ? null : h("button", { class: "btn-link small", type: "button", text: "+ Thêm", "aria-label": "Thêm món vào bữa " + MEAL_LABEL[m] + " " + d.weekday_vi,
            onclick: function (e) { openPicker(e.target.closest(".plan-slot"), d.date, m); } })]),
        h("div", {}, entries.map(function (e) { return planEntry(e, d, readOnly); })),
        // Logged with "Ghi vào bữa ăn" without being planned: shown so the day matches what was eaten.
        h("div", {}, extra.map(function (x) {
          return h("div", { class: "plan-entry eaten extra", title: "Đã ghi vào bữa ăn, không có trong kế hoạch" }, [
            h("div", { class: "plan-entry-name" }, [x.source_url && /^https?:\/\//i.test(x.source_url)
              ? h("a", { href: x.source_url, target: "_blank", rel: "noopener noreferrer", text: x.recipe_name })
              : h("span", { text: x.recipe_name })]),
            h("div", { class: "row small", style: "margin:2px 0" }, [
              h("span", { text: fmtNum(x.servings) + " phần · " + fmtNum(x.calories, 0) + " kcal" }),
              h("span", { class: "tag ok", text: "✓ đã ăn · ngoài kế hoạch" })])
          ]);
        }))
      ]));
    });
    // The person's own date decides "hôm nay", not the server's UTC clock.
    var isToday = d.date === todayIso(), isPast = d.date < todayIso();
    return h("section", { class: "plan-day status-" + d.status + (isToday ? " today" : "") + (isPast ? " past" : ""), "aria-label": d.weekday_vi + " " + dm(d.date) }, [
      h("header", { class: "plan-day-head" }, [h("b", { text: d.weekday_vi }), h("span", { class: "muted", text: dm(d.date) + (isToday ? " · hôm nay" : "") })]),
      h("div", { class: "plan-day-body" }, body),
      h("footer", { class: "plan-day-foot" }, [
        h("div", { class: "row small", style: "justify-content:space-between;margin:0" }, [
          h("span", { text: fmtNum(d.totals.calories, 0) + " / " + fmtNum(t.daily_calories, 0) + " kcal" }),
          h("span", { class: "plan-status", text: STATUS_LABEL[d.status] + (d.status !== "empty" ? " " + fmtNum(d.calorie_pct, 0) + "%" : "") })]),
        h("div", { class: "bar", role: "img", "aria-label": fmtNum(d.calorie_pct, 0) + "% mục tiêu calo" }, [h("i", { class: d.status === "over" ? "over" : "", style: "width:" + pct + "%" })]),
        h("div", { class: "muted small", text: "Kế hoạch: đạm " + fmtNum(d.totals.protein, 0) + " g · carb " + fmtNum(d.totals.carbs, 0) + " g · béo " + fmtNum(d.totals.fat, 0) + " g" }),
        d.eaten_count ? h("div", { class: "small plan-eaten-total", text: "Đã ăn thực tế: " + fmtNum(d.eaten_totals.calories, 0) + " / " + fmtNum(t.daily_calories, 0)
          + " kcal (" + fmtNum(d.eaten_totals.calories / Math.max(1, t.daily_calories) * 100, 0) + "%) · đạm " + fmtNum(d.eaten_totals.protein, 0) + " g" }) : null
      ])
    ]);
  }

  function planEntry(e, d, readOnly) {
    var servings = h("select", { class: "plan-servings", "aria-label": "Số phần " + e.recipe_name, disabled: readOnly },
      [0.5, 1, 1.5, 2, 2.5, 3].concat([0.5, 1, 1.5, 2, 2.5, 3].indexOf(e.servings) === -1 ? [e.servings] : []).map(function (v) {
        return h("option", { value: String(v), text: fmtNum(v) + " phần", selected: v === e.servings });
      }));
    servings.addEventListener("change", async function () {
      try { await client.ai.mealPlan.update(e.id, { servings: Number(servings.value) }); openTab("plan", true); } catch (err) { fail(err); }
    });
    var canLog = !readOnly && e.available && e.recipe_id && !e.eaten && d.date <= todayIso();
    return h("div", { class: "plan-entry" + (e.eaten ? " eaten" : "") }, [
      h("div", { class: "plan-entry-name" }, [
        e.source_url && /^https?:\/\//i.test(e.source_url)
          ? h("a", { href: e.source_url, target: "_blank", rel: "noopener noreferrer", text: e.recipe_name })
          : h("span", { text: e.recipe_name }),
        e.allergy_severity === "CRITICAL" ? h("span", { class: "tag danger", text: "dị ứng" }) : null
      ]),
      h("div", { class: "row small", style: "margin:2px 0" }, [servings,
        h("span", { text: fmtNum(e.calories, 0) + " kcal" }),
        e.score != null ? h("span", { class: "tag score", text: fmtNum(e.score, 0) + " điểm" }) : null,
        e.eaten ? h("span", { class: "tag ok", text: "✓ đã ăn" }) : null,
        e.available ? null : h("span", { class: "tag", title: "Bản phân tích đã bị xóa; số liệu là bản lưu lúc thêm.", text: "phân tích đã xóa" })]),
      h("div", { class: "row small", style: "margin:0" }, [
        canLog ? h("button", { class: "btn-link", type: "button", text: "Ghi đã ăn", onclick: function () { logPlanned(e); } }) : null,
        readOnly ? null : h("button", { class: "btn-link", type: "button", text: "Bỏ", "aria-label": "Bỏ " + e.recipe_name + " khỏi kế hoạch", onclick: function () {
          undo.enqueue({ id: e.id, label: e.recipe_name, commit: function () { return client.ai.mealPlan.remove(e.id, true); } });
          openTab("plan", true);
        } })
      ])
    ]);
  }

  async function logPlanned(e) {
    var body = { servings: e.servings, meal_type: e.meal_type, date_str: e.date };
    try {
      try {
        await client.ai.recipes.logMeal(e.recipe_id, body);
      } catch (err) {
        if (!(err.status === 409 && err.data && err.data.code === "CONFIRM_NEEDED")) throw err;
        var ok = await ConfirmDialog.ask({ title: "Kiểm tra trước khi ghi “" + e.recipe_name + "”",
          details: (err.data.warnings || []).map(function (w) { return w.message; }), confirmLabel: "Vẫn ghi", cancelLabel: "Không ghi" });
        if (!ok.ok) return;
        await client.ai.recipes.logMeal(e.recipe_id, Object.assign({ force: true }, body));
      }
      toast("Đã ghi “" + e.recipe_name + "” vào bữa ăn ngày " + e.date + ".");
      storage.set({ data_changed_at: Date.now() });
      openTab("plan", true);
    } catch (err) { fail(err); }
  }

  async function openPicker(slotEl, date, mealType) {
    var existing = slotEl.querySelector(".plan-picker");
    if (existing) { existing.remove(); return; }
    var box = h("form", { class: "plan-picker" }, [h("span", { class: "muted small", text: "Đang tải công thức…" })]);
    slotEl.appendChild(box);
    try {
      if (!planRecipes) planRecipes = (await client.ai.mealPlan.recipes()).items;
    } catch (e) { clear(box); box.appendChild(h("span", { class: "error", text: e.message })); return; }
    clear(box);
    if (!planRecipes.length) { box.appendChild(h("span", { class: "muted small", text: "Chưa có công thức nào." })); return; }
    var uid = "pk-" + date + "-" + mealType;
    var sel = h("select", { id: uid, "aria-label": "Chọn công thức" }, planRecipes.map(function (r) {
      return h("option", { value: r.key, text: r.name + " · " + fmtNum(r.calories, 0) + " kcal/phần · " + fmtNum(r.score, 0) + " điểm" + (r.allergy_severity === "CRITICAL" ? " · ⚠ dị ứng" : "") });
    }));
    var sv = h("select", { "aria-label": "Số phần" }, [0.5, 1, 1.5, 2, 3].map(function (v) { return h("option", { value: String(v), text: fmtNum(v) + " phần", selected: v === 1 }); }));
    box.appendChild(sel);
    box.appendChild(h("div", { class: "row", style: "margin:4px 0 0" }, [sv,
      h("button", { class: "btn btn-primary", type: "submit", text: "Thêm" }),
      h("button", { class: "btn", type: "button", text: "Hủy", onclick: function () { box.remove(); } })]));
    box.addEventListener("submit", async function (ev) {
      ev.preventDefault();
      try {
        await client.ai.mealPlan.add({ date: date, meal_type: mealType, recipe_key: sel.value, servings: Number(sv.value) });
        openTab("plan", true);
      } catch (e) { fail(e); }
    });
    sel.focus();
  }

  // ---------------------------------------------------------------- Công thức
  //
  // A "recipe" is every analysis of the same page (the server groups them by URL,
  // or by name when there is none). The person's favourite / tags / note hang on
  // that group, so they survive analysing the page again and a backup round trip.

  var RECIPES_DEFAULT = { q: "", tag: "", favorite: "", eaten: "", sort: "recent", offset: 0, limit: 20 };
  var recipesState = Object.assign({}, RECIPES_DEFAULT);
  var recipesSelected = {};
  var recipesOpen = {}; // key -> editor open, kept across re-renders
  var MAX_TAGS = 10, MAX_TAG_LEN = 30, MAX_NOTE_LEN = 1000;

  function recipesParams() {
    var s = recipesState, p = { limit: s.limit, offset: s.offset, sort: s.sort };
    if (s.q) p.q = s.q;
    if (s.tag) p.tag = s.tag;
    if (s.favorite) p.favorite = s.favorite;
    if (s.eaten) p.eaten = s.eaten;
    return p;
  }

  async function renderRecipes() {
    var res = await cached("recipes:page", function () { return client.ai.recipes.list(recipesParams()); });
    var page = res.value, readOnly = res.stale;
    // A tag filter whose tag no longer exists (its last recipe was deleted or untagged) would show an
    // empty list under a dropdown reading "Mọi tag". Drop it and load again.
    if (recipesState.tag && !page.tags.some(function (t) { return t.tag.toLowerCase() === recipesState.tag.toLowerCase(); })) {
      recipesState.tag = ""; recipesState.offset = 0;
      return renderRecipes();
    }

    function field(label, node) { return h("div", {}, [h("label", { text: label, for: node.id }), node]); }
    var q = h("input", { id: "r-q", type: "search", value: recipesState.q, placeholder: "Tên món hoặc ghi chú…" });
    var fav = h("select", { id: "r-fav" }, [["", "Tất cả"], ["true", "★ Yêu thích (" + page.favorites + ")"], ["false", "Chưa yêu thích"]]
      .map(function (o) { return h("option", { value: o[0], text: o[1], selected: recipesState.favorite === o[0] }); }));
    var tagSel = h("select", { id: "r-tag" }, [h("option", { value: "", text: "Mọi tag" })].concat(page.tags.map(function (t) {
      return h("option", { value: t.tag, text: t.tag + " (" + t.count + ")", selected: recipesState.tag.toLowerCase() === t.tag.toLowerCase() });
    })));
    var eatenSel = h("select", { id: "r-eaten" }, [["", "Tất cả"], ["true", "Đã ăn"], ["false", "Chỉ quét, chưa ăn"]]
      .map(function (o) { return h("option", { value: o[0], text: o[1], selected: recipesState.eaten === o[0] }); }));
    var sort = h("select", { id: "r-sort" }, [["recent", "Mới phân tích"], ["name", "Tên A-Z"], ["score", "Điểm cao"], ["count", "Phân tích nhiều nhất"], ["eaten", "Ăn nhiều nhất"]]
      .map(function (o) { return h("option", { value: o[0], text: o[1], selected: recipesState.sort === o[0] }); }));
    function apply() {
      Object.assign(recipesState, { q: q.value.trim(), favorite: fav.value, tag: tagSel.value, eaten: eatenSel.value, sort: sort.value, offset: 0 });
      recipesSelected = {};
      openTab("recipes");
    }
    [fav, tagSel, eatenSel, sort].forEach(function (n) { n.addEventListener("change", apply); });
    var filters = h("form", { class: "row", onsubmit: function (e) { e.preventDefault(); apply(); } }, [
      field("Tìm", q), field("Yêu thích", fav), field("Đã ăn?", eatenSel), field("Tag", tagSel), field("Sắp xếp", sort),
      h("button", { class: "btn btn-primary", type: "submit", text: "Lọc" }),
      h("button", { class: "btn", type: "button", text: "Xóa bộ lọc", onclick: function () {
        recipesState = Object.assign({}, RECIPES_DEFAULT); recipesSelected = {}; openTab("recipes");
      } })]);

    // Tag chips double as quick filters.
    var tagCloud = page.tags.length ? h("div", { class: "chips", "aria-label": "Lọc nhanh theo tag" }, page.tags.map(function (t) {
      var active = recipesState.tag.toLowerCase() === t.tag.toLowerCase();
      return h("button", { class: "chip-btn" + (active ? " active" : ""), type: "button", "aria-pressed": String(active), text: "#" + t.tag + " · " + t.count,
        onclick: function () { recipesState.tag = active ? "" : t.tag; recipesState.offset = 0; openTab("recipes"); } });
    })) : null;

    var bulk = h("button", { class: "btn btn-danger", type: "button", text: "Xóa đã chọn", disabled: true });
    function selectedKeys() { return Object.keys(recipesSelected).filter(function (k) { return recipesSelected[k]; }); }
    function syncBulk() { var n = selectedKeys().length; bulk.disabled = n === 0 || readOnly; bulk.textContent = n ? "Xóa " + n + " công thức" : "Xóa đã chọn"; }
    bulk.addEventListener("click", async function () {
      var keys = selectedKeys();
      var ok = await ConfirmDialog.ask({ title: "Xóa " + keys.length + " công thức?", danger: true, requireText: "XOA", confirmLabel: "Xóa vĩnh viễn",
        message: "Mọi lần phân tích của các công thức này, cùng tag và ghi chú, sẽ bị xóa. Không thể hoàn tác." });
      if (!ok.ok) return;
      try {
        var r = await client.ai.recipes.removeMany(keys);
        recipesSelected = {};
        toast("Đã xóa " + r.recipes_deleted + " công thức (" + r.history_removed + " lần phân tích).");
        openTab("recipes");
      } catch (e) { fail(e); }
    });

    var list = h("div", { class: "recipe-list" }, page.items.map(function (it) { return recipeCard(it, page, readOnly, syncBulk); }));
    syncBulk();

    var from1 = page.total ? page.offset + 1 : 0, to1 = page.offset + page.items.length;
    var pager = h("div", { class: "pager" }, [
      h("span", { class: "muted", text: from1 + "–" + to1 + " / " + page.total + " công thức" + (page.truncated ? " (chỉ xét 5000 lần phân tích gần nhất)" : "") }),
      h("button", { class: "btn", type: "button", text: "← Trước", disabled: page.offset === 0 || readOnly, onclick: function () { recipesState.offset = Math.max(0, page.offset - page.limit); openTab("recipes", true); } }),
      h("button", { class: "btn", type: "button", text: "Sau →", disabled: page.offset + page.limit >= page.total || readOnly, onclick: function () { recipesState.offset = page.offset + page.limit; openTab("recipes", true); } })]);

    var empty = recipesState.q || recipesState.tag || recipesState.favorite || recipesState.eaten
      ? "Không có công thức nào khớp bộ lọc."
      : "Chưa có công thức nào. Phân tích một trang công thức bằng tiện ích, nó sẽ xuất hiện ở đây.";
    return h("div", { class: "card" }, [h("h2", { text: "Công thức của tôi" }),
      h("p", { class: "muted", text: "Mỗi công thức gồm mọi lần bạn phân tích cùng một trang. Đánh dấu yêu thích, gắn tag và ghi chú để tìm lại nhanh." }),
      filters, tagCloud, h("div", { class: "row" }, [bulk]),
      page.items.length ? list : h("p", { class: "muted", text: empty }),
      pager]);
  }

  function recipeCard(it, page, readOnly, syncBulk) {
    var cb = h("input", { type: "checkbox", "aria-label": "Chọn " + it.name, checked: !!recipesSelected[it.key], disabled: readOnly,
      onchange: function (e) { recipesSelected[it.key] = e.target.checked; syncBulk(); } });

    var star = h("button", { class: "star" + (it.favorite ? " on" : ""), type: "button", disabled: readOnly, "aria-pressed": String(it.favorite),
      "aria-label": (it.favorite ? "Bỏ yêu thích " : "Yêu thích ") + it.name, title: it.favorite ? "Bỏ yêu thích" : "Yêu thích",
      text: it.favorite ? "★" : "☆", onclick: async function () {
        star.disabled = true;
        try { await client.ai.recipes.saveNote({ key: it.key, favorite: !it.favorite }); openTab("recipes", true); }
        catch (e) { fail(e); star.disabled = false; }
      } });

    var sevTag = it.allergy_status == null ? null : allergyTag(it);

    var editor = h("div", { class: "detail", hidden: !recipesOpen[it.key] });
    var toggle = h("button", { class: "btn-link recipe-name", type: "button", text: it.name, "aria-expanded": String(!!recipesOpen[it.key]),
      onclick: function () {
        recipesOpen[it.key] = !recipesOpen[it.key];
        editor.hidden = !recipesOpen[it.key];
        toggle.setAttribute("aria-expanded", String(!!recipesOpen[it.key]));
        if (recipesOpen[it.key] && !editor.firstChild) fillEditor();
      } });
    function fillEditor() { editor.appendChild(recipeEditor(it, page, readOnly)); }
    if (recipesOpen[it.key]) fillEditor();

    var meta = h("div", { class: "muted small" }, [
      "Điểm " + fmtNum(it.latest_score, 0) + "/100 · " + fmtNum(it.calories_per_serving, 0) + " kcal/phần · "
        + it.analyses + " lần phân tích · gần nhất " + fmtDate(it.latest_analyzed_at)
        + (it.eaten_count ? " · ăn lần cuối " + it.last_eaten_on : ""), " ", eatenTag(it.eaten_count), " ", sevTag]);
    var tags = it.tags.length ? h("div", { class: "chips" }, it.tags.map(function (t) { return h("span", { class: "pill-static", text: "#" + t }); })) : null;
    var note = it.note ? h("p", { class: "note-preview", text: it.note.length > 160 ? it.note.slice(0, 160) + "…" : it.note }) : null;

    return h("div", { class: "recipe" }, [
      h("div", { class: "recipe-head" }, [cb, star, h("div", { class: "recipe-main" }, [toggle, meta, tags, note])]),
      editor]);
  }

  function recipeEditor(it, page, readOnly) {
    var uid = "re-" + Math.random().toString(36).slice(2, 8);
    var tags = it.tags.slice();
    var chips = h("div", { class: "chips" });
    var tagErr = h("p", { class: "error", role: "alert" });
    function drawChips() {
      clear(chips);
      tags.forEach(function (t, i) {
        chips.appendChild(h("span", { class: "pill" }, [t, h("button", { type: "button", "aria-label": "Bỏ tag " + t, text: "×", disabled: readOnly,
          onclick: function () { tags.splice(i, 1); drawChips(); } })]));
      });
      if (!tags.length) chips.appendChild(h("span", { class: "muted", text: "Chưa có tag." }));
    }
    drawChips();
    var listId = uid + "-tags";
    var tagInput = h("input", { type: "text", id: uid + "-t", maxlength: String(MAX_TAG_LEN), list: listId, placeholder: "vd: bữa sáng, nhanh, giảm cân", disabled: readOnly, style: "min-width:240px" });
    var datalist = h("datalist", { id: listId }, page.tags.map(function (t) { return h("option", { value: t.tag }); }));
    function addTag() {
      tagErr.textContent = "";
      tagInput.value.split(",").forEach(function (raw) {
        var t = raw.replace(/\s+/g, " ").trim().slice(0, MAX_TAG_LEN);
        if (!t) return;
        if (tags.some(function (x) { return x.toLowerCase() === t.toLowerCase(); })) return;
        if (tags.length >= MAX_TAGS) { tagErr.textContent = "Tối đa " + MAX_TAGS + " tag."; return; }
        tags.push(t);
      });
      tagInput.value = "";
      drawChips();
    }
    tagInput.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === ",") { e.preventDefault(); addTag(); } });
    var addBtn = h("button", { class: "btn", type: "button", text: "Thêm tag", disabled: readOnly, onclick: addTag });

    var note = h("textarea", { id: uid + "-n", rows: "3", maxlength: String(MAX_NOTE_LEN), disabled: readOnly, placeholder: "vd: bớt muối, thay thịt bò bằng gà…", style: "width:100%" });
    note.value = it.note || "";
    var counter = h("span", { class: "muted small", text: note.value.length + "/" + MAX_NOTE_LEN });
    note.addEventListener("input", function () { counter.textContent = note.value.length + "/" + MAX_NOTE_LEN; });

    var msg = h("p", { class: "muted", role: "status" });
    var save = h("button", { class: "btn btn-primary", type: "submit", text: "Lưu tag & ghi chú", disabled: readOnly });
    var form = h("form", { onsubmit: async function (e) {
      e.preventDefault();
      if (tagInput.value.trim()) addTag();
      save.disabled = true; msg.className = "muted"; msg.textContent = "Đang lưu…";
      try {
        await client.ai.recipes.saveNote({ key: it.key, tags: tags, note: note.value });
        toast("Đã lưu “" + it.name + "”.");
        openTab("recipes", true);
      } catch (err) { msg.className = "error"; msg.textContent = err.message; save.disabled = readOnly; }
    } }, [
      h("label", { for: tagInput.id, text: "Tag" }), chips, h("div", { class: "row" }, [tagInput, addBtn]), datalist, tagErr,
      h("label", { for: note.id, text: "Ghi chú riêng" }), note, counter,
      h("div", { class: "row" }, [save]), msg]);

    // The latest analysis, with "Ghi vào bữa ăn", loaded on demand.
    var analysis = h("div");
    var showAnalysis = h("button", { class: "btn", type: "button", text: "Xem phân tích gần nhất", onclick: async function () {
      showAnalysis.disabled = true;
      clear(analysis); analysis.appendChild(h("p", { class: "muted", text: "Đang tải…" }));
      try { var d = await client.ai.history.detail(it.latest_history_id); clear(analysis); analysis.appendChild(historyDetail(d, readOnly)); }
      catch (err) { clear(analysis); analysis.appendChild(h("p", { class: "error", text: err.message })); showAnalysis.disabled = false; }
    } });
    var source = it.source_url && /^https?:\/\//i.test(it.source_url)
      ? h("a", { class: "btn", href: it.source_url, target: "_blank", rel: "noopener noreferrer", text: "Mở trang gốc ↗" }) : null;
    var del = h("button", { class: "btn", type: "button", text: "Xóa công thức", disabled: readOnly, onclick: async function () {
      var ok = await ConfirmDialog.ask({ title: "Xóa “" + it.name + "”?", danger: true, confirmLabel: "Xóa",
        message: "Xóa " + it.analyses + " lần phân tích của công thức này cùng tag và ghi chú. Không thể hoàn tác." });
      if (!ok.ok) return;
      try {
        await client.ai.recipes.removeMany([it.key]);
        delete recipesOpen[it.key]; delete recipesSelected[it.key];
        toast("Đã xóa “" + it.name + "”.");
        openTab("recipes", true);
      } catch (e) { fail(e); }
    } });

    return h("div", {}, [form, h("div", { class: "row" }, [showAnalysis, source, del]), analysis]);
  }

  // ------------------------------------------------------------------ Đã ăn
  //
  // What the person accepted and ate: every recipe sent to Macros with "Ghi vào bữa ăn".
  // Scanning a page only adds to "Lịch sử quét"; this list grows only when they eat.

  var EATEN_DEFAULT = { q: "", from: "", to: "", preset: "30", offset: 0, limit: 50 };
  var eatenState = Object.assign({}, EATEN_DEFAULT);
  var eatenOpen = {}; // log id -> analysis shown

  function daysAgoIso(n) {
    var d = new Date();
    d.setDate(d.getDate() - n);
    return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  }

  function eatenParams() {
    var s = eatenState, p = { limit: s.limit, offset: s.offset };
    if (s.q) p.q = s.q;
    if (s.preset === "custom") {
      if (s.from) p.from = s.from;
      if (s.to) p.to = s.to;
    } else if (s.preset !== "all") {
      p.from = daysAgoIso(Number(s.preset) - 1);
      p.to = todayIso();
    }
    return p;
  }

  var MEAL_TYPE_LABEL = {};
  MEAL_TYPES.forEach(function (o) { MEAL_TYPE_LABEL[o[0]] = o[1]; });

  async function renderEaten() {
    var params = eatenParams();
    var res = await cached("eaten:page", function () { return client.ai.eaten.list(params); });
    var page = res.value, readOnly = res.stale;
    var items = page.items.filter(function (i) { return !undoHidden["eaten:" + i.id]; });

    function field(label, node) { return h("div", {}, [h("label", { text: label, for: node.id }), node]); }
    var q = h("input", { id: "e-q", type: "search", value: eatenState.q, placeholder: "Tên món…" });
    var preset = h("select", { id: "e-preset" }, [["7", "7 ngày qua"], ["30", "30 ngày qua"], ["90", "90 ngày qua"], ["all", "Tất cả"], ["custom", "Tùy chọn…"]]
      .map(function (o) { return h("option", { value: o[0], text: o[1], selected: eatenState.preset === o[0] }); }));
    var from = h("input", { id: "e-from", type: "date", value: eatenState.from, max: todayIso() });
    var to = h("input", { id: "e-to", type: "date", value: eatenState.to, max: todayIso() });
    var custom = h("div", { class: "row", hidden: eatenState.preset !== "custom" }, [field("Từ ngày", from), field("Đến ngày", to)]);
    preset.addEventListener("change", function () { custom.hidden = preset.value !== "custom"; if (preset.value !== "custom") apply(); });
    var filterError = h("p", { class: "error", role: "alert" });
    function apply() {
      if (preset.value === "custom" && from.value && to.value && from.value > to.value) { filterError.textContent = "“Từ ngày” không được sau “Đến ngày”."; return; }
      Object.assign(eatenState, { q: q.value.trim(), preset: preset.value, from: from.value, to: to.value, offset: 0 });
      openTab("eaten");
    }
    var filters = h("form", { class: "row", onsubmit: function (e) { e.preventDefault(); apply(); } }, [
      field("Tìm", q), field("Khoảng thời gian", preset), custom,
      h("button", { class: "btn btn-primary", type: "submit", text: "Lọc" }),
      h("button", { class: "btn", type: "button", text: "Xóa bộ lọc", onclick: function () { eatenState = Object.assign({}, EATEN_DEFAULT); openTab("eaten"); } })]);

    // Totals over everything the filter matches, not just this page.
    var t = page.totals;
    var perDay = t.days ? t.calories / t.days : 0;
    var totals = h("div", { class: "grid" }, [
      stat(t.meals, "bữa đã ăn"), stat(t.days, "ngày có ghi"), stat(fmtNum(t.calories, 0), "kcal tổng"),
      stat(fmtNum(perDay, 0), "kcal TB / ngày có ăn"), stat(fmtNum(t.protein, 0) + " g", "đạm"),
      stat(fmtNum(t.carbs, 0) + " / " + fmtNum(t.fat, 0) + " g", "carb / béo")]);

    var byDay = {};
    items.forEach(function (it) { (byDay[it.meal_date] = byDay[it.meal_date] || []).push(it); });
    var tbody = h("tbody");
    Object.keys(byDay).sort().reverse().forEach(function (day) {
      var dayKcal = byDay[day].reduce(function (s, m) { return s + (m.calories || 0); }, 0);
      tbody.appendChild(h("tr", {}, [h("th", { colspan: "8", scope: "colgroup", text: day + " — " + byDay[day].length + " món, " + fmtNum(dayKcal, 0) + " kcal" })]));
      byDay[day].forEach(function (it) { eatenRows(it, readOnly).forEach(function (r) { tbody.appendChild(r); }); });
    });

    var from1 = page.total ? page.offset + 1 : 0, to1 = page.offset + page.items.length;
    var pager = h("div", { class: "pager" }, [
      h("span", { class: "muted", text: from1 + "–" + to1 + " / " + page.total + " bữa" }),
      h("button", { class: "btn", type: "button", text: "← Trước", disabled: page.offset === 0 || readOnly, onclick: function () { eatenState.offset = Math.max(0, page.offset - page.limit); openTab("eaten"); } }),
      h("button", { class: "btn", type: "button", text: "Sau →", disabled: page.offset + page.limit >= page.total || readOnly, onclick: function () { eatenState.offset = page.offset + page.limit; openTab("eaten"); } })]);

    var csvBtn = h("button", { class: "btn", type: "button", text: "Tải CSV", disabled: !page.total || readOnly, onclick: async function () {
      csvBtn.disabled = true;
      try {
        var all = [], p = Object.assign({}, params, { limit: 200, offset: 0 });
        for (;;) {
          var chunk = await client.ai.eaten.list(p);
          all = all.concat(chunk.items);
          if (!chunk.items.length || all.length >= chunk.total) break;
          p.offset += 200;
        }
        var lines = ["date,meal_type,name,servings,calories,protein,carbs,fat,source_url"].concat(all.map(function (m) {
          return [m.meal_date, MEAL_TYPE_LABEL[m.meal_type] || m.meal_type, m.recipe_name, m.servings, m.calories, m.protein, m.carbs, m.fat, m.source_url || ""]
            .map(function (v) { var s = String(v == null ? "" : v); return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; }).join(",");
        }));
        download("da-an-" + todayIso() + ".csv", "﻿" + lines.join("\n") + "\n", "text/csv");
      } catch (e) { fail(e); }
      finally { csvBtn.disabled = readOnly; }
    } });

    var filtered = eatenState.q || eatenState.preset !== "all";
    var empty = filtered && page.total === 0
      ? "Không có món nào đã ăn trong khoảng này."
      : "Chưa có món nào. Khi bạn bấm “Ghi vào bữa ăn” trên một công thức (ở popup, tab Công thức hoặc Lịch sử quét), món đó sẽ xuất hiện ở đây.";
    return h("div", { class: "card" }, [h("h2", { text: "Đã ăn" }),
      h("p", { class: "muted", text: "Chỉ những công thức bạn đã chấp nhận và ghi vào bữa ăn (gửi sang Macros). Quét một trang không làm món đó xuất hiện ở đây." }),
      filters, filterError, totals, h("div", { class: "row" }, [csvBtn]),
      items.length ? h("table", {}, [h("thead", {}, [h("tr", {}, [h("th", { text: "Bữa" }), h("th", { text: "Món" }), h("th", { class: "num", text: "Phần" }),
        h("th", { class: "num", text: "kcal" }), h("th", { class: "num", text: "Đạm" }), h("th", { class: "num", text: "Carb" }), h("th", { class: "num", text: "Béo" }), h("th", { text: "" })])]), tbody])
        : h("p", { class: "muted", text: empty }),
      pager]);
  }

  function eatenRows(it, readOnly) {
    var detailRow = h("tr", { hidden: !eatenOpen[it.id] }, [h("td", { colspan: "8" })]);
    async function loadDetail() {
      var cell = detailRow.firstChild; clear(cell); cell.appendChild(h("span", { class: "muted", text: "Đang tải…" }));
      try { var d = await client.ai.history.detail(it.history_id); clear(cell); cell.appendChild(historyDetail(d, readOnly)); }
      catch (err) { clear(cell); cell.appendChild(h("span", { class: "error", text: err.message })); }
    }
    var view = it.history_id ? h("button", { class: "btn", type: "button", text: eatenOpen[it.id] ? "Ẩn phân tích" : "Xem phân tích", onclick: function () {
      eatenOpen[it.id] = !eatenOpen[it.id];
      detailRow.hidden = !eatenOpen[it.id];
      view.textContent = eatenOpen[it.id] ? "Ẩn phân tích" : "Xem phân tích";
      if (eatenOpen[it.id]) loadDetail();
    } }) : h("span", { class: "muted small", text: "phân tích đã xóa", title: "Lần quét gốc đã bị xóa; món ăn vẫn được giữ." });
    if (eatenOpen[it.id] && it.history_id) loadDetail();

    var name = it.source_url && /^https?:\/\//i.test(it.source_url)
      ? h("a", { href: it.source_url, target: "_blank", rel: "noopener noreferrer", text: it.recipe_name }) : it.recipe_name;
    var warn = SEVERITY_LABEL[it.allergy_severity]
      ? h("span", { class: it.allergy_severity === "NOTICE" ? "tag" : "tag danger", text: SEVERITY_LABEL[it.allergy_severity] }) : null;
    var del = h("button", { class: "btn", type: "button", text: "Xóa", disabled: readOnly, "aria-label": "Xóa " + it.recipe_name + " khỏi danh sách đã ăn",
      title: "Xóa khỏi danh sách đã ăn" + (it.macros_meal_id ? " và xóa bữa ăn tương ứng trong Macros" : ""),
      onclick: function () {
        undo.enqueue({ id: "eaten:" + it.id, label: it.recipe_name + " (đã ăn " + it.meal_date + ")", commit: async function () {
          if (it.macros_meal_id) {
            try { await client.macros.meals.remove(it.macros_meal_id, true); }
            catch (e) { if (e.status !== 404) throw e; } // already gone from Macros
          }
          await client.ai.eaten.remove(it.id, true);
        } });
        openTab("eaten", true);
      } });
    return [h("tr", {}, [
      h("td", { text: MEAL_TYPE_LABEL[it.meal_type] || it.meal_type }),
      h("td", {}, [name, warn ? " " : null, warn]),
      h("td", { class: "num", text: fmtNum(it.servings) }),
      h("td", { class: "num", text: fmtNum(it.calories, 0) }), h("td", { class: "num", text: fmtNum(it.protein) }),
      h("td", { class: "num", text: fmtNum(it.carbs) }), h("td", { class: "num", text: fmtNum(it.fat) }),
      h("td", {}, [view, " ", del])]), detailRow];
  }

  // ------------------------------------------------------------------ Bữa ăn

  var mealMonth = todayIso().slice(0, 7);

  function monthRange(ym) {
    var y = Number(ym.slice(0, 4)), m = Number(ym.slice(5, 7));
    var last = new Date(Date.UTC(y, m, 0)).getUTCDate();
    return { start: ym + "-01", end: ym + "-" + String(last).padStart(2, "0") };
  }

  var mealsOnlyFlagged = false;
  var mealsSelected = {};
  var MEAL_FLAG_LABEL = { dup: "trùng", big: "> 5.000 kcal", day: "ngày bất thường" };

  async function renderMeals() {
    var range = monthRange(mealMonth);
    var both = await Promise.all([
      cached("meals:" + mealMonth, function () { return client.macros.meals.list({ start: range.start, end: range.end }); }),
      cached("settings", client.macros.settings.get).catch(function () { return null; })
    ]);
    var res = both[0];
    var readOnly = res.stale;
    var allMeals = res.value.filter(function (m) { return !undoHidden["meal:" + m.id]; })
      .sort(function (a, b) { return a.date < b.date ? 1 : a.date > b.date ? -1 : b.id - a.id; });
    // Meals worth a second look: duplicates, single meals over 5,000 kcal, meals on an implausible day.
    var goal = both[1] ? NutritionStats.goalsFromSettings(both[1].value).calories : null;
    var flags = NutritionStats.flagMeals(allMeals, goal);
    var flaggedCount = allMeals.filter(function (m) { return flags[m.id]; }).length;
    if (!flaggedCount) mealsOnlyFlagged = false;
    var meals = mealsOnlyFlagged ? allMeals.filter(function (m) { return flags[m.id]; }) : allMeals;
    Object.keys(mealsSelected).forEach(function (id) { if (!allMeals.some(function (m) { return String(m.id) === id; })) delete mealsSelected[id]; });

    var month = h("input", { type: "month", id: "m-month", value: mealMonth, "aria-label": "Tháng", onchange: function (e) { if (e.target.value) { mealMonth = e.target.value; mealsSelected = {}; openTab("meals"); } } });
    var editing = null;
    var f = {
      date: h("input", { type: "date", id: "m-date", value: todayIso(), required: true }),
      name: h("input", { type: "text", id: "m-name", maxlength: "200", required: true, style: "min-width:220px" }),
      cal: h("input", { type: "number", id: "m-cal", min: "0", step: "any", required: true, style: "width:90px" }),
      pro: h("input", { type: "number", id: "m-pro", min: "0", step: "any", required: true, style: "width:90px" }),
      carbs: h("input", { type: "number", id: "m-carbs", min: "0", step: "any", style: "width:90px" }),
      fat: h("input", { type: "number", id: "m-fat", min: "0", step: "any", style: "width:90px" })
    };
    var formErr = h("p", { class: "error", role: "alert" });
    var submit = h("button", { class: "btn btn-primary", type: "submit", text: "Thêm bữa ăn", disabled: readOnly });
    var cancelEdit = h("button", { class: "btn", type: "button", text: "Hủy sửa", hidden: true, onclick: reset });
    function reset() { editing = null; f.name.value = ""; f.cal.value = ""; f.pro.value = ""; f.carbs.value = ""; f.fat.value = ""; f.date.value = todayIso(); submit.textContent = "Thêm bữa ăn"; cancelEdit.hidden = true; formErr.textContent = ""; }
    function num(node) { return node.value === "" ? null : Number(node.value); }
    var form = h("form", { class: "row", onsubmit: async function (e) {
      e.preventDefault();
      var meal = { date: f.date.value, name: f.name.value.trim(), calories: num(f.cal), protein: num(f.pro), carbs: num(f.carbs), fat: num(f.fat) };
      if (!meal.name) { formErr.textContent = "Nhập tên món."; return; }
      submit.disabled = true;
      try {
        if (editing) await client.macros.meals.update(editing, meal); else await client.macros.meals.create(meal);
        toast(editing ? "Đã cập nhật bữa ăn." : "Đã thêm bữa ăn.");
        if (meal.date.slice(0, 7) !== mealMonth) mealMonth = meal.date.slice(0, 7);
        openTab("meals", true);
      } catch (err) { formErr.textContent = err.message; submit.disabled = false; }
    } }, [
      lab("Ngày", f.date), lab("Tên món", f.name), lab("kcal", f.cal), lab("Đạm (g)", f.pro), lab("Carb (g)", f.carbs), lab("Béo (g)", f.fat), submit, cancelEdit]);
    function lab(text, node) { return h("div", {}, [h("label", { for: node.id, text: text }), node]); }

    // ---- selection and bulk delete
    var bulk = h("button", { class: "btn btn-danger", type: "button", text: "Xóa đã chọn", disabled: true });
    function selectedIds() { return Object.keys(mealsSelected).filter(function (k) { return mealsSelected[k]; }).map(Number); }
    function syncBulk() { var n = selectedIds().length; bulk.disabled = n === 0 || readOnly; bulk.textContent = n ? "Xóa " + n + " bữa đã chọn" : "Xóa đã chọn"; }
    var checkboxes = {};
    bulk.addEventListener("click", async function () {
      var ids = selectedIds();
      var chosen = allMeals.filter(function (m) { return ids.indexOf(m.id) !== -1; });
      var kcal = chosen.reduce(function (s, m) { return s + (m.calories || 0); }, 0);
      var ok = await ConfirmDialog.ask({ title: "Xóa " + ids.length + " bữa ăn?", danger: true, confirmLabel: "Xóa vĩnh viễn",
        requireText: ids.length > 1 ? "XOA" : null,
        message: "Các bữa này bị xóa khỏi Macros (tổng " + fmtNum(kcal, 0) + " kcal) và khỏi danh sách “Đã ăn”. Không thể hoàn tác.",
        details: chosen.slice(0, 8).map(function (m) { return m.date + " · " + m.name.replace(/\s+/g, " ").slice(0, 60) + " · " + fmtNum(m.calories, 0) + " kcal"; })
          .concat(chosen.length > 8 ? ["… và " + (chosen.length - 8) + " bữa khác"] : []) });
      if (!ok.ok) return;
      bulk.disabled = true;
      var done = 0, failed = 0;
      for (var i = 0; i < ids.length; i++) {
        bulk.textContent = "Đang xóa " + (i + 1) + "/" + ids.length + "…";
        try {
          try { await client.macros.meals.remove(ids[i]); } catch (e) { if (e.status !== 404) throw e; }
          try { await client.ai.eaten.forgetMacrosMeal(ids[i]); } catch (e) { /* the meal is gone; this is best effort */ }
          done++; delete mealsSelected[ids[i]];
        } catch (e) { failed++; }
      }
      toast("Đã xóa " + done + " bữa" + (failed ? ", " + failed + " bữa lỗi (thử lại sau)" : "") + ".", failed > 0);
      storage.set({ data_changed_at: Date.now() });
      openTab("meals", true);
    });
    var showSel = h("select", { id: "m-show", onchange: function (e) { mealsOnlyFlagged = e.target.value === "flagged"; openTab("meals", true); } }, [
      h("option", { value: "all", text: "Tất cả bữa", selected: !mealsOnlyFlagged }),
      h("option", { value: "flagged", text: "Chỉ bữa cần xem lại (" + flaggedCount + ")", selected: mealsOnlyFlagged, disabled: !flaggedCount })]);
    var selectFlagged = h("button", { class: "btn", type: "button", text: "Chọn mọi bữa cần xem lại", disabled: !flaggedCount || readOnly, onclick: function () {
      allMeals.forEach(function (m) { if (flags[m.id]) { mealsSelected[m.id] = true; if (checkboxes[m.id]) checkboxes[m.id].checked = true; } });
      syncBulk();
    } });
    var clearSel = h("button", { class: "btn", type: "button", text: "Bỏ chọn", onclick: function () {
      mealsSelected = {}; Object.keys(checkboxes).forEach(function (k) { checkboxes[k].checked = false; }); syncBulk();
    } });
    var counts = { dup: 0, big: 0, day: 0 };
    allMeals.forEach(function (m) { (flags[m.id] || []).forEach(function (f) { counts[f]++; }); });
    var flagNotice = flaggedCount ? h("p", { class: "error", text: "⚠ " + flaggedCount + " bữa trong tháng cần xem lại: "
      + [counts.dup ? counts.dup + " bữa trùng" : "", counts.big ? counts.big + " bữa trên 5.000 kcal" : "", counts.day ? counts.day + " bữa thuộc ngày có tổng bất thường" : ""]
        .filter(Boolean).join(", ") + ". Với bữa trùng, bản ghi đầu tiên được giữ, chỉ các bản sau bị đánh dấu." }) : null;

    var byDay = {};
    meals.forEach(function (m) { (byDay[m.date] = byDay[m.date] || []).push(m); });
    var tbody = h("tbody");
    Object.keys(byDay).sort().reverse().forEach(function (day) {
      var total = byDay[day].reduce(function (s, m) { return s + (m.calories || 0); }, 0);
      var dayIds = byDay[day].map(function (m) { return m.id; });
      var dayCb = h("input", { type: "checkbox", "aria-label": "Chọn mọi bữa ngày " + day, disabled: readOnly,
        checked: dayIds.every(function (id) { return mealsSelected[id]; }),
        onchange: function (e) { dayIds.forEach(function (id) { mealsSelected[id] = e.target.checked; if (checkboxes[id]) checkboxes[id].checked = e.target.checked; }); syncBulk(); } });
      tbody.appendChild(h("tr", {}, [h("th", {}, [dayCb]), h("th", { colspan: "6", scope: "colgroup", text: day + " — tổng " + fmtNum(total, 0) + " kcal" + (mealsOnlyFlagged ? " (chỉ hiện bữa cần xem lại)" : "") })]));
      byDay[day].forEach(function (m) {
        var cb = h("input", { type: "checkbox", "aria-label": "Chọn " + m.name, checked: !!mealsSelected[m.id], disabled: readOnly,
          onchange: function (e) { mealsSelected[m.id] = e.target.checked; syncBulk(); } });
        checkboxes[m.id] = cb;
        var tags = (flags[m.id] || []).map(function (f) { return h("span", { class: "tag danger", text: MEAL_FLAG_LABEL[f] }); });
        tbody.appendChild(h("tr", {}, [
          h("td", {}, [cb]),
          h("td", {}, [m.name].concat(tags.length ? [" "] : []).concat(tags)), h("td", { class: "num", text: fmtNum(m.calories, 0) }), h("td", { class: "num", text: fmtNum(m.protein) }),
          h("td", { class: "num", text: fmtNum(m.carbs) }), h("td", { class: "num", text: fmtNum(m.fat) }),
          h("td", {}, [
            h("button", { class: "btn", type: "button", text: "Sửa", disabled: readOnly, "aria-label": "Sửa " + m.name, onclick: function () {
              editing = m.id; f.date.value = m.date; f.name.value = m.name; f.cal.value = m.calories; f.pro.value = m.protein;
              f.carbs.value = m.carbs == null ? "" : m.carbs; f.fat.value = m.fat == null ? "" : m.fat;
              submit.textContent = "Lưu sửa"; cancelEdit.hidden = false; f.name.focus();
            } }), " ",
            h("button", { class: "btn", type: "button", text: "Xóa", disabled: readOnly, "aria-label": "Xóa " + m.name, onclick: function () {
              undo.enqueue({ id: "meal:" + m.id, label: m.name, commit: async function () {
                await client.macros.meals.remove(m.id, true);
                // If it came from "Ghi vào bữa ăn", it is no longer eaten either. Best effort:
                // the meal is already gone, so a failure here must not report the delete as failed.
                try { await client.ai.eaten.forgetMacrosMeal(m.id, true); } catch (e) { /* ignore */ }
              } });
              openTab("meals", true);
            } })])]));
      });
    });

    return h("div", { class: "card" }, [h("h2", { text: "Bữa ăn" }),
      h("div", { class: "row" }, [h("label", { for: "m-month", text: "Tháng" }), month,
        h("button", { class: "btn", type: "button", text: "Tải CSV tháng này", disabled: !meals.length, onclick: function () {
          // "﻿": without the BOM Excel reads the file as ANSI and garbles Vietnamese letters.
          download("bua-an-" + mealMonth + ".csv", "﻿" + BackupFormat.mealsToCsv(meals.map(function (m) { return { date: m.date, name: m.name, calories: m.calories, protein: m.protein, carbs: m.carbs, fat: m.fat }; })), "text/csv");
        } })]),
      form, formErr, flagNotice,
      allMeals.length ? h("div", { class: "row" }, [h("label", { for: "m-show", text: "Hiển thị" }), showSel, selectFlagged, clearSel, bulk]) : null,
      meals.length ? h("table", {}, [h("thead", {}, [h("tr", {}, [h("th", { text: "" }), h("th", { text: "Món" }), h("th", { class: "num", text: "kcal" }), h("th", { class: "num", text: "Đạm" }),
        h("th", { class: "num", text: "Carb" }), h("th", { class: "num", text: "Béo" }), h("th", { text: "" })])]), tbody])
        : h("p", { class: "muted", text: "Tháng này chưa có bữa ăn nào." })]);
  }

  // --------------------------------------------------------------- Thống kê

  var statsDays = 30;
  var statsIncludeOutliers = false;
  var MEALS_LIMIT = 1000; // Macros' maximum; when hit, the oldest days of the range may be missing
  var SVG_NS = "http://www.w3.org/2000/svg";

  function svgEl(tag, attrs, text) {
    var n = document.createElementNS(SVG_NS, tag);
    Object.keys(attrs || {}).forEach(function (k) { n.setAttribute(k, String(attrs[k])); });
    if (text != null) n.textContent = text;
    return n;
  }

  async function renderStats() {
    var range = NutritionStats.dayRange(todayIso(), statsDays);
    var results = await Promise.all([
      cached("stats:meals:" + statsDays, function () { return client.macros.meals.list({ start: range.start, end: range.end, limit: MEALS_LIMIT }); }),
      cached("settings", client.macros.settings.get).catch(function () { return null; })
    ]);
    var meals = results[0].value;
    var goals = results[1] ? NutritionStats.goalsFromSettings(results[1].value) : NutritionStats.goalsFromSettings(null);
    var daily = NutritionStats.dailyTotals(meals, range.days);
    var s = NutritionStats.summarize(daily, goals, { includeOutliers: statsIncludeOutliers });
    var outliers = NutritionStats.outlierDays(daily, goals.calories);

    var picker = h("select", { id: "st-days", onchange: function (e) { statsDays = Number(e.target.value); openTab("stats"); } },
      [[7, "7 ngày"], [30, "30 ngày"], [90, "90 ngày"]].map(function (o) { return h("option", { value: String(o[0]), text: o[1], selected: statsDays === o[0] }); }));

    function vsGoal(value, goal, unit) {
      if (value == null) return "—";
      return fmtNum(value, 0) + (goal ? " / " + fmtNum(goal, 0) : "") + " " + unit;
    }

    var tiles = h("div", { class: "grid" }, [
      stat(s.loggedDays + "/" + s.days, "ngày có ghi bữa ăn (" + s.mealCount + " bữa)"),
      stat(vsGoal(s.avgCalories, goals.calories, "kcal"), "trung bình mỗi ngày đã ghi"),
      stat(vsGoal(s.avgProtein, goals.protein, "g"), "đạm trung bình / mục tiêu"),
      s.hasGoal ? stat(s.onTarget + " ngày", "đạt mục tiêu calo (±" + Math.round(NutritionStats.TOLERANCE * 100) + "%) · vượt " + s.over + " · thiếu " + s.under)
        : stat("—", "chưa đặt mục tiêu calo trong Macros")
    ]);

    var macros = h("div", {}, [
      macroBar("Đạm", s.avgProtein, goals.protein),
      macroBar("Carb", s.avgCarbs, goals.carbs),
      macroBar("Béo", s.avgFat, goals.fat)
    ]);

    var notes = [];
    if (meals.length >= MEALS_LIMIT) notes.push(h("p", { class: "error", text: "Có hơn " + MEALS_LIMIT + " bữa trong khoảng này; những ngày cũ nhất có thể bị thiếu." }));
    if (!results[1]) notes.push(h("p", { class: "muted", text: "Không tải được mục tiêu từ Macros, nên chưa so sánh với mục tiêu." }));
    if (outliers.length) notes.push(outlierNotice(outliers));

    return h("div", {}, [
      h("div", { class: "card" }, [h("h2", { text: "Thống kê dinh dưỡng" }),
        h("div", { class: "row" }, [h("label", { for: "st-days", text: "Khoảng thời gian" }), picker,
          h("span", { class: "muted", text: range.start + " → " + range.end }),
          h("button", { class: "btn", type: "button", text: "↻ Làm mới", onclick: function () { openTab("stats", true); } })]),
        tiles].concat(notes)),
      h("div", { class: "card" }, [h("h2", { text: "Calo mỗi ngày" }),
        s.loggedDays || outliers.length ? calorieChart(daily, goals.calories) : h("p", { class: "muted", text: "Chưa có bữa ăn nào trong khoảng này. Ghi bữa ăn ở tab “Bữa ăn” hoặc từ chi tiết một lần phân tích." }),
        s.loggedDays || outliers.length ? legend(goals.calories) : null]),
      h("div", { class: "card" }, [h("h2", { text: "Macro trung bình (ngày đã ghi)" }), macros])
    ]);
  }

  /** Days that cannot be real eating (test entries, a whole recipe logged as one serving). */
  function outlierNotice(days) {
    var include = h("input", { type: "checkbox", id: "st-outliers", checked: statsIncludeOutliers,
      onchange: function (e) { statsIncludeOutliers = e.target.checked; openTab("stats", true); } });
    return h("div", { class: "detail" }, [
      h("p", { class: "error", text: "⚠ " + days.length + " ngày có số liệu bất thường"
        + (statsIncludeOutliers ? " (đang được tính vào trung bình)." : " nên chưa được tính vào trung bình và không dùng để chia thang biểu đồ.") }),
      h("ul", {}, days.map(function (d) {
        return h("li", {}, [d.date + ": " + d.count + " bữa, " + fmtNum(d.calories, 0) + " kcal"
          + (d.maxMeal > NutritionStats.OUTLIER_MEAL_KCAL ? " (có bữa tới " + fmtNum(d.maxMeal, 0) + " kcal)" : "") + " ",
          h("button", { class: "btn-link", type: "button", text: "Xem / xóa ở tab Bữa ăn", onclick: function () {
            mealMonth = d.date.slice(0, 7); location.hash = "meals";
          } })]);
      })),
      h("p", { class: "muted", text: "Thường là bữa ghi thử, ghi trùng, hoặc cả nồi công thức ghi thành một phần. Không có gì bị xóa tự động." }),
      h("div", { class: "row" }, [include, h("label", { for: "st-outliers", text: "Vẫn tính các ngày này" })])]);
  }

  function macroBar(label, value, goal) {
    if (value == null) return h("p", { class: "muted", text: label + ": chưa có dữ liệu." });
    var pct = goal ? Math.round(value / goal * 100) : null;
    return h("div", { class: "macro" }, [
      h("div", { class: "macro-head" }, [h("span", { text: label }), h("span", { class: "muted", text: fmtNum(value, 0) + " g" + (goal ? " / " + fmtNum(goal, 0) + " g (" + pct + "%)" : "") })]),
      goal ? h("div", { class: "bar", role: "img", "aria-label": label + " " + pct + "% mục tiêu" }, [h("i", { class: pct > 110 ? "over" : "", style: "width:" + Math.min(100, pct) + "%" })]) : null
    ]);
  }

  function legend(goal) {
    var items = [["on", "Đạt mục tiêu"], ["over", "Vượt"], ["under", "Thiếu"]];
    return h("div", { class: "legend" }, goal
      ? items.map(function (i) { return h("span", {}, [h("i", { class: "sw sw-" + i[0] }), i[1]]); }).concat([h("span", {}, [h("i", { class: "sw sw-goal" }), "Mục tiêu " + fmtNum(goal, 0) + " kcal"])])
      : [h("span", { class: "muted", text: "Đặt mục tiêu calo trong Macros để tô màu theo mục tiêu." })]);
  }

  function calorieChart(daily, goal) {
    var W = 720, H = 240, PL = 44, PR = 8, PT = 10, PB = 26;
    // A suspicious day does not set the scale (it would flatten every real day); its bar is cut at the top and labelled.
    var max = NutritionStats.chartMax(daily, goal);
    var plotW = W - PL - PR, plotH = H - PT - PB;
    var step = plotW / daily.length, bw = Math.max(1, step * 0.7);
    function py(v) { return PT + plotH - v / max * plotH; }

    var svg = svgEl("svg", { viewBox: "0 0 " + W + " " + H, class: "chart", role: "img",
      "aria-label": "Biểu đồ calo mỗi ngày từ " + daily[0].date + " đến " + daily[daily.length - 1].date + (goal ? ", mục tiêu " + Math.round(goal) + " kcal" : "") });
    // y axis: 0, half, max
    [0, max / 2, max].forEach(function (v) {
      svg.appendChild(svgEl("line", { x1: PL, x2: W - PR, y1: py(v), y2: py(v), class: "grid-line" }));
      svg.appendChild(svgEl("text", { x: PL - 6, y: py(v) + 4, "text-anchor": "end", class: "axis" }, fmtNum(v, 0)));
    });
    if (goal) {
      var lo = goal * (1 - NutritionStats.TOLERANCE), hi = Math.min(max, goal * (1 + NutritionStats.TOLERANCE));
      svg.appendChild(svgEl("rect", { x: PL, y: py(hi), width: plotW, height: py(lo) - py(hi), class: "goal-band" }));
    }
    daily.forEach(function (d, i) {
      var x = PL + i * step + (step - bw) / 2;
      var cls = NutritionStats.classify(d.calories, goal, d.count);
      if (d.count) {
        var clipped = d.calories > max;
        var shown = clipped ? max : d.calories;
        var bar = svgEl("rect", { x: x, y: py(shown), width: bw, height: Math.max(1, py(0) - py(shown)),
          class: "bar-" + (cls || "plain") + (NutritionStats.isOutlier(d, goal) ? " bar-outlier" : ""), rx: Math.min(2, bw / 4) });
        bar.appendChild(svgEl("title", {}, d.date + ": " + fmtNum(d.calories, 0) + " kcal, " + d.count + " bữa"
          + (NutritionStats.isOutlier(d, goal) ? " (bất thường)" : "")));
        svg.appendChild(bar);
        if (clipped) svg.appendChild(svgEl("text", { x: x + bw / 2, y: PT + 10, "text-anchor": "middle", class: "axis outlier-label" }, "▲ " + fmtNum(d.calories, 0)));
      }
      var every = Math.ceil(daily.length / 8), lastI = daily.length - 1;
      // Regular ticks, plus the last day; a regular tick too close to the last one is dropped so labels never overlap.
      if ((i % every === 0 && lastI - i >= every / 2) || i === lastI) {
        svg.appendChild(svgEl("text", { x: PL + i * step + step / 2, y: H - 8, "text-anchor": "middle", class: "axis" }, d.date.slice(8, 10) + "/" + d.date.slice(5, 7)));
      }
    });
    if (goal) svg.appendChild(svgEl("line", { x1: PL, x2: W - PR, y1: py(goal), y2: py(goal), class: "goal-line" }));
    return svg;
  }

  // --------------------------------------------------------------- Cân nặng

  async function renderWeights() {
    var both = await Promise.all([
      cached("weights", function () { return client.macros.weights.list({ limit: 365 }); }),
      cached("weights:trend", function () { return client.macros.weights.trend({ days: 365 }); }).catch(function () { return null; })
    ]);
    var res = both[0], trend = both[1] ? both[1].value : null;
    var readOnly = res.stale;
    var list = res.value.filter(function (w) { return !undoHidden["weight:" + w.id]; });

    var date = h("input", { type: "date", id: "w-date", value: todayIso(), max: todayIso(), required: true });
    var kg = h("input", { type: "number", id: "w-kg", min: "1", max: "700", step: "0.1", required: true, style: "width:100px" });
    var err = h("p", { class: "error", role: "alert" });
    var form = h("form", { class: "row", onsubmit: async function (e) {
      e.preventDefault();
      try {
        await client.macros.weights.save({ date: date.value, weight_kg: Number(kg.value) });
        toast("Đã lưu cân nặng (nếu đã có ngày này thì được cập nhật).");
        openTab("weights", true);
      } catch (x) { err.textContent = x.message; }
    } }, [h("div", {}, [h("label", { for: "w-date", text: "Ngày" }), date]), h("div", {}, [h("label", { for: "w-kg", text: "Cân nặng (kg)" }), kg]),
      h("button", { class: "btn btn-primary", type: "submit", text: "Lưu", disabled: readOnly })]);

    var tbody = h("tbody");
    list.slice().reverse().forEach(function (w) {
      tbody.appendChild(h("tr", {}, [h("td", { text: w.date }), h("td", { class: "num", text: fmtNum(w.weight_kg) }),
        h("td", {}, [h("button", { class: "btn", type: "button", text: "Xóa", disabled: readOnly, "aria-label": "Xóa lần cân " + w.date, onclick: function () {
          undo.enqueue({ id: "weight:" + w.id, label: w.date + " · " + w.weight_kg + " kg", commit: function () { return client.macros.weights.remove(w.id, true); } });
          openTab("weights", true);
        } })])]));
    });
    return h("div", { class: "card" }, [h("h2", { text: "Cân nặng" }), form, err, weightSummary(trend), weightChart(list, trend),
      list.length ? h("table", {}, [h("thead", {}, [h("tr", {}, [h("th", { text: "Ngày" }), h("th", { class: "num", text: "kg" }), h("th", { text: "" })])]), tbody])
        : h("p", { class: "muted", text: "Chưa có lần cân nào." })]);
  }

  /** Latest smoothed weight and the weekly rate, as Macros computes them (nothing is re-derived here). */
  function weightSummary(trend) {
    if (!trend || !trend.point_count) return null;
    var rate = trend.weekly_rate_kg;
    var rateText = rate == null ? "chưa đủ lần cân để tính tốc độ"
      : Math.abs(rate) < 0.05 ? "gần như ổn định" : (rate > 0 ? "tăng " : "giảm ") + fmtNum(Math.abs(rate), 2) + " kg/tuần";
    return h("div", { class: "grid" }, [
      stat(trend.latest_trend_kg == null ? "—" : fmtNum(trend.latest_trend_kg) + " kg", "cân nặng xu hướng (đã làm mượt)"),
      stat(rateText, "tốc độ thay đổi"),
      stat(String(trend.point_count), "lần cân trong 365 ngày")
    ]);
  }

  /** Dots for each weigh-in, a line for the smoothed trend (when Macros returned one). */
  function weightChart(list, trend) {
    if (list.length < 2) return h("p", { class: "muted", text: list.length ? "Cần ít nhất 2 lần cân để vẽ biểu đồ." : "" });
    var W = 720, H = 240, PL = 44, PR = 12, PT = 10, PB = 26;
    var points = trend && trend.points && trend.points.length >= 2 ? trend.points : null;
    var xs = list.map(function (w) { return Date.parse(w.date + "T00:00:00Z"); });
    var allY = list.map(function (w) { return w.weight_kg; }).concat(points ? points.map(function (p) { return p.trend_kg; }) : []);
    var allX = xs.concat(points ? points.map(function (p) { return Date.parse(p.date + "T00:00:00Z"); }) : []);
    var x0 = Math.min.apply(null, allX), x1 = Math.max.apply(null, allX);
    var y0 = Math.floor(Math.min.apply(null, allY) - 0.5), y1 = Math.ceil(Math.max.apply(null, allY) + 0.5);
    function px(x) { return PL + (x - x0) / ((x1 - x0) || 1) * (W - PL - PR); }
    function py(y) { return PT + (H - PT - PB) - (y - y0) / ((y1 - y0) || 1) * (H - PT - PB); }

    var first = list[0], last = list[list.length - 1];
    var svg = svgEl("svg", { viewBox: "0 0 " + W + " " + H, class: "chart", role: "img",
      "aria-label": "Biểu đồ cân nặng từ " + first.date + " đến " + last.date + ", từ " + first.weight_kg + " đến " + last.weight_kg + " kg" });
    [y0, (y0 + y1) / 2, y1].forEach(function (v) {
      svg.appendChild(svgEl("line", { x1: PL, x2: W - PR, y1: py(v), y2: py(v), class: "grid-line" }));
      svg.appendChild(svgEl("text", { x: PL - 6, y: py(v) + 4, "text-anchor": "end", class: "axis" }, fmtNum(v)));
    });
    [[x0, "start"], [x1, "end"]].forEach(function (t) {
      var iso = new Date(t[0]).toISOString().slice(0, 10);
      svg.appendChild(svgEl("text", { x: px(t[0]), y: H - 8, "text-anchor": t[1], class: "axis" }, iso.slice(8, 10) + "/" + iso.slice(5, 7) + "/" + iso.slice(0, 4)));
    });
    list.forEach(function (w, i) {
      var dot = svgEl("circle", { cx: px(xs[i]), cy: py(w.weight_kg), r: 3, class: "weigh-in" });
      dot.appendChild(svgEl("title", {}, w.date + ": " + fmtNum(w.weight_kg) + " kg"));
      svg.appendChild(dot);
    });
    var linePts = points
      ? points.map(function (p) { return px(Date.parse(p.date + "T00:00:00Z")).toFixed(1) + "," + py(p.trend_kg).toFixed(1); })
      : list.map(function (w, i) { return px(xs[i]).toFixed(1) + "," + py(w.weight_kg).toFixed(1); });
    svg.appendChild(svgEl("polyline", { points: linePts.join(" "), class: "trend-line" }));
    return h("div", {}, [svg, h("div", { class: "legend" }, [
      h("span", {}, [h("i", { class: "sw sw-dot" }), "Lần cân"]),
      h("span", {}, [h("i", { class: "sw sw-goal" }), points ? "Xu hướng (Macros làm mượt)" : "Nối các lần cân"])])]);
  }

  // ------------------------------------------------------- Sao lưu & Khôi phục

  async function renderBackup() {
    var out = h("div", { class: "card" }, [h("h2", { text: "Sao lưu" }),
      h("p", { class: "muted", text: "Một tệp JSON gồm hồ sơ, dị ứng, bữa ăn, cân nặng, lịch sử phân tích và danh sách món đã ăn. Không chứa mật khẩu hay email. Hãy cất tệp ở nơi an toàn: nó có thông tin sức khỏe của bạn." })]);
    var status = h("p", { "aria-live": "polite", class: "muted" });
    var exportBtn = h("button", { class: "btn btn-primary", type: "button", text: "Tạo & tải bản sao lưu", onclick: async function (e) {
      e.target.disabled = true; status.textContent = "Đang tạo…";
      try {
        var parts = await Promise.all([client.macros.data.exportAll(), client.ai.exportData()]);
        var bundle = BackupFormat.build({ macrosExport: parts[0], analysisExport: parts[1], extensionVersion: VERSION });
        download("ai-nutrition-backup-" + todayIso() + ".json", JSON.stringify(bundle, null, 2));
        status.textContent = "Đã tạo: " + (parts[0].meals || []).length + " bữa ăn, " + (parts[0].weights || []).length + " lần cân, " + (parts[1].history || []).length + " lần phân tích, " + (parts[1].meal_logs || []).length + " món đã ăn.";
      } catch (err) { status.textContent = ""; fail(err); } finally { e.target.disabled = false; }
    } });
    out.appendChild(exportBtn); out.appendChild(status);

    var restore = h("div", { class: "card" }, [h("h2", { text: "Khôi phục" }),
      h("p", { class: "muted", text: "Khôi phục là GỘP: không xóa gì của bạn. Dị ứng được cộng thêm, ngày đã có cân nặng được giữ nguyên, bữa ăn và phân tích trùng sẽ được bỏ qua." })]);
    var fileInput = h("input", { type: "file", accept: "application/json,.json", id: "restore-file", "aria-label": "Chọn tệp sao lưu" });
    var preview = h("div", { "aria-live": "polite" });
    fileInput.addEventListener("change", async function () {
      clear(preview);
      var file = fileInput.files[0];
      if (!file) return;
      if (file.size > BackupFormat.MAX_FILE_BYTES) { preview.appendChild(h("p", { class: "error", text: "Tệp quá lớn (tối đa " + (BackupFormat.MAX_FILE_BYTES / 1048576) + " MB)." })); return; }
      var raw;
      try { raw = JSON.parse(await file.text()); } catch (e) { preview.appendChild(h("p", { class: "error", text: "Tệp không phải JSON hợp lệ." })); return; }
      var v = BackupFormat.validate(raw);
      if (!v.ok) { v.errors.forEach(function (m) { preview.appendChild(h("p", { class: "error", text: m })); }); return; }
      var s = v.summary;
      function line(label, x) { return h("li", { text: label + ": " + x.valid + (x.invalid ? " (bỏ " + x.invalid + " mục không hợp lệ)" : "") }); }
      preview.appendChild(h("div", { class: "detail" }, [
        h("p", { text: "Bản sao lưu tạo lúc " + (s.createdAt ? fmtDate(s.createdAt) : "không rõ") + " gồm:" }),
        h("ul", {}, [line("Bữa ăn", s.meals), line("Lần cân", s.weights), line("Lịch sử phân tích", s.history), line("Ghi chú công thức", s.recipeNotes), line("Món đã ăn", s.mealLogs),
          h("li", { text: "Mục dị ứng/ăn kiêng: " + s.dietaryItems }), h("li", { text: "Hồ sơ cơ thể: " + (s.hasProfile ? "có (chỉ để xem, không ghi đè)" : "không") })])]));
      preview.appendChild(h("button", { class: "btn btn-primary", type: "button", text: "Khôi phục (gộp)", onclick: function (e) { runRestore(v.clean, e.target, preview); } }));
    });
    restore.appendChild(fileInput); restore.appendChild(preview);
    return h("div", {}, [out, restore]);
  }

  async function runRestore(clean, button, area) {
    var ok = await ConfirmDialog.ask({ title: "Khôi phục dữ liệu?", message: "Dữ liệu trong bản sao lưu sẽ được gộp vào tài khoản " + me.email + ". Không có gì hiện có bị xóa.", confirmLabel: "Khôi phục" });
    if (!ok.ok) return;
    button.disabled = true;
    var log = h("ul", { "aria-live": "polite" });
    area.appendChild(log);
    function say(t, bad) { log.appendChild(h("li", { class: bad ? "error" : "", text: t })); }
    var failures = 0;

    try {
      var current = DietaryRules.fromServer(await client.macros.dietary.get());
      var merged = BackupFormat.mergeDietary(current, clean.dietary);
      var patch = DietaryRules.buildPatch(current, merged.lists);
      if (Object.keys(patch).length) await client.macros.dietary.patch(patch);
      var added = DietaryRules.keys().reduce(function (n, k) { return n + merged.added[k]; }, 0);
      say("Dị ứng/ăn kiêng: thêm " + added + " mục mới.");
    } catch (e) { failures++; say("Dị ứng/ăn kiêng: " + e.message, true); }

    if (clean.weights.length) {
      try {
        var existing = await client.macros.weights.list({ limit: 1000 });
        var toSave = BackupFormat.weightsToSave(existing.map(function (w) { return w.date; }), clean.weights, false);
        var saved = 0;
        for (var i = 0; i < toSave.length; i++) { await client.macros.weights.save(toSave[i]); saved++; }
        say("Cân nặng: thêm " + saved + ", giữ nguyên " + (clean.weights.length - saved) + " ngày đã có.");
      } catch (e) { failures++; say("Cân nặng: " + e.message, true); }
    }

    if (clean.meals.length) {
      try {
        var chunks = BackupFormat.splitCsv(clean.meals, 900000), created = 0, skipped = 0;
        for (var c = 0; c < chunks.length; c++) {
          var r = await client.macros.data.importMealsCsv(chunks[c]);
          created += r.inserted || 0;
          skipped += (r.skipped_duplicates || 0) + (r.skipped_invalid || 0);
        }
        say("Bữa ăn: thêm " + created + (skipped ? ", bỏ qua " + skipped + " bữa đã có" : "") + ".");
      } catch (e) { failures++; say("Bữa ăn: " + e.message, true); }
    }

    if (clean.history.length || (clean.recipeNotes && clean.recipeNotes.length) || (clean.mealLogs && clean.mealLogs.length)) {
      try {
        // Notes go in the same call, after the history: the server only attaches a note to a recipe the person has.
        var r2 = await client.ai.importData({ format: "ai-nutrition-analysis", schema_version: 1, history: clean.history, recipe_notes: clean.recipeNotes || [], meal_logs: clean.mealLogs || [] });
        say("Lịch sử phân tích: thêm " + r2.imported + ", trùng " + r2.skipped_duplicates + ", từ chối " + r2.rejected + "."
          + (r2.notes_imported ? " Ghi chú công thức: " + r2.notes_imported + "." : "")
          + (r2.meal_logs_imported ? " Món đã ăn: thêm " + r2.meal_logs_imported + "." : ""));
      } catch (e) { failures++; say("Lịch sử phân tích: " + e.message, true); }
    }

    await cache.clear();
    say(failures ? "Xong, nhưng " + failures + " phần gặp lỗi (các phần còn lại đã được khôi phục)." : "Hoàn tất.", failures > 0);
    toast(failures ? "Khôi phục xong với lỗi." : "Đã khôi phục dữ liệu.", failures > 0);
  }

  // ------------------------------------------------------------ Quyền riêng tư

  async function renderPrivacy() {
    var usage = await cache.usage();
    var cacheCard = h("div", { class: "card" }, [h("h2", { text: "Bản sao tạm trên máy" }),
      h("p", { text: "Có " + usage.entries.length + " mục (" + fmtNum(usage.totalBytes / 1024, 0) + " KB), chỉ để xem khi mất kết nối." }),
      h("button", { class: "btn", type: "button", text: "Xóa bản sao tạm", onclick: async function () { var n = await cache.clear(); toast("Đã xóa " + n + " mục."); openTab("privacy"); } })]);

    // Must list everything DELETE /api/me/data removes (see delete_my_data in backend/app/api/me.py).
    var AI_DATA_REMOVED = ["Lịch sử quét / phân tích công thức", "Danh sách “Đã ăn” (món bạn đã ghi vào bữa ăn)",
      "Yêu thích, tag và ghi chú công thức", "Lượt dùng trợ lý thay thế"];
    var aiCard = h("div", { class: "card" }, [h("h2", { text: "Xóa dữ liệu trên máy chủ AI" }),
      h("p", { text: "Xóa mọi thứ máy chủ AI lưu về bạn:" }),
      h("ul", {}, AI_DATA_REMOVED.map(function (t) { return h("li", { text: t }); })),
      h("p", { text: "Không bị ảnh hưởng: tài khoản, hồ sơ, dị ứng, bữa ăn và cân nặng (lưu ở Macros). Các bữa đã ghi vẫn còn trong tab “Bữa ăn” và “Thống kê”, chỉ mất dấu “đã ăn” gắn với công thức. Không thể hoàn tác — hãy tải bản sao lưu trước." }),
      h("button", { class: "btn btn-danger", type: "button", text: "Xóa toàn bộ dữ liệu trên máy chủ AI", onclick: async function () {
        var ok = await ConfirmDialog.ask({ title: "Xóa toàn bộ dữ liệu trên máy chủ AI?", message: "Những mục sau sẽ bị xóa vĩnh viễn. Bữa ăn trong Macros được giữ nguyên.",
          details: AI_DATA_REMOVED, danger: true, requireText: "XOA", confirmLabel: "Xóa vĩnh viễn" });
        if (!ok.ok) return;
        try { var r = await client.ai.deleteAll("XOA"); await cache.clear(); toast("Đã xóa " + r.history_removed + " lần phân tích" + (r.meal_logs_removed ? ", " + r.meal_logs_removed + " món đã ăn" : "")
          + (r.notes_removed ? ", " + r.notes_removed + " ghi chú công thức" : "") + "."); openTab("privacy"); } catch (e) { fail(e); }
      } })]);

    var acctCard = h("div", { class: "card" }, [h("h2", { text: "Xóa tài khoản" }),
      h("p", { text: "Xóa vĩnh viễn tài khoản Macros Calculator cùng mọi dữ liệu (bữa ăn, cân nặng, hồ sơ) và lịch sử phân tích trên máy chủ AI. Không thể khôi phục." }),
      h("button", { class: "btn btn-danger", type: "button", text: "Xóa tài khoản…", onclick: deleteAccount })]);
    return h("div", {}, [cacheCard, aiCard, acctCard]);
  }

  async function deleteAccount() {
    var reminder = await ConfirmDialog.ask({ title: "Đã sao lưu chưa?", message: "Xóa tài khoản không thể hoàn tác. Bạn nên tải bản sao lưu trước.", confirmLabel: "Tiếp tục", cancelLabel: "Quay lại" });
    if (!reminder.ok) return;
    var pw = await ConfirmDialog.ask({ title: "Xóa tài khoản " + me.email, message: "Nhập mật khẩu để xác nhận.", danger: true, password: true, confirmLabel: "Xóa tài khoản vĩnh viễn" });
    if (!pw.ok) return;
    // The password is checked first (a throw-away login), so a typo never half-deletes. The AI-side
    // history goes next, while the token is still valid; the Macros account goes last and ends the token.
    try {
      await client.macros.login(me.email, pw.value);
    } catch (e) {
      fail(e.status === 401 || e.status === 400 || e.status === 403 ? new Error("Mật khẩu không đúng.") : e);
      return;
    }
    try { await client.ai.deleteAll("XOA"); } catch (e) { fail(new Error("Không xóa được lịch sử phân tích: " + e.message + " Tài khoản chưa bị xóa.")); return; }
    try {
      await client.macros.deleteAccount(pw.value);
    } catch (e) { fail(new Error("Đã xóa lịch sử phân tích nhưng chưa xóa được tài khoản: " + e.message)); return; }
    var aiNote = "";
    await undo.flush();
    await storage.remove(["jwt_token", "cached_user_profile", "cached_nut_profile", "saved_accounts"]);
    await cache.clear();
    showLogin("Tài khoản đã bị xóa." + aiNote);
  }

  // --------------------------------------------------------------------- boot

  (async function boot() {
    try {
      var got = await storage.get(["jwt_token"]);
      token = got.jwt_token || null;
    } catch (e) { token = null; }
    if (!token) { showLogin(""); checkServices(); return; }
    await start();
  })();
})();
