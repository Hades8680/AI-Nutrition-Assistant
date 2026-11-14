# Bộ đánh giá extension

Các script tạo ra số liệu đánh giá cho extension (xem `../BAO_CAO_TIEU_CHI_DANH_GIA.md` và `../KHUNG_DANH_GIA_DU_AN.md`).
Chạy từ thư mục `AI-Nutrition-Assistant/`. Cài một lần:

```bash
pip install -r evaluation/requirements-eval.txt
```

```bash
playwright install chromium
```

| File | Làm gì |
|---|---|
| `run_all.py` / `chay_danh_gia.bat` | **Chạy tất cả bằng một lệnh**: `node --test` (test đơn vị extension) + `eval_live.py` (29 trang thật) → `results/summary.json` + `results/BAO_CAO_TU_DONG.md`. Tùy chọn: `--skip-live`, `--skip-tests`, `--fetch`, `--strict` |
| `eval_live.py` | Nạp extension vào Chromium (Playwright), mở từng URL thật trên Internet, content script tự quét; đo nhận ra công thức, bóc đủ nguyên liệu, tên, khẩu phần, widget, thời gian quét |
| `fetch_pages.py` | Tải 29 trang vào `data/pages/` và lấy "đáp án" từ Schema.org của trang → `data/reference.json` (cần Internet) |
| `data/recipe_urls.json` | 29 URL: 16 BBC Good Food, 3 Taste of Home, 1 Simply Recipes, 3 Love & Lemons, 5 Cookpad VN, 1 Điện Máy Xanh |
| `results/` | Kết quả CSV/JSON của `eval_live.py`, `summary.json`, `BAO_CAO_TU_DONG.md` |
| `user_timing/` | Hướng dẫn + mẫu CSV + script tổng hợp cho bài đo thời gian ghi món với người thật |
| `HUONG_DAN_DEMO.md` | Các bước demo cho giảng viên |

## Chạy

```bash
python evaluation/run_all.py
```

```bash
python evaluation/eval_live.py --headed --ids bbc-01,toh-01
```

- `--ids` chạy lại một vài trang, `--headed` hiện cửa sổ trình duyệt, `--delay` nghỉ giữa các trang.
- Thêm trang mới: thêm dòng vào `recipe_urls.json` rồi chạy lại `fetch_pages.py`. Trang không có Schema.org thì điền tay `expected_ingredients` / `ref_name` / `ref_servings` trong `reference.json`.
- Bước nào hỏng thì báo cáo ghi "chưa đo", không lấy lại số của lần chạy trước.

## Lưu ý khi diễn giải
- "Đáp án" lấy từ Schema.org của chính trang, mà extension cũng đọc Schema.org ở nhánh `json-ld`. Vì vậy chỉ số bóc nguyên liệu trên các trang này không độc lập hoàn toàn. Để bù, `eval_live.py` chạy thêm một lượt gỡ toàn bộ Schema.org khỏi trang (chỉ số `dom_only_*`), buộc extension đọc từ DOM.
- Độ phủ test trong `run_all.py` chỉ tính các module `extension/src/shared`, không gồm `content_script.js` và `popup.js`.
- Một trang có thể chứa nhiều món: extension tách ra, còn Schema.org gộp thành một. Bộ đo cộng tổng nguyên liệu của các món tách ra rồi so với đáp án.
- `data/pages/` chứa HTML tải từ các trang web, chỉ để đo nội bộ, không đưa lên repo công khai.
