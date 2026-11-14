# Báo cáo đánh giá tự động

Chạy lúc 2026-11-14T18:57:12. Tạo bởi `evaluation/run_all.py`.

| Tiêu chí | Mục tiêu | Kết quả | Đánh giá |
|---|---|---|---|
| Test extension đạt 100% | 100% | 143/143 | đạt |
| Extension nhận ra công thức trên trang thật (%) | >= 85 | 100.0 | đạt |
| Bóc đủ tên + nguyên liệu trên trang thật (%) | >= 85 | 100.0 | đạt |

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
kcal_pages_with_reference    0
kcal_within_20pct            0
scan_p50_s                   0.006
scan_p95_s                   0.175
```

Không tự đo được: test thủ công trong Chrome (`extension/tests/TEST_CASES.md`) và thời gian ghi nhật ký với người thật (`evaluation/user_timing/`).
