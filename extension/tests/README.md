# Extension tests

## Unit tests (no browser)

```bash
node --test extension/tests/*.test.js
```

Covers `src/shared/dietary_rules.js`: the limits the profile chips enforce before
anything is sent to Macros Calculator, and the PATCH that contains only the lists
that changed.

## Browser checks

`highlight_fixture.html` is a page for `src/content/highlight.js`. Serve the
extension folder and open it:

```bash
cd extension && python -m http.server 8765
# http://localhost:8765/tests/highlight_fixture.html
```

In the console, `AINutHighlight.highlight([{ text: "200g tôm sú", severity: "CRITICAL", item: "tôm", reason: "..." }])`
should underline the ingredient (also when the page splits it across tags, as in
`#split`), leave the input, textarea, script, instructions paragraph and floating
widget alone, and `AINutHighlight.clear()` should give back byte-identical HTML.

`extract_fixture.html` reproduces the structure of a real article (numbered headings, an
"Nguyên liệu" list with units such as "củ", "quả", "1 ít" and a "Gia vị" line with no
quantity). In its console, `getAllPageRecipes()` must return one recipe, named after the
article, with all 8 ingredient lines.

`extract_fixture_wrapped.html` is the other shape seen in the wild: the heading sits in its own
box (`<div><h2>…</h2></div>`) and the ingredients are ONE `<p>` separated by `<br>`, after that box.
`getAllPageRecipes()` must return one recipe with 7 lines, including "Gia vị: xì dầu, …" which has
no quantity.

Pages with several recipes (`src/shared/multi_recipe.js`, unit-tested in `multi_recipe.test.js`):
`evaluation/data/pages/dmx-01.html` ("2 cách làm sa tế ớt") must give 2 recipes, "Sa tế ớt xào" (6 lines,
4 people) and "Ớt sa tế tôm" (14 lines, notes such as "(băm nhuyễn)" joined to their ingredient), even though
its JSON-LD lists all 20 lines as ONE Recipe. Every other saved page in `evaluation/data/pages` must still give
1 recipe from JSON-LD.

## Running the popup against real backends

The popup works as a plain web page, which is how it was checked: start Macros
Calculator on :8001 and this backend on :8000 with this origin allowed, serve the
extension folder as above, and open `http://localhost:8765/src/popup/popup.html`.

```bash
# Macros Calculator
CORS_ORIGINS=http://localhost:8765 uvicorn app.main:app --port 8001
# this backend
CORS_ORIGINS='["http://localhost:8765"]' uvicorn app.main:app --port 8000
```

Inside the real extension no CORS setting is needed: `host_permissions` in
`manifest.json` covers both services.

## Trung Tâm Dữ Liệu (options page)

Các module thuần, chạy bằng `node --test tests/*.test.js`:

| Tệp test | Kiểm tra |
|---|---|
| `data_client.test.js` | Cổng gọi API: token, thử lại chỉ cho GET, phân loại lỗi, 401 hết phiên vs sai mật khẩu |
| `local_cache.test.js` | Bản sao tạm chỉ đọc: phiên bản, ngân sách 2 MB, xóa cũ nhất trước |
| `undo_queue.test.js` | Hoàn tác 8 giây, flush khi đóng trang |
| `backup_format.test.js` | Dựng/kiểm tra tệp sao lưu không tin cậy, gộp dị ứng, CSV chia nhỏ |
| `confirm_dialog.test.js` | Từ xác nhận `XOA` (không phân biệt hoa thường/dấu) |

Phần giao diện (`src/options/options.js`) không có test tự động; được thử tay trên trình duyệt thường với hai backend chạy DB tạm (đăng nhập, từng tab, hoàn tác, khôi phục lặp lại, xóa AI, xóa tài khoản, ngoại tuyến).
Chưa thử trong Chrome thật: nạp thư mục `extension/` bằng "Load unpacked", bấm "🗂️ Dữ liệu" ở popup và đi qua các tab.
