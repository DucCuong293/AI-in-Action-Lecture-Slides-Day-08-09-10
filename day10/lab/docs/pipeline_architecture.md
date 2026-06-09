# Kiến trúc pipeline — Lab Day 10

**Nhóm:** AI in Action Team  
**Cập nhật:** 2026-06-09  
**Version:** 1.0

---

## 1. Sơ đồ luồng

Dưới đây là sơ đồ luồng dữ liệu của hệ thống ETL & Data Observability phục vụ CS + IT Helpdesk:

```mermaid
graph TD
    RawCSV[policy_export_dirty.csv] -->|1. Ingest| IngestLayer[Ingestion Layer]
    IngestLayer -->|Gán run_id| TransformLayer[Transform Layer]
    
    TransformLayer -->|2. Clean & Normalize| CleaningRules[transform/cleaning_rules.py]
    CleaningRules -->|Bản lỗi| Quarantine[artifacts/quarantine/quarantine_*.csv]
    CleaningRules -->|Bản sạch| CleanedCSV[artifacts/cleaned/cleaned_*.csv]
    
    CleanedCSV -->|3. Validate| ExpectationSuite[quality/expectations.py]
    ExpectationSuite -->|Halt? Yes| HALT[Pipeline HALT & Alert]
    ExpectationSuite -->|Halt? No / Pass| EmbedLayer[Embedding Layer]
    
    EmbedLayer -->|4. Embed & Prune| ChromaDB[(ChromaDB: day10_kb)]
    EmbedLayer -->|5. Write Metadata| Manifest[artifacts/manifests/manifest_*.json]
    
    Manifest -->|6. Freshness Check| Freshness[monitoring/freshness_check.py]
    ChromaDB -->|7. Serve Retrieval| Day09[Day 09 Multi-Agent Retrieval]
    
    subgraph Observability Metrics
        Freshness -->|Measure Age| FreshnessSLA[SLA Freshness Hours]
        ExpectationSuite -->|Run ID & Logs| RunLogs[artifacts/logs/run_*.log]
    end
```

---

## 2. Ranh giới trách nhiệm

| Thành phần | Input | Output | Owner nhóm |
|------------|-------|--------|--------------|
| **Ingest** | `data/raw/policy_export_dirty.csv` | List of raw dicts, `run_id` | Dương Đức Cường |
| **Transform** | Raw dicts, `data_contract.yaml` | `cleaned_*.csv`, `quarantine_*.csv` | Đinh Hoàng Nam |
| **Quality** | Cleaned list | `results` (List of ExpectationResult), `halt` flag | Đinh Hoàng Nam |
| **Embed** | `cleaned_*.csv` | Vector index upserted, `embed_prune_removed` log | Bùi Hoàng Sơn |
| **Monitor** | `manifest_*.json` | Freshness status (PASS/WARN/FAIL), alert payload | Ngô Minh Khánh |

---

## 3. Idempotency & rerun

Hệ thống của chúng tôi đạt tính **idempotency** tuyệt đối khi chạy lại (rerun) nhờ hai cơ chế:
1. **Stable Chunk ID (`_stable_chunk_id`):** ID của mỗi chunk được tạo bằng mã băm SHA256 dựa trên: `doc_id | chunk_text | seq`. Nghĩa là nếu nội dung chunk không đổi và thứ tự doc ổn định, `chunk_id` sẽ luôn trùng khớp giữa các lần chạy.
2. **Chroma DB Upsert:** Sử dụng phương thức `col.upsert(ids=ids, ...)` thay vì `col.add(...)`. Khi chạy lại cùng một bộ dữ liệu, ChromaDB sẽ ghi đè (update) thay vì chèn mới (insert), ngăn chặn việc nhân đôi (duplicate) vector.
3. **Index Pruning (Xóa mồi cũ):** Trước khi upsert, pipeline so sánh tập ID hiện tại với tập ID cũ trong database. Mọi ID cũ không còn nằm trong tập cleaned của run hiện tại sẽ bị xóa hoàn toàn khỏi database (`col.delete(ids=drop)`), đảm bảo cơ sở dữ liệu luôn phản ánh chính xác trạng thái sạch (snapshot publish).

---

## 4. Liên hệ Day 09

Pipeline này đóng vai trò cung cấp và làm mới cơ sở dữ liệu tri thức (Corpus) cho bộ máy Retrieval của Agent ở Day 09.
- Ở Day 09, chúng ta truy xuất dữ liệu thô trực tiếp từ tài liệu tĩnh.
- Ở Day 10, dữ liệu trước khi được đưa vào ChromaDB đã được làm sạch triệt để (deduplicate, sửa lỗi chính tả chính sách, lọc phiên bản cũ).
- Nhờ vậy, Agent ở Day 09 sẽ không bị lấy nhầm các chunk chính sách hoàn tiền 14 ngày cũ nát hoặc quy tắc 10 ngày nghỉ phép cũ, giúp nâng độ chính xác của Agent lên mức tối đa mà không cần sửa code prompt.

---

## 5. Rủi ro đã biết

1. **Sai lệch múi giờ (Timezone skew):** Trường `exported_at` ở raw DB có thể không đồng bộ timezone với hệ thống chạy pipeline, dẫn đến Freshness Check bị lệch hoặc báo FAIL giả.
2. **Drift Schema:** Nếu hệ thống CRM hoặc HR upstream thay đổi tên cột (ví dụ `chunk_text` đổi thành `text`), Ingest layer sẽ bị crash nếu không có cơ chế schema evolution hoặc validate contract ở đầu vào.
3. **Dung lượng Vector DB:** Thao tác xóa `col.delete` trong ChromaDB đôi khi không giải phóng dung lượng đĩa cứng lập tức, cần bảo trì định kỳ hút bụi (vacuum/compaction).
