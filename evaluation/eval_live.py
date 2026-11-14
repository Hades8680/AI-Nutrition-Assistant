"""Đánh giá EXTENSION trên TRANG THẬT.

Script này:
  1. Mở Chromium có nạp extension (thư mục ../extension) bằng --load-extension.
  2. Truy cập từng URL thật trong data/reference.json trên Internet.
  3. Bảo content script của extension tự quét trang (message EXTRACT_RECIPES, giống
     lúc bấm nút trên popup) và đo: có nhận ra công thức không, tên món, số khẩu
     phần, số dòng nguyên liệu, widget nổi có được chèn vào trang không, thời gian quét.
  4. So kết quả với "đáp án" lấy từ Schema.org của chính trang (data/reference.json).
  5. Lượt thứ hai: gỡ toàn bộ Schema.org (JSON-LD) khỏi DOM trước khi extension quét, để
     đo nhánh đọc thẳng DOM, độc lập với "đáp án".

Không dùng backend, không gọi AI.

Chỉ số: tỷ lệ tải được trang, tỷ lệ extension nhận ra công thức, tỷ lệ bóc đủ nguyên
liệu (tổng >= 90% so với đáp án, có tên), tên đúng, khẩu phần đúng, widget được chèn,
thời gian quét p50 / p95, độ ổn định (3 lần quét cho cùng kết quả), số lỗi JavaScript phát
sinh từ extension, và tỷ lệ nhận ra / bóc đủ khi không có Schema.org.

Cần: pip install -r evaluation/requirements-eval.txt
      playwright install chromium     (chỉ cần lần đầu)
Chạy: python evaluation/eval_live.py [--ids bbc-01,toh-01] [--headed] [--delay 2]
Kết quả: evaluation/results/live_extension.csv và live_extension.json
(Chrome bản chính thức từ v137 không còn nhận --load-extension, nên dùng Chromium của Playwright.)
"""
import argparse
import csv
import json
import re
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXT = HERE.parent / "extension"
DATA = HERE / "data"
RESULTS = HERE / "results"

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


def percentile(values, p):
    if not values:
        return None
    s = sorted(values)
    k = (len(s) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def norm(s):
    return re.sub(r"[^a-z0-9à-ỹ ]", "", (s or "").lower()).strip()


def name_matches(got, ref):
    a, b = norm(got), norm(ref)
    return bool(a and b and (a in b or b in a or len(set(a.split()) & set(b.split())) >= max(1, len(b.split()) // 2)))


# Gỡ Schema.org ngay trong trình duyệt (không can thiệp vào mạng: một số trang như Simply Recipes
# trả về trang chặn bot khi HTML bị tải lại ngoài trình duyệt). Chạy trước script của trang và gỡ
# lại mỗi khi có thẻ JSON-LD mới xuất hiện, nên extension buộc phải đọc từ DOM.
STRIP_LD_JS = """
(() => {
  const strip = () => document.querySelectorAll('script[type="application/ld+json"]').forEach(s => s.remove());
  strip();
  new MutationObserver(strip).observe(document, {childList: true, subtree: true});
})();
"""


def scan_live(ctx, sw, ref, wait_s):
    """Mở URL thật, trả về dict kết quả quét của extension."""
    out = {"load_ok": False}
    page = ctx.new_page()
    ext_errors = []

    def on_console(msg):
        if msg.type == "error" and (msg.location or {}).get("url", "").startswith("chrome-extension://"):
            ext_errors.append(msg.text[:120])
    page.on("console", on_console)
    page.on("pageerror", lambda e: ext_errors.append(str(e)[:120]) if "chrome-extension://" in str(getattr(e, "stack", "") or "") else None)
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
        # Độ ổn định: quét thêm 2 lần, kết quả (tên + từng dòng nguyên liệu) phải y hệt lần đầu.
        sig = lambda r: json.dumps([(x.get("name"), x.get("servings"), x.get("raw_ingredients_text"))
                                    for x in ((r or {}).get("recipes") or [])], ensure_ascii=False, sort_keys=True)
        if res and res.get("count"):
            out["stable"] = all(sig(sw.evaluate(SCAN_JS, page.url)) == sig(res) for _ in range(2))
        out["widget_injected"] = page.evaluate(
            "() => !!document.getElementById('ai-nutrition-floating-widget')")
        out["extension_errors"] = len(ext_errors)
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
    args = ap.parse_args()

    from playwright.sync_api import sync_playwright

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
        # Lượt 2: gỡ Schema.org, extension buộc phải đọc từ DOM
        ctx.add_init_script(STRIP_LD_JS)  # áp dụng cho các trang mở từ đây về sau
        dom_scans = {}
        for ref in refs:
            info, res = scan_live(ctx, sw, ref, args.wait)
            dom_scans[ref["id"]] = (info, res)
            print(f"{ref['id']:8} [không Schema.org] recipes={(res or {}).get('count')}")
            time.sleep(args.delay)
        ctx.close()

    # Giai đoạn 2: chấm kết quả quét so với đáp án
    rows = []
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
        rows.append(row)

    # Gắn kết quả lượt DOM-only vào từng dòng
    for row, ref in zip(rows, refs):
        _, dres = dom_scans[ref["id"]]
        drecipes = (dres or {}).get("recipes") or []
        dtotal = sum(len(r.get("raw_ingredients_text") or []) for r in drecipes)
        exp = ref.get("expected_ingredients")
        row["dom_detected"] = bool(drecipes)
        row["dom_ingredients_total"] = dtotal
        row["dom_extract_ok"] = bool(drecipes) and all(r.get("name") for r in drecipes) and (exp is None or dtotal >= 0.9 * exp)
        row["dom_source"] = (dres or {}).get("data", {}) and dres["data"].get("source")

    n = len(rows)
    scan_t = [r["scan_s"] for r in rows if r.get("scan_s") is not None and r.get("extension_detected")]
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
        "stable_pct": pct(sum(1 for r in rows if r.get("stable")), sum(1 for r in rows if "stable" in r)),
        "extension_error_pages": sum(1 for r in rows if r.get("extension_errors")),
        "extension_errors_total": sum(r.get("extension_errors", 0) for r in rows),
        "dom_only_detected_pct": pct(sum(1 for r in rows if r["dom_detected"]), n),
        "dom_only_extract_success_pct": pct(sum(1 for r in rows if r["dom_extract_ok"]), n),
        "scan_p50_s": round(percentile(scan_t, 50), 3) if scan_t else None,
        "scan_p95_s": round(percentile(scan_t, 95), 3) if scan_t else None,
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
