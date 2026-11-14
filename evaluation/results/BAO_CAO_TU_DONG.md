# Báo cáo đánh giá extension (tự động)

Chạy lúc 2026-11-14T20:58:53. Tạo bởi `evaluation/run_all.py`.

| Tiêu chí | Mục tiêu | Kết quả | Đánh giá |
|---|---|---|---|
| Test extension đạt 100% | 100% | 146/146 | đạt |
| Extension nhận ra công thức trên trang thật (%) | >= 85 | 100.0 | đạt |
| Bóc đủ tên + nguyên liệu trên trang thật (%) | >= 85 | 100.0 | đạt |
| Ổn định: 3 lần quét cho cùng kết quả (%) | >= 100 | 100.0 | đạt |
| Lỗi JavaScript phát sinh từ extension (số lỗi) | <= 0 | 0 | đạt |
| Bóc đủ nguyên liệu khi gỡ Schema.org, chỉ đọc DOM (%) | >= 85 | 100.0 | đạt |

### Độ phủ của test đơn vị (chỉ các module trong src/shared)

```
coverage_line_pct            95.14
coverage_branch_pct          88.4
coverage_funcs_pct           84.21
```

### Trang thật + extension thật (eval_live.py)

```
pages                        29
page_loaded                  29
page_loaded_pct              100.0
extension_detected           29
extension_detected_pct       100.0
extract_success              29
extract_success_pct          100.0
name_ok_pct                  96.6
servings_ok_pct              96.4
widget_injected_pct          100.0
stable_pct                   100.0
extension_error_pages        0
extension_errors_total       0
dom_only_detected_pct        100.0
dom_only_extract_success_pct 100.0
scan_p50_s                   0.005
scan_p95_s                   0.141
```

Không tự đo được: test thủ công trong Chrome (`extension/tests/TEST_CASES.md`) và thời gian ghi nhật ký với người thật (`evaluation/user_timing/`).
