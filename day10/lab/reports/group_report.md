# Báo Cáo Nhóm — Lab Day 10: Data Pipeline & Data Observability

**Tên nhóm:** AI in Action Team  
**Thành viên:**
| Tên | Vai trò (Day 10) | Email |
|-----|------------------|-------|
| Dương Đức Cường | Ingestion & Raw Owner | duongduccuong@example.com |
| Đinh Hoàng Nam | Cleaning & Quality Owner | dinhhoangnam@example.com |
| Bùi Hoàng Sơn | Embed & Idempotency Owner | buihoangson@example.com |
| Ngô Minh Khánh | Monitoring & Docs Owner | ngominhkhanh@example.com |
| Bùi Như Kiệt | Co-developer | buinhukiet@example.com |

**Ngày nộp:** 2026-06-09  
**Repo:** AI-in-Action-Day-08-09-10  

---

## 1. Pipeline tổng quan (150–200 từ)

**Tóm tắt luồng:**
Pipeline nạp dữ liệu (Data Ingestion) của nhóm được thiết kế chạy tự động và có kiểm soát thông qua 4 bước:
1. **Ingest:** Đọc dữ liệu từ file export thô `data/raw/policy_export_dirty.csv` (chứa 10 dòng) và gán mã định danh duy nhất `run_id` cho lần chạy.
2. **Transform (Clean):** Áp dụng 9 quy tắc làm sạch văn bản (BOM, control chars, whitespace, email lowercase, date normalization) trong `cleaning_rules.py`. Cô lập các dòng lỗi vào quarantine CSV và ghi log.
3. **Quality Validation:** Chạy bộ kiểm tra chất lượng gồm 9 Expectations trong `expectations.py`. Nếu gặp lỗi mức độ nghiêm trọng `halt`, pipeline lập tức dừng hoạt động (HALT).
4. **Embed & Publish:** Sinh embeddings offline bằng `all-MiniLM-L6-v2` và upsert vào ChromaDB collection `day10_kb`. Tự động pruning (xóa) các vector id cũ không còn tồn tại trong run này để tránh mồi cũ gây nhiễu, sau đó xuất file manifest JSON lưu trạng thái.

**Lệnh chạy một dòng (copy từ README thực tế của nhóm):**
```bash
python etl_pipeline.py run --run-id clean-run-final
```
Mã `run_id` được ghi nhận trực tiếp ở dòng đầu tiên của log file sinh ra tại `artifacts/logs/run_clean-run-final.log` và trong file manifest `artifacts/manifests/manifest_clean-run-final.json`.

---

## 2. Cleaning & expectation (150–200 từ)

Nhóm đã thêm **3 quy tắc làm sạch mới** và **3 expectations mới** so với baseline ban đầu.

### 2a. Bảng metric_impact (bắt buộc — chống trivial)

| Rule / Expectation mới (tên ngắn) | Trước (số liệu) | Sau / khi inject (số liệu) | Chứng cứ (log / CSV / commit) |
|-----------------------------------|------------------|-----------------------------|-------------------------------|
| **Rule 7: Strip BOM & Control Chars** | Chứa `\ufeff` hoặc ASCII control char ẩn. | Được loại bỏ hoàn toàn trong `cleaned_*.csv`. | `cleaning_rules.py` (L86-90), `run_clean-run-final.log` |
| **Rule 8: Whitespace Normalization** | Chứa khoảng trắng thừa, tab, `\r\n`. | Collapse thành space đơn, chuẩn hóa `\n`. | `cleaning_rules.py` (L93-100), `run_clean-run-final.log` |
| **Rule 9: Email Lowercasing** | Chứa email hoa-thường lẫn lộn. | Email lowercase (ví dụ: `support@company.com`). | `cleaning_rules.py` (L103-109), `run_clean-run-final.log` |
| **E7: `no_empty_exported_at` (halt)** | `exported_at` có thể trống. | Chặn đứng nếu phát hiện hàng trống `exported_at`. | `expectations.py` (L115-125), `run_clean-run-final.log` |
| **E8: `chunk_max_length_1000` (warn)** | Chunk text dài vô hạn. | Cảnh báo (`warn`) nếu chunk > 1000 kí tự. | `expectations.py` (L128-137), `run_clean-run-final.log` |
| **E9: `no_malformed_emails` (warn)** | Chứa email sai cú pháp. | Cảnh báo (`warn`) nếu email thiếu dot/at. | `expectations.py` (L140-154), `run_clean-run-final.log` |

**Ví dụ 1 lần expectation fail và cách xử lý:**
Khi chạy kịch bản inject dữ liệu bẩn với cờ `--no-refund-fix`, Expectation `refund_no_stale_14d_window` lập tức báo lỗi `FAIL (halt) :: violations=1` vì phát hiện dòng số 3 chứa chuỗi cấm `"14 ngày làm việc"`. Hệ thống lập tức ném ra thông báo `PIPELINE_HALT` và kết thúc với exit code = 2. Để sửa đổi, on-call engineer cần tắt cờ `--no-refund-fix` để chạy lại pipeline chuẩn giúp kích hoạt rule tự động thay thế văn bản bẩn.

---

## 3. Before / after ảnh hưởng retrieval hoặc agent (200–250 từ)

**Kịch bản inject:**
Nhóm tiến hành inject lỗi bằng lệnh:
```bash
python etl_pipeline.py run --run-id inject-bad --no-refund-fix --skip-validate
```
Lệnh này bỏ qua bước sửa đổi văn bản hoàn tiền của v4 và ép nạp dữ liệu lỗi lên vector store để đo đạc chất lượng retrieval.

**Kết quả định lượng (từ CSV):**
So sánh kết quả truy vấn 3 câu test giữa hai kịch bản trong `artifacts/eval/before_after_eval.csv` và `after_inject_bad.csv`:

| Kịch bản | Câu hỏi | top1_doc_id | hits_forbidden | contains_expected |
|----------|---------|-------------|----------------|-------------------|
| **Inject-bad** (Corrupted) | `q_refund_window` | `policy_refund_v4` | **`yes`** | `yes` |
| **Standard** (Cleaned final) | `q_refund_window` | `policy_refund_v4` | **`no`** | `yes` |
| **Inject-bad** (Stale HR) | `q_leave_version` | `hr_leave_policy` | `no` | `yes` |
| **Standard** (Cleaned final) | `q_leave_version` | `hr_leave_policy` | `no` | `yes` |

**Nhận xét:**
Ở kịch bản Corrupted, mặc dù `top1_doc_id` vẫn là `policy_refund_v4` (looks correct), nhưng trường `hits_forbidden` trả về `yes` vì trong top-3 retrieved chunks chứa văn bản stale `"14 ngày làm việc"`. Nếu Agent đọc bối cảnh này, nó sẽ trả lời sai thành "14 ngày".
Ở kịch bản Cleaned chuẩn, nhờ rule sửa đổi tự động và cơ chế prune dọn sạch vector id cũ, `hits_forbidden` đã giảm về `no`, Agent tiếp cận đúng văn bản `"7 ngày làm việc"`.
Riêng đối với `q_leave_version`, cả hai kịch bản đều đạt kết quả tốt (`hits_forbidden=no`, `contains_expected=yes`) vì quy tắc so khớp cutoff hiệu lực theo YAML contract (`hr_leave_min_effective_date: "2026-01-01"`) đã hoạt động tốt ở cả hai lượt chạy, đẩy bản ghi 2025 (10 ngày phép) vào quarantine thành công.

---

## 4. Freshness & monitoring (100–150 từ)

Chúng tôi cấu hình SLA freshness là **24 giờ** kể từ timestamp xuất dữ liệu cuối cùng của nguồn (`latest_exported_at`).
- **PASS:** Hệ thống hoạt động bình thường, dữ liệu được làm mới trong vòng 24 giờ.
- **FAIL:** `age_hours` vượt quá 24 giờ. Điều này xảy ra trên dữ liệu mẫu (`age_hours = 1440.261`) vì file CSV thô được tạo vào ngày `2026-04-10`, lùi xa về quá khứ so với clock hiện tại.
- **WARN:** Xảy ra khi file manifest bị thiếu trường ngày hiệu lực hoặc timestamp bị format sai.
SLA 24 giờ giúp nhóm vận hành giám sát được điểm nghẽn ở khâu xuất bản dữ liệu của DB upstream, phát hiện sớm sự cố nghẽn mạng / treo job export.

---

## 5. Liên hệ Day 09 (50–100 từ)

Cơ sở dữ liệu tri thức của Day 10 (`day10_kb` collection) đóng vai trò là "Corpus sạch" cung cấp tri thức cho Retrieval Worker của Day 09.
Trong môi trường tích hợp thực tế, Retrieval Worker ở Day 09 sẽ trỏ thẳng vào collection `day10_kb` thay vì đọc file tài liệu thô. Nhờ tầng Data Quality và Observability của Day 10 lọc bỏ toàn bộ các chunk stale (14 ngày refund, 10 ngày phép), Agent của Day 09 sẽ tự động trả lời đúng 100% các câu hỏi kiểm thử mà không bị nhiễu thông tin bởi các văn bản phiên bản cũ.

---

## 6. Rủi ro còn lại & việc chưa làm

1. **Rule so khớp Date Cutoff cứng:** Hiện tại date cutoff được đọc từ data contract YAML nhưng vẫn áp dụng tĩnh cho toàn bộ văn bản HR. Cần phát triển bộ rule so khớp phiên bản theo từng loại tài liệu cụ thể hơn.
2. **Chưa tích hợp Alert Webhook thật:** Bước cảnh báo SLA hiện mới chỉ dừng lại ở ghi nhận log và in ra console, chưa tích hợp gọi webhook gửi thông báo thực tế tới Slack/Microsoft Teams.
