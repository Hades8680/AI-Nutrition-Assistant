// Comprehensive Multi-Recipe Extractor & In-Page Assistant for Manifest V3
// Supports: JSON-LD Graph/Array, Multi-Heading DOM Sections, Vietnamese Culinary Heuristics,
// and In-page Floating Smart Widget

let detectedRecipesCache = [];
let activeRecipeIndex = 0;

function cleanRecipeTitle(text) {
  let title = text || document.querySelector('h1')?.innerText?.trim() || document.title;
  // Remove site name suffixes (e.g., "- Hướng Nghiệp Á Âu", "| Bách Hóa XANH", "- Cookpad", "- Eva.vn")
  title = title.split(/\s*[-–|•]\s*/)[0].trim();
  // Remove leading numbers or labels like "1. ", "Món 1: " if desired or keep clean
  return title || "Công thức món ăn";
}

// The wording rules live in src/shared/ingredient_filter.js (loaded before this file, and unit-tested).
function isLikelyIngredient(text) {
  return self.AINutIngredientFilter.isLikelyIngredient(text);
}


// Lines of the section that starts at `headingEl`, read in document order up to the next heading.
// Some sites wrap the heading in its own box (<div><h2>..</h2></div>) and put the list after the
// box, so the heading has no useful siblings and walking nextElementSibling finds nothing.
// keepAll: under an "Nguyên liệu" heading every line is an ingredient ("Gia vị: xì dầu, mắm..."
// has no quantity), elsewhere the wording decides.
function collectSectionLines(headingEl, keepAll) {
  const scope = headingEl.closest('article, main, .content-detail, .detail-content, .post-content, .entry-content') || document.body;
  const nodes = Array.from(scope.querySelectorAll('h1, h2, h3, h4, p, ul, ol'));
  const start = nodes.indexOf(headingEl);
  if (start < 0) return [];

  const lines = [];
  let lastBlock = null;
  for (let i = start + 1; i < nodes.length && lines.length < 40; i++) {
    const el = nodes[i];
    if (headingEl.contains(el)) continue;
    if (/^H[1-4]$/.test(el.tagName)) break;                         // the next section begins
    if (lastBlock && lastBlock.contains(el)) continue;               // list nested in a block already read
    if (el.closest('figure, figcaption, aside, nav, header, footer')) continue;
    lastBlock = el;

    const raw = (el.tagName === 'UL' || el.tagName === 'OL')
      ? Array.from(el.querySelectorAll('li')).map(li => li.innerText)
      : (el.innerText || '').split('\n');
    for (const piece of raw) {
      const line = (piece || '').trim().replace(/\s+/g, ' ').replace(/^[-+•*]\s*/, '');
      if (line.length < 2 || line.length >= 200) continue;
      if (keepAll) {
        if (line.length >= 150) return lines;                        // prose: the list is over
        lines.push(line);
      } else if (line.length < 150 && isLikelyIngredient(line)) {
        lines.push(line);
      }
    }
  }
  return lines;
}

// 1. Multi-Recipe Extraction from JSON-LD
function extractAllJsonLdRecipes() {
  const recipes = [];
  const scripts = document.querySelectorAll('script[type="application/ld+json"]');

  for (const script of scripts) {
    try {
      const data = JSON.parse(script.textContent);
      const candidates = [];

      function inspectItem(item) {
        if (!item || typeof item !== 'object') return;
        const type = item["@type"];
        const isRecipe = type === "Recipe" || (Array.isArray(type) && type.includes("Recipe"));
        if (isRecipe) candidates.push(item);
        if (Array.isArray(item["@graph"])) {
          item["@graph"].forEach(inspectItem);
        }
      }

      if (Array.isArray(data)) {
        data.forEach(inspectItem);
      } else {
        inspectItem(data);
      }

      for (const candidate of candidates) {
        // Rules live in src/shared/yield_parser.js (loaded before this file, unit-tested):
        // "2 potpies (8 servings each)" must be 16, not 2.
        const servings = self.AINutYieldParser.servingsFromYield(candidate.recipeYield);

        let instructions = [];
        if (candidate.recipeInstructions) {
          if (Array.isArray(candidate.recipeInstructions)) {
            instructions = candidate.recipeInstructions.map(i => typeof i === 'string' ? i : (i.text || ''));
          } else if (typeof candidate.recipeInstructions === 'string') {
            instructions = [candidate.recipeInstructions];
          }
        }

        const ingredients = Array.isArray(candidate.recipeIngredient) ? candidate.recipeIngredient : (candidate.ingredients || []);
        if (ingredients && ingredients.length > 0) {
          recipes.push({
            name: candidate.name || cleanRecipeTitle(),
            source_url: window.location.href,
            servings: servings,
            raw_ingredients_text: ingredients,
            instructions: instructions,
            source: "json-ld"
          });
        }
      }
    } catch (e) {
      // Ignore JSON parse errors in invalid LD scripts
    }
  }

  return recipes;
}

// 2. Multi-Recipe Extraction from DOM Headings (e.g., "1. Sườn xào...", "2. Canh bí đỏ...")
function extractMultiRecipesFromDom() {
  const recipes = [];
  const headingCandidates = document.querySelectorAll('h2, h3, h4');
  const multiRecipePattern = /^(?:món\s*(?:số)?\s*\d+|bài\s*\d+|\d+[\.\:\-\/]|công\s*thức\s*\d+)\s*[:.-]?\s*(.+)/i;
  const foodKeywordsPattern = /(thịt|cá|bò|gà|heo|tôm|canh|sườn|kho|xào|hấp|chiên|nướng|lẩu|gỏi|nộm|cháo|súp|bún|phở|chè)/i;

  const procedureHeadingPattern = /(cách\s*làm|cách\s*nấu|cách\s*chế\s*biến|hướng\s*dẫn|các\s*bước|thực\s*hiện|bước\s*\d|lưu\s*ý|mẹo|thưởng\s*thức|yêu\s*cầu\s*thành\s*phẩm)/i;
  const foundSections = [];

  headingCandidates.forEach(h => {
    const text = h.innerText?.trim();
    if (!text || text.length < 4 || text.length > 120) return;

    // "2. Cách làm ...", "3. Một số lưu ý ..." are numbered like dishes but hold method and tips.
    if (procedureHeadingPattern.test(text)) return;
    if (multiRecipePattern.test(text) || (foodKeywordsPattern.test(text) && !text.toLowerCase().includes('cách làm') && !text.toLowerCase().includes('lưu ý'))) {
      foundSections.push(h);
    }
  });

  if (foundSections.length >= 2) {
    const M = self.AINutMultiRecipe;
    let pendingDishTitle = null;

    for (let i = 0; i < foundSections.length; i++) {
      const headingEl = foundSections[i];
      const nextHeadingEl = foundSections[i + 1] || null;
      const headingText = headingEl.innerText.trim();
      const isIngredientHeading = /(nguyên\s*liệu|thành\s*phần)/i.test(headingText);
      const cleanedHeadingTitle = (M && M.numberedTitle(headingText)) || headingText;
      const dishFromHeading = isIngredientHeading && M ? M.dishFromIngredientHeading(headingText) : "";
      const recipeTitle = isIngredientHeading
        ? (dishFromHeading || pendingDishTitle || cleanRecipeTitle())
        : cleanedHeadingTitle;
      const ingredients = [];

      let current = headingEl.nextElementSibling;
      let depth = 0;

      while (current && current !== nextHeadingEl && depth < 30) {
        depth++;
        // Check for ingredient lists
        if (current.tagName === 'UL' || current.tagName === 'OL') {
          current.querySelectorAll('li').forEach(li => {
            const txt = li.innerText?.trim()?.replace(/\s+/g, ' ');
            // Under an "Nguyên liệu" heading every item is an ingredient, including "Gia vị: muối, tiêu"
            // that has no quantity. Elsewhere the wording decides.
            const keep = isIngredientHeading ? (txt && txt.length > 1 && txt.length < 200) : (txt && isLikelyIngredient(txt));
            if (keep) {
              ingredients.push(txt);
            }
          });
        } else if (current.tagName === 'P' || current.tagName === 'DIV') {
          const lines = current.innerText.split('\n').map(l => l.trim()).filter(Boolean);
          for (const line of lines) {
            if (line.length < 150 && isLikelyIngredient(line)) {
              ingredients.push(line.replace(/^[-+•*]\s*/, ''));
            }
          }
        }
        current = current.nextElementSibling;
      }

      if (ingredients.length < 2) {
        ingredients.length = 0;
        ingredients.push(...collectSectionLines(headingEl, isIngredientHeading));
      }

      if (ingredients.length >= 2) {
        recipes.push({
          name: recipeTitle,
          source_url: window.location.href,
          servings: (M && M.servingsFromText(headingText)) || 1,
          raw_ingredients_text: ingredients,
          instructions: [],
          source: "dom-multi-section",
          _fromIngredientHeading: isIngredientHeading
        });
        pendingDishTitle = null;
      } else if (!isIngredientHeading) {
        // Parent dish heading (e.g. "1 Cá hồi sốt chanh bơ tỏi") whose ingredients live under a child "Nguyên liệu" heading.
        pendingDishTitle = cleanedHeadingTitle;
      }
    }

    if (recipes.length === 1 && recipes[0]._fromIngredientHeading) {
      // Single-recipe article whose only matched heading was "1. Nguyên liệu làm ...": keep the article title.
      recipes[0].name = cleanRecipeTitle();
    }
    const seen = {};
    recipes.forEach(r => {
      delete r._fromIngredientHeading;
      const k = (r.name || "").toLowerCase();
      seen[k] = (seen[k] || 0) + 1;
    });
    if (recipes.length > 1) {
      recipes.forEach((r, idx) => {
        if (seen[(r.name || "").toLowerCase()] > 1) {
          r.name = `Cách ${idx + 1}: ${r.name}`;
        }
      });
    }
  }

  return recipes;
}

// 3. Single Recipe Extraction (Fallback)
function extractSingleRecipeFromDom() {
  const title = cleanRecipeTitle();
  const ingredients = [];

  // Detect servings from DOM
  let detectedServings = 1;
  const yieldEl = document.querySelector('[itemprop="recipeYield"], .recipe-yield, .yield, .servings, .khau-phan, .phan-an, .recipe-meta, .cook-time');
  if (yieldEl) {
    const m = yieldEl.innerText.match(/(\d+)\s*(?:-\s*(\d+))?\s*(người|phần|khẩu phần|servings?|portions?)/i) || yieldEl.innerText.match(/\d+/);
    if (m) {
      const parsed = parseInt(m[1] || m[0], 10);
      if (parsed > 0 && parsed <= 50) detectedServings = parsed;
    }
  }

  // Schema itemprop search
  const itempropEls = document.querySelectorAll('[itemprop="recipeIngredient"], [itemprop="ingredients"]');
  if (itempropEls.length > 0) {
    itempropEls.forEach(el => {
      const text = el.innerText?.trim()?.replace(/\s+/g, ' ');
      if (text && text.length > 1 && text.length < 250) {
        ingredients.push(text);
      }
    });
    if (ingredients.length > 0) {
      return { name: title, source_url: window.location.href, servings: detectedServings, raw_ingredients_text: ingredients, instructions: [], source: "microdata" };
    }
  }

  // Class based selectors
  const specificSelectors = [
    // Recipe plugins used by many English sites: WP Recipe Maker (Love & Lemons ...) and
    // Mediavine "structured ingredients" (Simply Recipes ...).
    'li.wprm-recipe-ingredient',
    '.mm-recipes-structured-ingredients__list-item',
    '.recipe-ingredients li',
    '.ingredients-list li',
    '.ingredient-item',
    '.ingredient__details',
    '[data-ingredient]',
    'ol#recipe-ingredients li',
    'ul#recipe-ingredients li',
    'div#ingredients li',
    'div#ingredients .ingredient',
    '.entry-content ul li',
    '.post-content ul li',
    '.recipe-box ul li'
  ];

  for (const selector of specificSelectors) {
    const els = document.querySelectorAll(selector);
    if (els.length >= 2) {
      const candidateList = [];
      els.forEach(el => {
        // Recipe plugins put a tick box glyph (▢) in front of each line.
        const text = el.innerText?.replace(/^[\s▢☐□◻]+/u, '')?.trim()?.replace(/\s+/g, ' ');
        if (text && text.length >= 2 && text.length <= 200 && !text.includes('\n\n')) {
          candidateList.push(text);
        }
      });
      if (candidateList.some(isLikelyIngredient)) {
        return { name: title, source_url: window.location.href, servings: detectedServings, raw_ingredients_text: candidateList, instructions: [], source: "dom-selectors" };
      }
    }
  }

  // Smart Vietnamese Heading Navigation
  const headings = document.querySelectorAll('h1, h2, h3, h4, h5, h6, strong, b, p.heading, span.heading');
  const ingredientRegex = /(nguyên\s*liệu|thành\s*phần|chuẩn\s*bị\s*nguyên\s*liệu|cần\s*chuẩn\s*bị)/i;
  const stopHeadingRegex = /(cách\s*làm|hướng\s*dẫn|các\s*bước|thực\s*hiện|bước\s*\d|lưu\s*ý|thưởng\s*thức|yêu\s*cầu)/i;

  for (const h of headings) {
    const hText = h.innerText?.trim() || "";
    if (ingredientRegex.test(hText) && !stopHeadingRegex.test(hText)) {
      let sibling = h.nextElementSibling;
      let depth = 0;
      while (sibling && depth < 20) {
        depth++;
        const sibText = sibling.innerText?.trim() || "";
        if (sibling.matches && sibling.matches('h1, h2, h3, h4, h5, h6') && stopHeadingRegex.test(sibText)) {
          break;
        }

        if (sibling.tagName === 'UL' || sibling.tagName === 'OL') {
          const listItems = sibling.querySelectorAll('li');
          listItems.forEach(li => {
            const txt = li.innerText?.trim()?.replace(/\s+/g, ' ');
            if (txt && txt.length > 1 && txt.length < 200) {
              ingredients.push(txt);
            }
          });
          if (ingredients.length > 0) break;
        } else if ((sibling.tagName === 'P' || sibling.tagName === 'DIV') && sibling.querySelector('ul li, ol li')) {
          // The structure already says "ingredient list", so keep every item instead of filtering by
          // wording (which dropped "Ớt: 1 quả" and "Củ cải trắng: 3 củ").
          sibling.querySelectorAll('ul li, ol li').forEach(li => {
            const txt = li.innerText?.trim()?.replace(/\s+/g, ' ');
            if (txt && txt.length > 1 && txt.length < 200) ingredients.push(txt);
          });
          if (ingredients.length > 0) break;
        } else if (sibling.tagName === 'P' || sibling.tagName === 'DIV') {
          const lines = sibText.split('\n').map(l => l.trim().replace(/\s+/g, ' ')).filter(Boolean);
          for (const line of lines) {
            if (stopHeadingRegex.test(line)) break;
            if (line.length > 2 && line.length < 180 && (isLikelyIngredient(line) || line.startsWith('-') || line.startsWith('+') || line.startsWith('•'))) {
              ingredients.push(line.replace(/^[-+•*]\s*/, ''));
            }
          }
        }
        sibling = sibling.nextElementSibling;
      }

      if (ingredients.length === 0) {
        ingredients.push(...collectSectionLines(h, true));
      }

      if (ingredients.length > 0) {
        return { name: title, source_url: window.location.href, servings: detectedServings, raw_ingredients_text: ingredients, instructions: [], source: "heading-sibling-scan" };
      }
    }
  }

  // Heuristic Scan
  const articleContent = document.querySelector('article, .post-content, .entry-content, .detail-content, .content-detail, main') || document.body;
  if (articleContent) {
    const allParagraphs = articleContent.querySelectorAll('p, li');
    const matched = [];
    allParagraphs.forEach(p => {
      const text = p.innerText?.trim()?.replace(/\s+/g, ' ');
      if (text && text.length > 2 && text.length < 150 && isLikelyIngredient(text)) {
        matched.push(text);
      }
    });
    if (matched.length >= 4) {
      return { name: title, source_url: window.location.href, servings: 1, raw_ingredients_text: matched, instructions: [], source: "content-scan" };
    }
  }

  return null;
}

// 4. One entry per "Nguyên liệu …" block, with the dish it belongs to.
// Sites such as Điện máy XANH put several methods on one page ("1. Ếch rang muối", "2. …"),
// each with its own "Nguyên liệu làm … — Cho 2 người" block. Whether those blocks are separate
// dishes is decided in src/shared/multi_recipe.js (unit-tested); this only reads the page.
function ingredientBlockLines(headingEl) {
  const box = headingEl.parentElement;
  // The block is its own box (<div class="staple"><h2>Nguyên liệu…</h2><span>Ếch 400 g</span>…):
  // every element after the heading in that box is one ingredient.
  if (box && !/^(BODY|MAIN|ARTICLE)$/.test(box.tagName) && box.querySelectorAll('h1, h2, h3, h4').length === 1) {
    const lines = [];
    let seenHeading = false;
    for (const child of box.children) {
      if (child === headingEl || child.contains(headingEl)) { seenHeading = true; continue; }
      if (!seenHeading || child.closest('figure, figcaption')) continue;
      const pieces = (child.tagName === 'UL' || child.tagName === 'OL')
        ? Array.from(child.querySelectorAll('li')).map(li => li.innerText)
        : (child.innerText || '').split('\n');
      for (const piece of pieces) {
        const line = (piece || '').trim().replace(/\s+/g, ' ').replace(/^[-+•*]\s*/, '');
        if (line.length >= 2 && line.length < 150) lines.push(line);
      }
    }
    const merged = self.AINutMultiRecipe.mergeNotes(lines);
    if (merged.length >= 2) return merged;
  }
  return self.AINutMultiRecipe.mergeNotes(collectSectionLines(headingEl, true));
}

function extractIngredientSections() {
  const M = self.AINutMultiRecipe;
  if (!M) return [];
  const headings = Array.from(document.querySelectorAll('h1, h2, h3, h4'))
    .filter(h => !h.closest('nav, aside, header, footer, .box-quicklink, .table-of-contents, .toc'));
  const sections = [];
  let previous = null;
  for (const h of headings) {
    const text = (h.innerText || '').trim();
    if (!M.isIngredientHeading(text)) continue;
    // The dish: the last numbered heading ("1. ếch rang muối" or "1 Cá hồi sốt chanh bơ tỏi") between the previous block and this one.
    let title = null;
    for (const other of headings) {
      if (other === h) break;
      if (other.tagName === 'H1') continue;
      if (previous && !(previous.compareDocumentPosition(other) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
      title = M.numberedTitle(other.innerText || '') || title;
    }
    const lines = ingredientBlockLines(h);
    sections.push({
      lines: lines,
      title: title,
      headingText: text,
      servings: M.servingsFromText(text)
    });
    previous = h;
  }
  return sections;
}

// Master Extraction Function
function getAllPageRecipes() {
  // 1. Try JSON-LD
  const jsonLdRecipes = extractAllJsonLdRecipes();

  // 0. Several dishes on one page, each with its own ingredient block. Checked before trusting
  //    JSON-LD: some sites merge every method of the page into ONE Recipe.
  if (self.AINutMultiRecipe) {
    const split = self.AINutMultiRecipe.splitSections(jsonLdRecipes, extractIngredientSections(), cleanRecipeTitle());
    if (split.recipes) {
      detectedRecipesCache = split.recipes.map(r => Object.assign(r, { source_url: window.location.href, source: "ingredient-sections" }));
      return detectedRecipesCache;
    }
  }

  if (jsonLdRecipes.length > 0) {
    detectedRecipesCache = jsonLdRecipes;
    return jsonLdRecipes;
  }

  // 2. Try Multi-Section DOM
  const multiDomRecipes = extractMultiRecipesFromDom();
  if (multiDomRecipes.length > 0) {
    detectedRecipesCache = multiDomRecipes;
    return multiDomRecipes;
  }

  // 3. Try Single DOM
  const singleDom = extractSingleRecipeFromDom();
  if (singleDom && singleDom.raw_ingredients_text && singleDom.raw_ingredients_text.length > 0) {
    detectedRecipesCache = [singleDom];
    return detectedRecipesCache;
  }

  detectedRecipesCache = [];
  return [];
}

// In-Page Floating Assistant Widget (Smart Non-Intrusive UI)
function injectFloatingAssistantWidget(recipes) {
  if (document.getElementById("ai-nutrition-floating-widget")) return;
  if (!recipes || recipes.length === 0) return;

  const widget = document.createElement("div");
  widget.id = "ai-nutrition-floating-widget";
  widget.style.position = "fixed";
  widget.style.bottom = "24px";
  widget.style.right = "24px";
  widget.style.zIndex = "999999";
  widget.style.display = "flex";
  widget.style.alignItems = "center";
  widget.style.gap = "10px";
  widget.style.padding = "10px 16px";
  widget.style.backgroundColor = "rgba(17, 24, 39, 0.95)";
  widget.style.color = "#ffffff";
  widget.style.borderRadius = "30px";
  widget.style.boxShadow = "0 10px 25px -5px rgba(0, 0, 0, 0.5), 0 0 0 1px rgba(16, 185, 129, 0.4)";
  widget.style.cursor = "pointer";
  widget.style.backdropFilter = "blur(12px)";
  widget.style.fontFamily = "'Plus Jakarta Sans', system-ui, -apple-system, sans-serif";
  widget.style.fontSize = "13px";
  widget.style.transition = "all 0.3s ease";

  const countText = recipes.length > 1 ? `${recipes.length} món ăn` : "1 công thức";
  widget.innerHTML = `
    <span style="font-size: 20px;">🥗</span>
    <div>
      <div style="font-weight: 700; color: #10B981; line-height: 1.2;">AI Nutrition</div>
      <div style="font-size: 11px; color: #D1D5DB;">Phát hiện ${countText}</div>
    </div>
    <button id="ai-widget-close-btn" style="background: none; border: none; color: #9CA3AF; font-size: 16px; cursor: pointer; padding: 0 4px; margin-left: 6px;">✕</button>
  `;

  widget.addEventListener("mouseenter", () => {
    widget.style.transform = "translateY(-3px) scale(1.02)";
    widget.style.boxShadow = "0 15px 30px -5px rgba(16, 185, 129, 0.4), 0 0 0 1px rgba(16, 185, 129, 0.7)";
  });
  widget.addEventListener("mouseleave", () => {
    widget.style.transform = "translateY(0) scale(1)";
    widget.style.boxShadow = "0 10px 25px -5px rgba(0, 0, 0, 0.5), 0 0 0 1px rgba(16, 185, 129, 0.4)";
  });

  widget.addEventListener("click", (e) => {
    if (e.target.id === "ai-widget-close-btn") {
      widget.remove();
      return;
    }
    // Attempt to open side panel
    const hint = widget.querySelector("div div:last-child") || widget;
    function say(text) {
      const old = hint.textContent;
      hint.textContent = text;
      setTimeout(() => { hint.textContent = old; }, 3500);
    }
    try {
      chrome.runtime.sendMessage({ action: "OPEN_SIDE_PANEL" }, (res) => {
        // After the extension is reloaded, this page's script is orphaned: tell the person what to do.
        if (chrome.runtime.lastError) { say("Tải lại trang (F5) để dùng"); return; }
        if (res && res.success === false) say("Không mở được Side Panel");
      });
    } catch (err) {
      say("Tải lại trang (F5) để dùng");
    }
  });

  document.body.appendChild(widget);
}

// Initial Auto-Scan on Page Load
function runAutoScan() {
  const recipes = getAllPageRecipes();
  if (recipes.length > 0) {
    injectFloatingAssistantWidget(recipes);
    try {
      chrome.runtime.sendMessage({ action: "UPDATE_RECIPE_BADGE", count: recipes.length });
    } catch (e) {
      // Context invalidated or extension reloading
    }
  }
}

// Run scan when ready
if (document.readyState === "complete" || document.readyState === "interactive") {
  setTimeout(runAutoScan, 800);
} else {
  window.addEventListener("DOMContentLoaded", () => setTimeout(runAutoScan, 800));
}

// Listen for messages from Extension Popup or Side Panel
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === "EXTRACT_RECIPES") {
    const recipes = getAllPageRecipes();
    sendResponse({
      success: true,
      count: recipes.length,
      is_multi: recipes.length > 1,
      recipes: recipes,
      data: recipes[activeRecipeIndex] || recipes[0] || null
    });
  } else if (request.action === "EXTRACT_RECIPE") {
    const recipes = getAllPageRecipes();
    const current = recipes[activeRecipeIndex] || recipes[0] || {
      name: cleanRecipeTitle(),
      source_url: window.location.href,
      servings: 1,
      raw_ingredients_text: [],
      source: "not-found"
    };
    sendResponse({ success: true, data: current });
  } else if (request.action === "HIGHLIGHT_INGREDIENTS") {
    const result = window.AINutHighlight
      ? window.AINutHighlight.highlight(request.items)
      : { matched: 0, total: 0 };
    sendResponse({ success: true, ...result });
  } else if (request.action === "CLEAR_HIGHLIGHTS") {
    if (window.AINutHighlight) window.AINutHighlight.clear();
    sendResponse({ success: true });
  } else if (request.action === "SELECT_RECIPE_INDEX") {
    const idx = parseInt(request.index, 10);
    if (!isNaN(idx) && detectedRecipesCache[idx]) {
      activeRecipeIndex = idx;
      sendResponse({ success: true, data: detectedRecipesCache[idx] });
    } else {
      sendResponse({ success: false, message: "Index out of bounds" });
    }
  }
  return true;
});
