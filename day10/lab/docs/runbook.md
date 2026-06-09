# Runbook — Lab Day 10 (incident tối giản)

Tài liệu hướng dẫn xử lý sự cố chất lượng dữ liệu và cảnh báo SLA dành cho kỹ sư vận hành (On-call Engineer).

---

## 1. Symptom (Triệu chứng)

- **Agent trả lời thông tin stale:** Người dùng hoặc kiểm thử viên phát hiện Agent trả lời sai nghiệp vụ (Ví dụ: Trả lời cửa sổ hoàn tiền là "14 ngày" thay vì "7 ngày", hoặc số ngày nghỉ phép năm của nhân viên dưới 3 năm là "10 ngày" thay vì "12 ngày").
- **Hệ thống bị treo hoặc lỗi khởi chạy:** Pipeline Ingestion bị treo khi tải mô hình hoặc báo lỗi kết nối mạng.

---

## 2. Detection (Phát hiện)

Sự cố được phát hiện tự động thông qua các kênh giám sát sau:
1. **Freshness SLA Alert:** Log thông báo `freshness_check=FAIL` (Ví dụ: `age_hours` vượt quá hạn mức `sla_hours=24.0`).
2. **Expectation Halt Alert:** Log pipeline thông báo `PIPELINE_HALT: expectation suite failed (halt)` và exit code khác 0.
3. **Retrieval Evaluation Regression:** Kết quả chạy định kỳ `eval_retrieval.py` trả về `hits_forbidden=yes` hoặc `contains_expected=no`.

---

## 3. Diagnosis (Chẩn đoán)

Khi nhận được cảnh báo, kỹ sư on-call thực hiện 3 bước chẩn đoán sau:

| Bước | Việc làm | Kết quả mong đợi / Phân tích |
|------|----------|------------------|
| **1** | Kiểm tra file manifest gần nhất `artifacts/manifests/manifest_*.json` | Kiểm tra trường `latest_exported_at` để xem dữ liệu nguồn xuất khi nào. Kiểm tra xem cờ `no_refund_fix` hay `skipped_validate` có bị vô tình bật hay không. |
| **2** | Mở thư mục cô lập `artifacts/quarantine/quarantine_*.csv` | Xem các dòng bị cô lập và lý do tại cột `reason` (ví dụ: `stale_hr_policy_effective_date`, `unknown_doc_id`, `invalid_effective_date_format`). Xác định nguồn gây lỗi. |
| **3** | Chạy đánh giá retrieval `python eval_retrieval.py --out artifacts/eval/before_after_eval.csv` | Kiểm tra xem file CSV kết quả có cột `hits_forbidden` nào ghi nhận `yes` hay không để xác định câu hỏi bị ảnh hưởng. |

---

## 4. Mitigation (Khắc phục)

1. **Rerun Pipeline chuẩn:** Nếu lỗi do chạy nhầm cờ hoặc mất gói dữ liệu tạm thời, tiến hành chạy lại pipeline sạch:
   ```bash
   python etl_pipeline.py run --run-id clean-manual-fix
   ```
2. **Rollback Vector Store (Nếu cần):** Nếu dữ liệu xấu đã lỡ embed lên production, chạy lại pipeline chuẩn với file raw backup sạch để cơ chế `prune_removed` tự động quét sạch các vector id rác.
3. **Cập nhật Date Cutoff:** Nếu chính sách HR thay đổi nhưng bị quarantine oan, hãy mở `contracts/data_contract.yaml` và cập nhật `hr_leave_min_effective_date` cho phù hợp rồi rerun pipeline.
4. **Treo banner bảo trì:** Nếu không thể khắc phục ngay dưới 15 phút, tạm thời bật banner "Hệ thống đang bảo trì dữ liệu" trên giao diện của Agent để giảm thiểu rủi ro pháp lý.

---

## 5. Prevention (Phòng ngừa)

1. **Tự động hóa Quality Gate:** Đảm bảo bước Validate trong CI/CD không bị bỏ qua (`--skip-validate` chỉ được dùng để debug).
2. **Chế độ Offline cưỡng chế:** Luôn khai báo `HF_HUB_OFFLINE=1` và `TRANSFORMERS_OFFLINE=1` trong file `.env` của môi trường deploy để tránh việc SentenceTransformers tự động kiểm tra mạng làm treo luồng.
3. **Đăng ký Alert Slack:** Tích hợp alert webhook vào `#incident-alerts` theo đúng khai báo trong Data Contract để nhận tin nhắn cảnh báo tức thời khi Ingest thất bại.
