# Quality report — Lab Day 10 (nhóm)

**run_id:** `clean-run-final`  
**Ngày:** 2026-06-09  

---

## 1. Tóm tắt số liệu

Dưới đây là bảng so sánh số liệu giữa hai kịch bản chạy pipeline:
1. **Trước (Corrupted / Injected):** Chạy pipeline với tham số `--no-refund-fix --skip-validate` (Injected bad data).
2. **Sau (Cleaned / Standard):** Chạy pipeline chuẩn `clean-run-final` (Đã sửa lỗi và validate).

| Chỉ số | Trước (Corrupted Run: `inject-bad`) | Sau (Cleaned Run: `clean-run-final`) | Ghi chú |
|--------|-------|-----|---------|
| `raw_records` | 10 | 10 | Đọc từ `policy_export_dirty.csv`. |
| `cleaned_records` | 6 | 6 | Số lượng record được nạp vào DB sau lọc. |
| `quarantine_records` | 4 | 4 | Cô lập 1 unknown_doc_id, 1 missing_date, 1 empty_text, 1 stale_hr_policy (2025). |
| **Expectation halt?** | **Yes** (FAIL: `refund_no_stale_14d_window`) | **No** (All expectations PASSED) | Bản corrupted bị Halt ở quality gate nhưng được skip để embed thử nghiệm. |

---

## 2. Before / after retrieval (bắt buộc)

### Câu hỏi then chốt: refund window (`q_refund_window`)
*“Khách hàng có bao nhiêu ngày để yêu cầu hoàn tiền kể từ khi xác nhận đơn?”*

- **Trước (Corrupted Run):**
  - `top1_doc_id`: `policy_refund_v4`
  - `top1_preview`: `"Yêu cầu hoàn tiền được chấp nhận trong vòng 14 ngày làm việc kể từ xác nhận đơn..."`
  - `contains_expected`: `yes` (tìm thấy "ngày làm việc")
  - `hits_forbidden`: **`yes`** (chứa từ khóa cấm `"14 ngày làm việc"`)
- **Sau (Cleaned Run):**
  - `top1_doc_id`: `policy_refund_v4`
  - `top1_preview`: `"Yêu cầu được gửi trong vòng 7 ngày làm việc kể từ thời điểm xác nhận đơn hàng."`
  - `contains_expected`: `yes` (tìm thấy "7 ngày làm việc")
  - `hits_forbidden`: **`no`** (không chứa từ khóa cấm, đã sửa stale data thành công)

---

### Merit: versioning HR — `q_leave_version`
*“Theo chính sách nghỉ phép hiện hành (2026), nhân viên dưới 3 năm kinh nghiệm được bao nhiêu ngày phép năm?”*

- **Trước (Nếu tắt rule check date cutoff / để lọt bản 2025):**
  - `top1_doc_id`: `hr_leave_policy` (bản 2025)
  - `top1_preview`: `"Nhân viên dưới 3 năm kinh nghiệm được 10 ngày phép năm (bản HR 2025)."`
  - `contains_expected`: `no` (không thấy 12 ngày)
  - `hits_forbidden`: **`yes`** (chứa từ khóa cấm `"10 ngày phép năm"`)
  - `top1_doc_expected`: `no` (vì lấy trúng bản stale 2025)
- **Sau (Cleaned Run - Áp dụng Cutoff từ Contract):**
  - `top1_doc_id`: `hr_leave_policy` (bản 2026)
  - `top1_preview`: `"Nhân viên dưới 3 năm kinh nghiệm được 12 ngày phép năm theo chính sách 2026."`
  - `contains_expected`: `yes` (chứa `"12 ngày"`)
  - `hits_forbidden`: **`no`**
  - `top1_doc_expected`: `yes`

---

## 3. Freshness & monitor

- **Kết quả freshness_check:** **`FAIL`**
- **Chi tiết check:**
  ```json
  {
    "latest_exported_at": "2026-04-10T08:00:00",
    "age_hours": 1440.261,
    "sla_hours": 24.0,
    "reason": "freshness_sla_exceeded"
  }
  ```
- **Giải thích SLA:** Chúng tôi cấu hình SLA freshness tối đa là **24 giờ** kể từ lần xuất dữ liệu nguồn cuối cùng (`latest_exported_at`). Do file raw mẫu `policy_export_dirty.csv` có thời điểm xuất cố định là ngày `2026-04-10` (lùi sâu về quá khứ so với thời điểm chạy thực tế vào tháng 6 năm 2026), nên kiểm tra báo cáo FAIL là hoàn toàn chính xác. Trong môi trường production, on-call sẽ nhận được cảnh báo Slack để kiểm tra xem tiến trình export tự động phía DB nguồn có bị treo hay không.

---

## 4. Corruption inject (Sprint 3)

Để kiểm chứng tính hiệu quả của tầng Data Observability, nhóm đã cố ý thực hiện hành vi "phá hoại" dữ liệu (inject corruption):
1. **Cơ chế phá hoại:** Truyền cờ `--no-refund-fix` để tắt rule sửa đổi văn bản hoàn tiền. Việc này làm giữ nguyên dòng chữ bẩn `"chấp nhận trong vòng 14 ngày làm việc"` của bản ghi số 3 trong file raw.
2. **Cách phát hiện:**
   - Ở tầng Quality Validation, Expectation suite phát hiện ngay lập tức lỗi nghiêm trọng tại quy tắc `refund_no_stale_14d_window` và ném ra trạng thái `FAIL` với severity là `halt`. Hệ thống sẽ chặn đứng quá trình nạp (HALT) để bảo vệ database.
   - Khi cưỡng bức nạp dữ liệu lỗi bằng cờ `--skip-validate`, ở tầng Retrieval, kịch bản test `eval_retrieval.py` lập tức ghi nhận `hits_forbidden=yes` ở câu hỏi `q_refund_window`, chỉ ra Agent đang tiếp cận nguồn tri thức sai lệch.

---

## 5. Hạn chế & việc chưa làm

1. **Chưa tự động cô lập hoàn toàn email lỗi:** Hiện tại expectation `no_malformed_emails` mới dừng lại ở mức đưa ra cảnh báo (`warn`) trên log chứ chưa đẩy các record chứa email lỗi vào quarantine.
2. **Chưa đo đạc freshness ở 2 boundary:** Hiện freshness mới chỉ đo ở điểm publish dựa vào manifest, chưa đo trực tiếp thời gian đọc record đầu tiên của Ingest layer để tính toán latency chi tiết của riêng pipeline.
