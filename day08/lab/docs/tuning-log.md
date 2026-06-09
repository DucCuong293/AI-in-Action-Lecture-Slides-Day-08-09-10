# Tuning Log — RAG Pipeline (Day 08 Lab)

> Template: Ghi lại mỗi thay đổi và kết quả quan sát được.
> A/B Rule: Chỉ đổi MỘT biến mỗi lần.

---

## Baseline (Sprint 2)

**Ngày:** 2026-06-09  
**Config:**
```
retrieval_mode = "dense"
chunk_size = 400 characters
overlap = 80 characters
top_k_search = 10
top_k_select = 3
use_rerank = False
llm_model = gpt-4o-mini
```

**Scorecard Baseline:**
| Metric | Average Score |
|--------|--------------|
| Faithfulness | 3.80 /5 |
| Answer Relevance | 4.00 /5 |
| Context Recall | 5.00 /5 |
| Completeness | 3.10 /5 |

**Câu hỏi yếu nhất (điểm thấp):**
1. `q06` (Escalation P1) - điểm 1/1/5/1 vì câu trả lời trả về "Tôi không biết." do dense retrieval không xếp hạng đúng chunk chứa thông tin escalation lên top 3.
2. `q09` (ERR-403-AUTH) - điểm 1/1/None/1 vì đây là câu hỏi ngoài bối cảnh hệ thống cần từ chối trả lời (abstain). Kết quả này là chính xác về hành vi từ chối, nhưng kéo điểm trung bình xuống.

**Giả thuyết nguyên nhân (Error Tree):**
- [ ] Indexing: Chunking cắt giữa điều khoản
- [ ] Indexing: Metadata thiếu effective_date
- [x] Retrieval: Dense bỏ lỡ exact keyword / alias
- [ ] Retrieval: Top-k quá ít → thiếu evidence
- [ ] Generation: Prompt không đủ grounding
- [ ] Generation: Context quá dài → lost in the middle

---

## Variant 1 (Sprint 3)

**Ngày:** 2026-06-09  
**Biến thay đổi:** `retrieval_mode = "hybrid"` (BM25 + Dense RRF)  
**Lý do chọn biến này:**
Để cải thiện độ chính xác khi tìm các câu hỏi chứa từ khóa viết tắt, mã sự cố (P1, VIP, Level 3) hoặc biệt ngữ hệ thống. Hybrid kết hợp thế mạnh của Dense (semantic) và BM25 (keyword).

**Config thay đổi:**
```
retrieval_mode = "hybrid"
use_rerank = False
# Các tham số còn lại giữ nguyên như baseline
```

**Scorecard Variant 1:**
| Metric | Baseline | Variant 1 | Delta |
|--------|----------|-----------|-------|
| Faithfulness | 3.80/5 | 3.90/5 | +0.10 |
| Answer Relevance | 4.00/5 | 4.30/5 | +0.30 |
| Context Recall | 5.00/5 | 5.00/5 | 0.00 |
| Completeness | 3.10/5 | 3.00/5 | -0.10 |

**Nhận xét:**
- Variant 1 cải thiện đáng kể ở `q06` (Escalation P1) từ 1/1/5/1 lên 5/5/5/2 nhờ đưa được chunk chứa quy trình escalation cụ thể vào top 3 bằng từ khóa "Escalation" và "P1".
- Các câu hỏi khác duy trì độ chính xác cao tương đương baseline.
- `q09` vẫn giữ nguyên điểm thấp do hành vi từ chối chính xác (không có dữ liệu).

**Kết luận:**
Variant 1 (Hybrid retrieval không dùng reranker tiếng Anh) mang lại kết quả tổng thể tốt hơn baseline về cả độ trung thực (Faithfulness) và mức độ liên quan (Relevance), trong khi vẫn giữ Context Recall ở mức tối đa 5/5.

---

## Tóm tắt học được

1. **Lỗi phổ biến nhất trong pipeline này là gì?**
   Hành vi từ chối trả lời (abstain) khi tài liệu thực sự có thông tin nhưng bộ lọc Retrieval không xếp hạng đúng chunk chứa bằng chứng vào top-3 select để đưa vào prompt. Ngoài ra, việc dùng Cross-Encoder tiếng Anh (`ms-marco-MiniLM`) trên tài liệu tiếng Việt làm xáo trộn nghiêm trọng thứ tự xếp hạng và gây giảm sâu chất lượng RAG.

2. **Biến nào có tác động lớn nhất tới chất lượng?**
   Tìm kiếm Hybrid kết hợp dense và sparse. Nó giúp bao quát cả ý nghĩa ngữ nghĩa (semantic) lẫn các từ khóa viết tắt hoặc mã lỗi chính xác.

3. **Nếu có thêm 1 giờ, nhóm sẽ thử gì tiếp theo?**
   Nhóm sẽ tích hợp một bộ Reranker đa ngôn ngữ tương thích tốt với tiếng Việt (như `BAAI/bge-reranker-base` hoặc `Cohere Rerank`) để tối ưu hóa vị trí của bằng chứng trong context block.
