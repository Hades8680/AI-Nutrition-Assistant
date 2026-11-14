"""Đánh giá trên TRANG THẬT, bằng extension thật.

Khác với eval_analysis.py (đưa HTML đã lưu thẳng vào backend), script này:
  1. Mở Chromium có nạp extension (thư mục ../extension) bằng --load-extension.
  2. Truy cập từng URL thật trong data/reference.json trên Internet.
  3. Bảo content script của extension tự quét trang (message EXTRACT_RECIPES, giống
     lúc bấm nút trên popup) -> đo tên món, số khẩu phần, số dòng nguyên liệu,
     thời gian quét, widget nổi có được chèn vào trang không.
  4. Đưa đúng payload mà extension bóc được vào POST /api/recipes/analyze (backend
     chạy trong tiến trình, DB tạm, Macros giả lập, không dùng LLM) -> sai số calo
     so với số trang công bố, thời gian phân tích.

Chỉ số: tỷ lệ tải được trang, tỷ lệ extension nhận ra công thức, tỷ lệ bóc đủ
nguyên liệu (>= 90% so với đáp án), tên đúng, khẩu phần đúng, nhận diện nguyên liệu,
MAPE / trung vị / % món sai <= 20%, thời gian quét, thời gian phân tích.

Cần: pip install -r backend/requirements.txt playwright==1.53.0
      playwright install chromium     (chỉ cần lần đầu)
Chạy: python evaluation/eval_live.py [--ids bbc-01,toh-01] [--headed] [--delay 2]
Kết quả: evaluation/results/live_extension.csv và live_extension.json
(Chrome bản chính thức từ v137 không còn nhận --load-extension, nên dùng Chromium của Playwright.)
"""
import argparse
import csv
import json
import re
import statistics
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXT = HERE.parent / "extension"
DATA = HERE / "data"
RESULTS = HERE / "results"
sys.path.insert(0, str(HERE))

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36")

# Chạy trong service worker của extension: gửi message tới content script của tab.
SCAN_JS = """
async (url) => {
  const tabs = await chrome.tabs.query({});
  const tab = tabs.find(t => t.url && t.url.split('#')[0] === url.split('#')[0]) ||
              tabs.find(t => t.url && t.url.startsWith(url.split('?')[0]));
  if (!tab) return {error: 'no_tab'};
  return await new Promise(res => {
    chrome.tabs.sendMessage(tab.id, {action: 'EXTRACT_RECIPES'}, r => {
      if (chrome.runtime.lastError) res({error: chrome.runtime.lastError.message});
      else res(r || {error: 'empty_response'});
    });
  });
}
"""


def norm(s):
    return re.sub(r"[^a-z0-9à-ỹ ]", "", (s or "").lower()).strip()


def name_matches(got, ref):
    a, b = norm(got), norm(ref)
    return bool(a and b and (a in b or b in a or len(set(a.split()) & set(b.split())) >= max(1, len(b.split()) // 2)))


def scan_live(ctx, sw, ref, wait_s):
    """Mở URL thật, trả về dict kết quả quét của extension."""
    out = {"load_ok": False}
    page = ctx.new_page()
    try:
        t0 = time.perf_counter()
        resp = page.goto(ref["url"], wait_until="domcontentloaded", timeout=45000)
        out["http_status"] = resp.status if resp else None
        out["load_ok"] = bool(resp and resp.ok)
        out["load_s"] = round(time.perf_counter() - t0, 2)
        if not out["load_ok"]:
            return out, None
        try:
            page.wait_for_load_state("load", timeout=15000)
        except Exception:
            pass
        page.wait_for_timeout(int(wait_s * 1000))  # content script chạy ở document_idle + 0,8 s
        res = None
        t1 = time.perf_counter()
        for _ in range(3):  # trang dựng bằng JS có thể cần thêm thời gian
            res = sw.evaluate(SCAN_JS, page.url)
            if res and res.get("success") and res.get("count"):
                break
            page.wait_for_timeout(1500)
        out["scan_s"] = round(time.perf_counter() - t1, 3)
        out["widget_injected"] = page.evaluate(
            "() => !!document.getElementById('ai-nutrition-floating-widget')")
        return out, res
    except Exception as e:  # mạng lỗi, timeout, chặn bot...
        out["error"] = str(e)[:200]
        return out, None
    finally:
        page.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", default="")
    ap.add_argument("--headed", action="store_true", help="hiện cửa sổ trình duyệt")
    ap.add_argument("--delay", type=float, default=2.0, help="nghỉ giữa các trang (giây), tránh bị chặn")
    ap.add_argument("--wait", type=float, default=2.5, help="đợi content script sau khi tải (giây)")
    ap.add_argument("--extract-only", action="store_true",
                    help="chỉ đánh giá extension (nhận ra công thức, tên, khẩu phần, nguyên liệu, widget, "
                         "thời gian quét); không gọi backend nên không có chỉ số calo")
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright
    import eval_analysis as ea

    refs = json.loads((DATA / "reference.json").read_text(encoding="utf-8"))
    if args.ids:
        refs = [r for r in refs if r["id"] in set(args.ids.split(","))]

    # Giai đoạn 1: quét trang thật bằng extension
    scans = {}
    profile = tempfile.mkdtemp(prefix="nutrition_live_")
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            profile, headless=False, user_agent=UA, viewport={"width": 1280, "height": 900},
            args=[f"--disable-extensions-except={EXT}", f"--load-extension={EXT}"]
                 + ([] if args.headed else ["--headless=new"]))
        sw = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event("serviceworker", timeout=15000)
        print("Extension:", sw.url)
        for ref in refs:
            info, res = scan_live(ctx, sw, ref, args.wait)
            scans[ref["id"]] = (info, res)
            n = (res or {}).get("count")
            print(f"{ref['id']:8} load={info.get('http_status')} recipes={n} scan={info.get('scan_s')}s "
                  f"{info.get('error', '')[:60]}")
            time.sleep(args.delay)
        ctx.close()

    # Giai đoạn 2: đưa payload extension bóc được vào backend
    client, headers = (None, None) if args.extract_only else ea.setup_app("deterministic")
    rows, lat = [], []
    for ref in refs:
        info, res = scans[ref["id"]]
        row = {"id": ref["id"], "lang": ref["lang"], "url": ref["url"], **info}
        data = (res or {}).get("data")
        row["extension_detected"] = bool(data)
        row["recipes_on_page"] = (res or {}).get("count", 0)
        if not data:
            row["extract_ok"] = False
            rows.append(row)
            continue
        raw = data.get("raw_ingredients_text") or data.get("ingredients") or []
        exp = ref.get("expected_ingredients")
        # Một trang có thể chứa nhiều món (extension tách theo khối "Nguyên liệu"), trong khi
        # Schema.org của trang gộp tất cả vào 1 Recipe. Khi đó so TỔNG nguyên liệu của mọi món
        # tách ra với đáp án, và tên/khẩu phần đúng nếu có ÍT NHẤT một món khớp.
        recipes = (res or {}).get("recipes") or [data]
        total = sum(len(r.get("raw_ingredients_text") or r.get("ingredients") or []) for r in recipes)
        row.update({
            "name": " | ".join(str(r.get("name")) for r in recipes),
            "name_ok": any(name_matches(r.get("name"), ref.get("ref_name")) for r in recipes),
            "servings_ext": data.get("servings"),
            "ref_servings": ref.get("ref_servings"),
            "servings_ok": (any(r.get("servings") == ref.get("ref_servings") for r in recipes)
                            if ref.get("ref_servings") else None),
            "ingredients_ext": len(raw),
            "ingredients_total_on_page": total,
            "ingredients_expected": exp,
            "extract_ok": all(r.get("name") for r in recipes) and (exp is None or total >= 0.9 * exp),
            "extract_source": data.get("source"),
        })
        if args.extract_only:
            rows.append(row)
            continue
        t0 = time.perf_counter()
        r = client.post("/api/recipes/analyze", json={**data, "selected_serving": 1.0}, headers=headers)
        row["analyze_s"] = round(time.perf_counter() - t0, 3)
        lat.append(row["analyze_s"])
        row["analyze_status"] = r.status_code
        if r.status_code == 200:
            b = r.json()
            ings = b["nutrition"]["ingredients_detail"]
            row["ingredients_recognised"] = sum(1 for i in ings if (i.get("calories") or 0) > 0)
            row["ingredients_found"] = len(ings)
            row["kcal_per_serving"] = b["nutrition"]["per_serving"]["calories"]
            row["ref_kcal"] = ref.get("ref_calories")
            if ref.get("ref_calories"):
                row["kcal_error_pct"] = round(abs(row["kcal_per_serving"] - ref["ref_calories"]) / ref["ref_calories"] * 100, 1)
        rows.append(row)

    n = len(rows)
    errs = [r["kcal_error_pct"] for r in rows if "kcal_error_pct" in r]
    scan_t = [r["scan_s"] for r in rows if r.get("scan_s") is not None and r.get("extension_detected")]
    found = sum(r.get("ingredients_found", 0) for r in rows)
    rec = sum(r.get("ingredients_recognised", 0) for r in rows)
    sv = [r["servings_ok"] for r in rows if r.get("servings_ok") is not None]
    pct = lambda a, b: round(100 * a / b, 1) if b else None
    summary = {
        "pages": n,
        "page_loaded": sum(1 for r in rows if r.get("load_ok")),
        "page_loaded_pct": pct(sum(1 for r in rows if r.get("load_ok")), n),
        "extension_detected": sum(1 for r in rows if r["extension_detected"]),
        "extension_detected_pct": pct(sum(1 for r in rows if r["extension_detected"]), n),
        "extract_success": sum(1 for r in rows if r.get("extract_ok")),
        "extract_success_pct": pct(sum(1 for r in rows if r.get("extract_ok")), n),
        "name_ok_pct": pct(sum(1 for r in rows if r.get("name_ok")), sum(1 for r in rows if "name_ok" in r)),
        "servings_ok_pct": pct(sum(sv), len(sv)),
        "widget_injected_pct": pct(sum(1 for r in rows if r.get("widget_injected")), sum(1 for r in rows if r["extension_detected"])),
        "ingredient_recognition_pct": pct(rec, found),
        "kcal_pages_with_reference": len(errs),
        "kcal_mape_pct": round(statistics.mean(errs), 1) if errs else None,
        "kcal_median_error_pct": round(statistics.median(errs), 1) if errs else None,
        "kcal_within_20pct": sum(1 for e in errs if e <= 20),
        "scan_p50_s": round(ea.percentile(scan_t, 50), 3) if scan_t else None,
        "scan_p95_s": round(ea.percentile(scan_t, 95), 3) if scan_t else None,
        "analyze_p50_s": round(ea.percentile(lat, 50), 3) if lat else None,
        "analyze_p95_s": round(ea.percentile(lat, 95), 3) if lat else None,
    }
    RESULTS.mkdir(exist_ok=True)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with open(RESULTS / "live_extension.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    (RESULTS / "live_extension.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== TỔNG HỢP (trang thật + extension thật) ===")
    for k, v in summary.items():
        print(f"{k:28} {v}")


if __name__ == "__main__":
    main()
