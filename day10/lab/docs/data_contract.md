# Data contract — Lab Day 10

Tài liệu này đặc tả hợp đồng dữ liệu cho hệ thống tri thức (Knowledge Base) hỗ trợ CS + IT Helpdesk.

---

## 1. Nguồn dữ liệu (source map)

| Nguồn | Phương thức ingest | Failure mode chính | Metric / alert |
|-------|-------------------|-------------------|----------------|
| **CS Refund Database** | CSV Batch Export / API | Trùng lặp chunk text, ngày hiệu lực sai định dạng, chứa chính sách 14 ngày cũ. | Số record bẩn > 5% → Alert Slack; Lỗi định dạng ngày → Quarantine. |
| **HR Leave System** | CSV Export | Xung đột phiên bản (dữ liệu cũ 10 ngày phép so với 12 ngày phép năm 2026). | effective_date < cutoff_date (2026-01-01) → Quarantine. |
| **IT Security SOPs** | PDF / Text files | File PDF bị mã hóa lỗi font chữ, mất nét, hoặc sai tên file. | OCR confidence < 80% → Warning; Tên doc_id không khớp allowlist → Quarantine. |

---

## 2. Schema cleaned

Dưới đây là các trường dữ liệu sạch được cam kết đầu ra sau khi đi qua pipeline Transform:

| Cột | Kiểu | Bắt buộc | Ghi chú / Ràng buộc |
|-----|------|----------|---------|
| `chunk_id` | string | Có | Khóa chính duy nhất, tạo từ SHA256 để đảm bảo idempotency. |
| `doc_id` | string | Có | Phải thuộc Allowlist: `policy_refund_v4`, `sla_p1_2026`, `it_helpdesk_faq`, `hr_leave_policy`. |
| `chunk_text` | string | Có | Độ dài tối thiểu 8 ký tự. Không chứa control characters / BOM, email chuẩn hóa thường. |
| `effective_date` | date | Có | Phải chuẩn hóa sang định dạng ISO `YYYY-MM-DD`. |
| `exported_at` | datetime | Có | Ngày giờ xuất file từ DB nguồn để đo freshness SLA. |

---

## 3. Quy tắc quarantine vs drop

Để tránh làm mất mát vết dữ liệu (lineage), chúng tôi áp dụng quy tắc phân tầng xử lý dữ liệu lỗi như sau:

- **Quarantine (Cô lập):** 
  - Mọi bản ghi vi phạm định dạng ngày, doc_id lạ, hoặc bản chính sách cũ (stale HR policy) sẽ được đưa vào thư mục cô lập `artifacts/quarantine/` dưới dạng file CSV kèm cột lý do lỗi `reason` và bản gốc của effective_date (`effective_date_raw`).
  - Dữ liệu trong quarantine sẽ được lưu giữ trong 30 ngày để quản trị viên / SME kiểm tra và phê duyệt sửa lỗi thủ công, sau đó nạp lại.
- **Drop (Hủy bỏ):**
  - Chỉ áp dụng đối với các bản ghi bị trùng lặp hoàn toàn nội dung chunk (`duplicate_chunk_text`) để tránh làm loãng vector store và lãng phí tài nguyên LLM. Dòng đầu tiên được giữ lại, các dòng sau bị loại bỏ và ghi log.
  - Các bản ghi rỗng hoàn toàn trường nội dung hoặc không có khóa doc_id cũng sẽ bị loại bỏ.

---

## 4. Phiên bản & canonical

- **Chính sách hoàn tiền (Refund Policy):** Source of truth chính thức là tài liệu phiên bản v4 (`policy_refund_v4`). Cửa sổ hoàn tiền chuẩn là **7 ngày làm việc**. Mọi chunk chứa phiên bản v3 cũ (14 ngày làm việc) đều bị coi là lỗi và được tự động sửa đổi hoặc loại bỏ.
- **Chính sách nghỉ phép (HR Leave Policy):** Áp dụng phiên bản 2026 (`hr_leave_policy`) hiệu lực từ **2026-01-01**. Mọi văn bản cũ của năm 2025 (quy định 10 ngày phép năm) đều bị loại vào quarantine.
- **Cấu hình Cutoff Date:** Ngày hiệu lực tối thiểu của chính sách HR được cấu hình động trong `contracts/data_contract.yaml` (`hr_leave_min_effective_date: "2026-01-01"`), giúp dễ dàng cập nhật định kỳ khi chuyển đổi năm tài chính mà không cần sửa đổi mã nguồn.
