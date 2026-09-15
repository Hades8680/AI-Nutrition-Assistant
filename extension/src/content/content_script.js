// Comprehensive Recipe Extractor for Vietnamese & International Websites
// Supports: JSON-LD, Microdata, Semantic DOM, Heading Siblings, and Text Heuristics

function cleanRecipeTitle() {
  let title = document.querySelector('h1')?.innerText?.trim() || document.title;
  // Remove site name suffixes (e.g., "- Hướng Nghiệp Á Âu", "| Bách Hóa XANH", "- Cookpad")
  title = title.split(/\s*[-–|•]\s*/)[0].trim();
  return title || "Công thức món ăn";
}

function extractJsonLdRecipe() {
  const scripts = document.querySelectorAll('script[type="application/ld+json"]');
  for (const script of scripts) {
    try {
      const data = JSON.parse(script.textContent);
      let candidate = null;
      if (data["@type"] === "Recipe" || (Array.isArray(data["@type"]) && data["@type"].includes("Recipe"))) {
        candidate = data;
      } else if (data["@graph"]) {
        candidate = data["@graph"].find(item => item["@type"] === "Recipe" || (Array.isArray(item["@type"]) && item["@type"].includes("Recipe")));
      } else if (Array.isArray(data)) {
        candidate = data.find(item => item["@type"] === "Recipe" || (Array.isArray(item["@type"]) && item["@type"].includes("Recipe")));
      }

      if (candidate) {
        let servings = 1;
        if (candidate.recipeYield) {
          const match = String(candidate.recipeYield).match(/\d+/);
          if (match) servings = parseInt(match[0], 10);
        }

        let instructions = [];
        if (candidate.recipeInstructions) {
          if (Array.isArray(candidate.recipeInstructions)) {
            instructions = candidate.recipeInstructions.map(i => typeof i === 'string' ? i : (i.text || ''));
          } else if (typeof candidate.recipeInstructions === 'string') {
            instructions = [candidate.recipeInstructions];
          }
        }

        const ingredients = Array.isArray(candidate.recipeIngredient) ? candidate.recipeIngredient : (candidate.ingredients || []);
        if (ingredients.length > 0) {
          return {
            name: candidate.name || cleanRecipeTitle(),
            source_url: window.location.href,
            servings: servings,
            raw_ingredients_text: ingredients,
            instructions: instructions,
            source: "json-ld"
          };
        }
      }
    } catch (e) {
      console.warn("[Nutrition Assistant] Error parsing JSON-LD script:", e);
    }
  }
  return null;
}

function extractDomRecipe() {
  const title = cleanRecipeTitle();
  const ingredients = [];

  // 1. Direct Schema itemprop search
  const itempropEls = document.querySelectorAll('[itemprop="recipeIngredient"], [itemprop="ingredients"]');
  if (itempropEls.length > 0) {
    itempropEls.forEach(el => {
      const text = el.innerText?.trim();
      if (text && text.length > 1 && text.length < 250) {
        ingredients.push(text);
      }
    });
    if (ingredients.length > 0) {
      return { name: title, source_url: window.location.href, servings: 1, raw_ingredients_text: ingredients, instructions: [], source: "microdata" };
    }
  }

  // 2. Platform specific / Class based selectors
  const specificSelectors = [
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
        const text = el.innerText?.trim();
        if (text && text.length >= 2 && text.length <= 200 && !text.includes('\n\n')) {
          candidateList.push(text);
        }
      });
      // Check if items look like food ingredients
      if (candidateList.some(isLikelyIngredient)) {
        return { name: title, source_url: window.location.href, servings: 1, raw_ingredients_text: candidateList, instructions: [], source: "dom-selectors" };
      }
    }
  }

  // 3. Smart Vietnamese Heading Navigation (e.g. Hướng Nghiệp Á Âu, Bếp Gia Đình, Eva, etc.)
  const headings = document.querySelectorAll('h1, h2, h3, h4, h5, h6, strong, b, p.heading, span.heading');
  const ingredientRegex = /(nguyên\s*liệu|thành\s*phần|chuẩn\s*bị\s*nguyên\s*liệu|cần\s*chuẩn\s*bị)/i;
  const stopHeadingRegex = /(cách\s*làm|hướng\s*dẫn|các\s*bước|thực\s*hiện|bước\s*\d|lưu\s*ý|thưởng\s*thức|yêu\s*cầu)/i;

  for (const h of headings) {
    const hText = h.innerText?.trim() || "";
    if (ingredientRegex.test(hText) && !stopHeadingRegex.test(hText)) {
      // Look at immediate siblings or parent siblings
      let sibling = h.nextElementSibling;
      let depth = 0;
      while (sibling && depth < 20) {
        depth++;
        const sibText = sibling.innerText?.trim() || "";
        
        // Stop if we hit the next major section (e.g. "Cách làm")
        if (sibling.matches && sibling.matches('h1, h2, h3, h4, h5, h6') && stopHeadingRegex.test(sibText)) {
          break;
        }

        // If it's a list (ul/ol)
        if (sibling.tagName === 'UL' || sibling.tagName === 'OL') {
          const listItems = sibling.querySelectorAll('li');
          listItems.forEach(li => {
            const txt = li.innerText?.trim();
            if (txt && txt.length > 1 && txt.length < 200) {
              ingredients.push(txt);
            }
          });
          if (ingredients.length > 0) break;
        } else if (sibling.tagName === 'P' || sibling.tagName === 'DIV') {
          // Paragraph listing individual ingredients
          const lines = sibText.split('\n').map(l => l.trim()).filter(Boolean);
          for (const line of lines) {
            if (stopHeadingRegex.test(line)) break;
            if (line.length > 2 && line.length < 180 && (isLikelyIngredient(line) || line.startsWith('-') || line.startsWith('+') || line.startsWith('•'))) {
              ingredients.push(line.replace(/^[-+•*]\s*/, ''));
            }
          }
        }
        sibling = sibling.nextElementSibling;
      }

      if (ingredients.length > 0) {
        return { name: title, source_url: window.location.href, servings: 1, raw_ingredients_text: ingredients, instructions: [], source: "heading-sibling-scan" };
      }
    }
  }

  // 4. Heuristic Paragraph / Line Scanning in Article Content
  const articleContent = document.querySelector('article, .post-content, .entry-content, .detail-content, .content-detail, main') || document.body;
  if (articleContent) {
    const allParagraphs = articleContent.querySelectorAll('p, li');
    const matched = [];
    allParagraphs.forEach(p => {
      const text = p.innerText?.trim() || "";
      if (text.length > 2 && text.length < 150 && isLikelyIngredient(text)) {
        matched.push(text);
      }
    });
    if (matched.length >= 2) {
      return { name: title, source_url: window.location.href, servings: 1, raw_ingredients_text: matched, instructions: [], source: "content-scan" };
    }
  }

  return {
    name: title,
    source_url: window.location.href,
    servings: 1,
    raw_ingredients_text: ingredients,
    instructions: [],
    source: "dom-fallback"
  };
}

function isLikelyIngredient(text) {
  if (!text || typeof text !== 'string') return false;
  const lower = text.toLowerCase();
  
  // Exclude instructions / generic tips
  if (lower.includes('bước ') || lower.includes('đun sôi') || lower.includes('phi thơm') || lower.includes('trộn đều')) {
    return false;
  }

  // Vietnamese unit / quantity patterns
  const unitPatterns = /\b(\d+|một|hai|ba|nửa|ít|chút)\s*(g|gr|gram|kg|kilogram|ml|l|lit|lít|muỗng|thìa|tbsp|tsp|tép|củ|trái|quả|lát|miếng|bát|chén|gam|con|cây|nhánh|gói|hộp|lon|bó)\b/i;
  
  // Common Vietnamese food words
  const foodKeywords = /\b(thịt|bò|heo|lợn|gà|cá|tôm|trứng|sữa|bơ|dầu|muối|tiêu|đường|nước mắm|hành|tỏi|gừng|khoai tây|cà rốt|măng tây|rau|ớt|nấm|phô mai|mì|gạo|bún|bánh|lá thyme|lá thơm|rượu vang|sốt|tiêu đỏ|tiêu đen|nước cốt)\b/i;

  return unitPatterns.test(lower) || foodKeywords.test(lower);
}

function getPageRecipe() {
  const jsonLd = extractJsonLdRecipe();
  if (jsonLd && jsonLd.raw_ingredients_text.length > 0) {
    return jsonLd;
  }
  const domResult = extractDomRecipe();
  if (domResult && domResult.raw_ingredients_text && domResult.raw_ingredients_text.length > 0) {
    return domResult;
  }
  return {
    name: cleanRecipeTitle(),
    source_url: window.location.href,
    servings: 1,
    raw_ingredients_text: [],
    source: "not-found"
  };
}

// Listen for messages from Extension Popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === "EXTRACT_RECIPE") {
    const recipeData = getPageRecipe();
    sendResponse({ success: true, data: recipeData });
  }
  return true;
});
