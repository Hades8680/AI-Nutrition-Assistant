// Background Service Worker for Manifest V3
// Handles Context Menus, Side Panel routing, and Storage communication

chrome.runtime.onInstalled.addListener(() => {
  console.log("[AI Nutrition] Extension installed / updated.");

  // 1. Create Context Menu for Highlighted Text
  try {
    chrome.contextMenus.create({
      id: "ai_nutrition_analyze_selection",
      title: "🥗 Phân tích dinh dưỡng với AI Nutrition",
      contexts: ["selection"]
    });
  } catch (err) {
    console.warn("[AI Nutrition] Context menu creation notice:", err);
  }

  // 2. Configure Side Panel Behavior (allow opening via button or context menu)
  if (chrome.sidePanel && chrome.sidePanel.setPanelBehavior) {
    chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: false }).catch((e) => {
      console.warn("[AI Nutrition] setPanelBehavior error:", e);
    });
  }
});

// Handle Context Menu click
chrome.contextMenus.onClicked.addListener(async (info, tab) => {
  if (info.menuItemId === "ai_nutrition_analyze_selection" && info.selectionText) {
    const lines = info.selectionText
      .split(/\r?\n|;|,/)
      .map(s => s.trim())
      // Keep anything with a letter in it. A length cut-off dropped two-letter foods ("cá", "mè", "gà", "mì"),
      // some of which are allergens and so must reach the allergy check.
      .filter(s => /\p{L}/u.test(s));

    const quickData = {
      name: "Đoạn văn bản đã chọn",
      raw_ingredients_text: lines.length > 0 ? lines : [info.selectionText.trim()],
      source_url: tab?.url || "",
      timestamp: Date.now()
    };

    await chrome.storage.local.set({ quick_analyze_payload: quickData });

    // Open side panel if supported
    if (tab?.id && chrome.sidePanel && chrome.sidePanel.open) {
      try {
        await chrome.sidePanel.open({ tabId: tab.id });
      } catch (err) {
        console.warn("[AI Nutrition] Unable to open side panel directly:", err);
      }
    }
  }
});

// Handle messages from content script or popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === "OPEN_SIDE_PANEL") {
    // From a page's content script the tab is sender.tab; from an extension page (popup) there is
    // none, so fall back to the tab the caller named, then to the active tab of the focused window.
    const fromSender = sender.tab ? sender.tab.id : request.tabId;
    if (chrome.sidePanel && chrome.sidePanel.open) {
      const done = (p) => p
        .then(() => sendResponse({ success: true }))
        .catch((err) => sendResponse({ success: false, error: err.message }));
      if (fromSender) {
        // Known tab (the page's content script): call open() right here, synchronously.
        // sidePanel.open only works inside the user's click, and an extra async hop loses it.
        done(chrome.sidePanel.open({ tabId: fromSender }));
      } else {
        done(chrome.tabs.query({ active: true, lastFocusedWindow: true }).then((t) => {
          if (!t[0] || t[0].id == null) throw new Error("tabId missing");
          return chrome.sidePanel.open({ tabId: t[0].id });
        }));
      }
      return true; // Keep message channel open for async response
    } else {
      sendResponse({ success: false, error: "Side Panel API not supported or tabId missing." });
    }
  } else if (request.action === "UPDATE_RECIPE_BADGE") {
    const count = request.count || 0;
    const tabId = sender.tab ? sender.tab.id : undefined;
    if (count > 0) {
      chrome.action.setBadgeText({ text: String(count), tabId });
      chrome.action.setBadgeBackgroundColor({ color: "#10B981", tabId });
    } else {
      chrome.action.setBadgeText({ text: "", tabId });
    }
    sendResponse({ success: true });
  }
  return true;
});
