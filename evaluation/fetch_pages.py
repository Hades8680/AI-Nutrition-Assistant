"""Bước 1: tải trang công thức và lập bảng giá trị tham chiếu.

- Tải HTML của từng URL trong data/recipe_urls.json vào data/pages/<id>.html
  (đã có thì bỏ qua, thêm --refresh để tải lại).
- Đọc Schema.org Recipe (JSON-LD) có sẵn trên trang làm "đáp án":
  tên món, số nguyên liệu, số khẩu phần, calo/khẩu phần do trang công bố.
- Ghi data/reference.json. Trang nào không có JSON-LD thì các trường để null;
  có thể điền tay (expected_ingredients, ref_calories) rồi chạy lại bước 2.

Chạy:  python evaluation/fetch_pages.py
"""
import argparse
import io
import json
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
PAGES = DATA / "pages"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120 Safari/537.36")


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "vi,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", errors="replace")


def _recipes_in(node):
    if isinstance(node, list):
        for x in node:
            yield from _recipes_in(x)
    elif isinstance(node, dict):
        t = node.get("@type")
        if t == "Recipe" or (isinstance(t, list) and "Recipe" in t):
            yield node
        for key in ("@graph", "mainEntity", "itemListElement", "item"):
            if key in node:
                yield from _recipes_in(node[key])


def _number(value):
    m = re.search(r"\d+(?:[.,]\d+)?", str(value or ""))
    return float(m.group().replace(",", ".")) if m else None


def reference_from_html(html: str) -> dict:
    blocks = re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', html, re.S | re.I)
    for raw in blocks:
        try:
            data = json.loads(raw.strip())
        except Exception:
            continue
        for recipe in _recipes_in(data):
            ingredients = [i for i in recipe.get("recipeIngredient", []) if str(i).strip()]
            yield_raw = recipe.get("recipeYield")
            if isinstance(yield_raw, list) and yield_raw:
                yield_raw = yield_raw[0]
            nutrition = recipe.get("nutrition") or {}
            return {
                "has_jsonld": True,
                "ref_name": recipe.get("name"),
                "expected_ingredients": len(ingredients),
                "ref_servings": _number(yield_raw),
                "ref_calories": _number(nutrition.get("calories")),
                "ref_protein": _number(nutrition.get("proteinContent")),
                "ref_carbs": _number(nutrition.get("carbohydrateContent")),
                "ref_fat": _number(nutrition.get("fatContent")),
            }
    return {"has_jsonld": False, "ref_name": None, "expected_ingredients": None,
            "ref_servings": None, "ref_calories": None,
            "ref_protein": None, "ref_carbs": None, "ref_fat": None}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="tải lại cả trang đã có")
    args = ap.parse_args()

    PAGES.mkdir(parents=True, exist_ok=True)
    urls = json.loads((DATA / "recipe_urls.json").read_text(encoding="utf-8"))
    old = {}
    ref_path = DATA / "reference.json"
    if ref_path.exists():
        old = {r["id"]: r for r in json.loads(ref_path.read_text(encoding="utf-8"))}

    out = []
    for item in urls:
        path = PAGES / f"{item['id']}.html"
        status = "cached"
        if args.refresh or not path.exists():
            try:
                path.write_text(fetch(item["url"]), encoding="utf-8")
                status = "downloaded"
            except Exception as e:  # noqa: BLE001
                status = f"error: {e}"
        row = {**item, "fetch_status": status}
        if path.exists():
            row.update(reference_from_html(path.read_text(encoding="utf-8")))
        # Giữ giá trị đã điền tay ở lần trước nếu trang không có JSON-LD
        prev = old.get(item["id"], {})
        for k in ("expected_ingredients", "ref_calories", "ref_name"):
            if row.get(k) is None and prev.get(k) is not None:
                row[k] = prev[k]
        out.append(row)
        print(f"{item['id']:8} {status:12} jsonld={row.get('has_jsonld')} "
              f"ingr={row.get('expected_ingredients')} kcal={row.get('ref_calories')}")

    ref_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nĐã ghi {ref_path}")


if __name__ == "__main__":
    sys.exit(main())
