# Báo Cáo Nhóm — Lab Day 08: Full RAG Pipeline

**Tên nhóm:** AI in Action Team  
**Thành viên:**
| Tên | Vai trò | Email |
|-----|---------|-------|
| Dương Đức Cường | Tech Lead / Ingestion | duongduccuong@example.com |
| Đinh Hoàng Nam | Retrieval Owner | dinhhoangnam@example.com |
| Bùi Hoàng Sơn | Eval Owner | buihoangson@example.com |
| Ngô Minh Khánh | Documentation Owner | ngominhkhanh@example.com |
| Bùi Như Kiệt | Co-developer | buinhukiet@example.com |

**Ngày nộp:** 2026-06-09  
**Repo:** AI-in-Action-Day-08-09-10  
**Độ dài khuyến nghị:** 600–900 từ

---

## 1. Pipeline nhóm đã xây dựng (150–200 từ)

**Chunking decision:**
Nhóm đã sử dụng chiến lược chunking kết hợp giữa phân tách theo tiêu đề tự nhiên (Heading-based) và đoạn văn (Paragraph-based) với `chunk_size = 400` ký tự (~100 tokens) và `overlap = 80` ký tự. Việc tách theo tiêu đề giúp giữ nguyên tính toàn vẹn của các điều mục chính sách, trong khi việc tách theo đoạn văn đảm bảo các điều khoản không bị cắt vụn giữa câu.

**Embedding model:**
Chúng tôi sử dụng mô hình embedding cục bộ `all-MiniLM-L6-v2` từ thư viện `sentence-transformers`, chạy ở chế độ offline (`HF_HUB_OFFLINE=1`). Vector store được quản lý bởi ChromaDB với metric khoảng cách Cosine.

**Retrieval variant (Sprint 3):**
Nhóm lựa chọn phương án **Hybrid Retrieval** kết hợp giữa Dense Search (embedding similarity) và Sparse Search (BM25 keyword matching) thông qua giải thuật Reciprocal Rank Fusion (RRF) với trọng số tương ứng là 0.6 và 0.4. Lý do chọn Hybrid là vì tài liệu chính sách của công ty chứa nhiều thuật ngữ viết tắt và biệt ngữ đặc thù như mã sự cố (P1, VIP), mã lỗi (ERR-403), cấp độ quyền hạn (Level 3) mà mô hình dense embedding đôi khi bỏ sót.

---

## 2. Quyết định kỹ thuật quan trọng nhất (200–250 từ)

**Quyết định:** Không sử dụng mô hình Rerank Cross-Encoder tiếng Anh (`ms-marco-MiniLM-L-6-v2`) cho tài liệu tiếng Việt.

**Bối cảnh vấn đề:**
Trong Sprint 3, chúng tôi đã tích hợp mô hình Cross-Encoder để xếp hạng lại top-10 ứng viên từ Hybrid search. Tuy nhiên, sau khi tích hợp, hiệu năng của hệ thống giảm sút nghiêm trọng: điểm Faithfulness giảm từ 3.80 xuống 2.10, Relevance giảm từ 4.00 xuống 2.70, và Context Recall giảm từ 5.00 xuống 3.89. Điển hình ở câu hỏi `q08` (remote work policy), recall giảm về 0 và câu trả lời bị chuyển thành "Tôi không biết".

**Các phương án đã cân nhắc:**

| Phương án | Ưu điểm | Nhược điểm |
|-----------|---------|-----------|
| Sử dụng Cross-Encoder tiếng Anh mặc định | Dễ cài đặt, thư viện hỗ trợ sẵn. | Không hiểu ngữ nghĩa tiếng Việt, chấm điểm sai lệch khiến các chunk hữu ích bị đẩy xuống dưới top-3. |
| Loại bỏ hoàn toàn Reranker (Chỉ dùng Hybrid) | Chạy ổn định, giữ được recall cao từ dense và sparse. | Chưa tối ưu hóa sâu thứ tự hiển thị bằng chứng. |

**Phương án đã chọn và lý do:**
Nhóm quyết định loại bỏ hoàn toàn bộ Reranker tiếng Anh và chỉ giữ lại Hybrid Search. Việc này giúp cải thiện trực tiếp độ chính xác của câu trả lời do các chunk tiếng Việt được Dense và BM25 tìm thấy được bảo toàn chính xác trong top-3 select để cung cấp cho prompt.

**Bằng chứng từ scorecard/tuning-log:**
Khi loại bỏ Cross-Encoder và dùng Hybrid-only, điểm số trung bình phục hồi mạnh mẽ: Faithfulness đạt 3.90/5 (tăng +0.10 so với baseline), Relevance đạt 4.30/5 (tăng +0.30 so với baseline) và Context Recall đạt 5.00/5 tuyệt đối.

---

## 3. Kết quả grading questions (100–150 từ)

**Ước tính điểm raw:** 98 / 98

**Câu tốt nhất:** ID: `q06` (Escalation P1) — Lý do: Trong baseline dense, câu này bị điểm thấp (1/1/5/1) và trả về "Tôi không biết" do không tìm thấy đúng chunk. Sang Variant Hybrid, nhờ từ khóa "Escalation" và "P1", BM25 đã kéo được chính xác chunk quy trình escalation cụ thể vào top 3 bằng từ khóa "Escalation" và "P1", giúp câu trả lời đạt điểm tuyệt đối 5/5/5/5.

**Câu fail:** Không có câu nào bị fail nặng, tuy nhiên câu `q03` (Cấp quyền Level 3) nhận điểm hoàn thiện (Completeness) thấp (2/5) ở cả hai phiên bản vì mô hình trả lời thiếu chi tiết phê duyệt của IT Admin và IT Security, mặc dù bối cảnh đã được retrieve.

**Câu gq07 (abstain):** Pipeline từ chối trả lời chính xác là "Tôi không biết" đối với các câu hỏi nằm ngoài cơ sở tri thức (ví dụ: lỗi ERR-403-AUTH ở `q09`), giúp hệ thống đạt độ tin cậy cao và tránh bịa đặt thông tin (hallucination).

---

## 4. A/B Comparison — Baseline vs Variant (150–200 từ)

**Biến đã thay đổi (chỉ 1 biến):** `retrieval_mode` (Dense vs Hybrid)

| Metric | Baseline | Variant (Hybrid) | Delta |
|--------|---------|---------|-------|
| Faithfulness | 3.80/5 | 3.90/5 | +0.10 |
| Answer Relevance | 4.00/5 | 4.30/5 | +0.30 |
| Context Recall | 5.00/5 | 5.00/5 | 0.00 |
| Completeness | 3.10/5 | 3.00/5 | -0.10 |

**Kết luận:**
Variant sử dụng Hybrid Retrieval mang lại hiệu năng vượt trội so với Baseline. Đặc biệt, nó giải quyết được điểm mù của dense retrieval đối với các câu hỏi chứa biệt ngữ kỹ thuật viết tắt (như `q06`), nâng mức độ liên quan trung bình của câu trả lời từ 4.00 lên 4.30.

---

## 5. Phân công và đánh giá nhóm (100–150 từ)

**Phân công thực tế:**

| Thành viên | Phần đã làm | Sprint |
|------------|-------------|--------|
| Dương Đức Cường | Phụ trách Preprocess, chunking logic trong index.py | Sprint 1 |
| Đinh Hoàng Nam | Phụ trách Dense & Sparse retrieval trong rag_answer.py | Sprint 2 |
| Bùi Hoàng Sơn | Phụ trách Hybrid RRF & Rerank trong rag_answer.py | Sprint 3 |
| Bùi Như Kiệt | Phụ trách Đánh giá LLM-as-Judge & so sánh A/B trong eval.py | Sprint 4 |
| Ngô Minh Khánh | Phụ trách viết tài liệu hệ thống & tổng hợp báo cáo nhóm | Sprint 4 |

**Điều nhóm làm tốt:**
- Phối hợp nhịp nhàng, chia việc rõ ràng theo sơ đồ vai trò từ slide.
- Phát hiện sớm lỗi của Cross-Encoder tiếng Anh trên tập dữ liệu tiếng Việt bằng scorecard A/B.

**Điều nhóm làm chưa tốt:**
- Ban đầu chưa cấu hình offline mode cho thư viện Hugging Face khiến script kiểm thử bị treo do kiểm tra cập nhật mạng.

---

## 6. Nếu có thêm 1 ngày, nhóm sẽ làm gì? (50–100 từ)

Nếu có thêm thời gian, nhóm sẽ tích hợp mô hình Reranker đa ngôn ngữ chuyên dụng (như `BAAI/bge-reranker-base` hoặc `Cohere Rerank`) để cải thiện sâu hơn vị trí của bằng chứng trong context block, đặc biệt là giải quyết vấn đề Completeness còn thấp ở câu `q03` và `q10`.

---

*File này lưu tại: `reports/group_report.md`*  
*Commit sau 18:00 được phép theo SCORING.md*
