# Báo cáo đánh giá tự động

Chạy lúc 2026-11-11T21:11:43. Tạo bởi `evaluation/run_all.py`.

| Tiêu chí | Mục tiêu | Kết quả | Đánh giá |
|---|---|---|---|
| Test backend đạt 100% | 100% | 380/380 | đạt |
| Test extension đạt 100% | 100% | 133/133 | đạt |
| Tỷ lệ bóc công thức | >= 85 | 100.0 | đạt |
| Sai số calo trung bình (MAPE, %) | <= 15 | 21.4 | KHÔNG đạt |
| Thời gian phân tích p95 (s) | <= 3 | 0.166 | đạt |

### HTML đã lưu → backend (eval_analysis.py)

```
mode                         deterministic
pages                        29
extract_success              29
extract_success_pct          100.0
ingredient_recognition_pct   98.2
kcal_pages_with_reference    20
kcal_mape_pct                21.4
kcal_median_error_pct        13.1
kcal_within_20pct            13
latency_mean_s               0.098
latency_p50_s                0.081
latency_p95_s                0.166
calls                        87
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
name_ok_pct                  100.0
servings_ok_pct              96.4
widget_injected_pct          100.0
ingredient_recognition_pct   98.2
kcal_pages_with_reference    20
kcal_mape_pct                21.4
kcal_median_error_pct        13.1
kcal_within_20pct            13
scan_p50_s                   0.005
scan_p95_s                   0.552
analyze_p50_s                0.022
analyze_p95_s                0.049
```

Không tự đo được: test thủ công trong Chrome (`extension/tests/TEST_CASES.md`) và thời gian ghi nhật ký với người thật (`evaluation/user_timing/`).
