# Bộ đo số liệu đánh giá

Các script tạo ra số liệu cho bảng "Các số đo" trong `../KHUNG_DANH_GIA_DU_AN.md`.
Tất cả chạy bằng Python của backend: `backend/.venv/Scripts/python.exe` (gọi tắt `python` bên dưới), đứng ở thư mục `AI-Nutrition-Assistant/`.

| File | Đo gì | Cần gì |
|---|---|---|
| `data/recipe_urls.json` | Danh sách 29 trang công thức thật (16 BBC Good Food, 3 Taste of Home, 1 Simply Recipes, 3 Love & Lemons, 5 Cookpad VN, 1 Điện Máy Xanh) | — |
| `fetch_pages.py` | Tải trang vào `data/pages/`, lấy "đáp án" từ Schema.org trên trang (tên, số nguyên liệu, calo/khẩu phần) → `data/reference.json` | Internet |
| `eval_analysis.py` | Gửi từng trang vào `POST /api/recipes/analyze` (chạy trong tiến trình, DB tạm, Macros giả lập) → tỷ lệ trích xuất, tỷ lệ nhận diện nguyên liệu, sai số calo, thời gian phản hồi | — (`--mode ai` cần khóa Gemini trong `backend/.env`) |
| `eval_live.py` | **Trang thật + extension thật**: nạp extension vào Chromium (Playwright), mở từng URL trên Internet, content script tự quét, rồi (nếu không `--extract-only`) đưa payload đó vào `POST /api/recipes/analyze` → tỷ lệ extension nhận ra công thức, tên/khẩu phần đúng, widget được chèn, thời gian quét, sai số calo | Internet, `pip install -r evaluation/requirements-eval.txt`, `playwright install chromium` |
| `run_all.py` / `chay_danh_gia.bat` | **Đánh giá extension bằng một lệnh**: `node --test` + `eval_live.py --extract-only` (29 trang thật) → `results/summary.json` + `results/BAO_CAO_TU_DONG.md`. Thêm `--with-backend` để đo cả pytest, `eval_analysis.py` và sai số calo. Tùy chọn khác: `--skip-live`, `--skip-tests`, `--fetch`, `--strict` | như các script bên dưới |
| `results/` | Kết quả CSV/JSON (`live_extension.*` và `live_extension_log.txt` là của `eval_live.py`). `analysis_deterministic.*` là kết quả sau khi sửa; các file `truoc_sua_*` là lần đo trước khi sửa (giữ lại để so sánh) | — |
| `user_timing/` | Hướng dẫn + mẫu CSV + script tổng hợp cho bài đo thời gian ghi món với người thật | Người thử, Chrome |

## Chạy

```bash
python evaluation/fetch_pages.py
```

```bash
python evaluation/eval_analysis.py
```

```bash
python evaluation/eval_analysis.py --mode ai --delay 5
```

- Không đụng DB thật: `eval_analysis.py` dùng SQLite tạm và bản giả lập Macros-Calculator từ `backend/tests/conftest.py`.
- Chế độ mặc định chặn mọi lời gọi LLM (service tự đọc khóa trong `backend/.env`, nên chỉ xóa biến môi trường là chưa đủ).
- `--mode ai` gọi Gemini thật cho các nguyên liệu bảng thực phẩm không tra được (từ bản sửa 09/11/2026 AI không còn tính toàn bộ món). Script ghi lại trang nào Gemini trả lời thật (`ai_used`) và thống kê riêng (`ai_only`), vì khi hết quota service tự rơi về heuristic.
- Thêm `--ids bbc-01,bbc-02` để chạy lại một vài trang, `--repeat 5` để đo thời gian nhiều lần.
- Thêm trang mới: thêm dòng vào `recipe_urls.json` rồi chạy lại `fetch_pages.py`. Trang không có Schema.org thì điền tay `expected_ingredients` / `ref_calories` trong `reference.json`.

## Lưu ý khi diễn giải
- "Đáp án" calo là số do chính trang web công bố, cũng chỉ là ước tính của họ.
- Cả 29 trang đều có Schema.org JSON-LD, nên tỷ lệ trích xuất ở đây đo phía backend trên trang có cấu trúc. Chưa đo phần content script trong trình duyệt và trang không có cấu trúc.
- `data/pages/` chứa HTML tải từ các trang web, chỉ để đo nội bộ, không đưa lên repo công khai.
