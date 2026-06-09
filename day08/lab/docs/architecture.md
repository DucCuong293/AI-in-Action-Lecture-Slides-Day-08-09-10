# Architecture — RAG Pipeline (Day 08 Lab)

> Template: Điền vào các mục này khi hoàn thành từng sprint.
> Deliverable của Documentation Owner.

## 1. Tổng quan kiến trúc

```
[Raw Docs]
    ↓
[index.py: Preprocess → Chunk → Embed → Store]
    ↓
[ChromaDB Vector Store]
    ↓
[rag_answer.py: Query → Retrieve → Rerank → Generate]
    ↓
[Grounded Answer + Citation]
```

## 1. Tổng quan kiến trúc

```
[Raw Docs]
    ↓
[index.py: Preprocess → Chunk → Embed → Store]
    ↓
[ChromaDB Vector Store]
    ↓
[rag_answer.py: Query → Retrieve → Hybrid Search (RRF) → Generate]
    ↓
[Grounded Answer + Citation]
```

**Mô tả ngắn gọn:**
Hệ thống là một pipeline RAG (Retrieval-Augmented Generation) được thiết kế để trả lời chính xác các câu hỏi của khách hàng và nội bộ về chính sách công ty (hoàn tiền, nghỉ phép, quy trình hỗ trợ IT, bảo mật và SLA). Hệ thống sử dụng tìm kiếm Hybrid (kết hợp vector similarity và BM25 keyword matching) cùng với mô hình GPT-4o-mini để tạo phản hồi có trích dẫn trực tiếp nguồn tài liệu và từ chối trả lời (abstain) nếu không đủ bối cảnh.

---

## 2. Indexing Pipeline (Sprint 1)

### Tài liệu được index
| File | Nguồn | Department | Số chunk |
|------|-------|-----------|---------|
| `policy_refund_v4.txt` | policy/refund-v4.pdf | CS | 7 |
| `sla_p1_2026.txt` | support/sla-p1-2026.pdf | IT | 6 |
| `access_control_sop.txt` | it/access-control-sop.md | IT Security | 8 |
| `it_helpdesk_faq.txt` | support/helpdesk-faq.md | IT | 7 |
| `hr_leave_policy.txt` | hr/leave-policy-2026.pdf | HR | 6 |

### Quyết định chunking
| Tham số | Giá trị | Lý do |
|---------|---------|-------|
| Chunk size | 400 characters | Vừa đủ chứa một điều khoản chính sách ngắn mà không bị loãng thông tin |
| Overlap | 80 characters | Tránh mất ngữ cảnh khi phân đoạn ở ranh giới |
| Chunking strategy | Heading-based / paragraph-based | Tách theo phần (=== Section ===) và ngắt theo đoạn văn (\n\n) để giữ tính liên kết tự nhiên của thông tin |
| Metadata fields | source, section, effective_date, department, access | Phục vụ filter, freshness, citation |

### Embedding model
- **Model**: Local sentence-transformers `all-MiniLM-L6-v2` (chạy offline ổn định và tối ưu tài nguyên)
- **Vector store**: ChromaDB (PersistentClient)
- **Similarity metric**: Cosine

---

## 3. Retrieval Pipeline (Sprint 2 + 3)

### Baseline (Sprint 2)
| Tham số | Giá trị |
|---------|---------|
| Strategy | Dense (embedding similarity) |
| Top-k search | 10 |
| Top-k select | 3 |
| Rerank | Không |

### Variant (Sprint 3)
| Tham số | Giá trị | Thay đổi so với baseline |
|---------|---------|------------------------|
| Strategy | Hybrid (dense + sparse) | Kết hợp kết quả từ Dense và BM25 qua RRF |
| Top-k search | 10 | Giữ nguyên |
| Top-k select | 3 | Giữ nguyên |
| Rerank | Không | Không dùng Cross-Encoder tiếng Anh cho tiếng Việt |
| Query transform | Không | Giữ nguyên |

**Lý do chọn variant này:**
Chúng tôi chọn tìm kiếm Hybrid kết hợp dense similarity và sparse BM25 vì bộ tài liệu (corpus) chứa cả ngôn ngữ tự nhiên (chính sách nghỉ phép, hoàn tiền) và các từ khóa đặc thù như mã sự cố (P1, VIP), mã lỗi (ERR-403) và tên viết tắt. Tìm kiếm Hybrid cải thiện rõ rệt khả năng tìm kiếm từ khóa chính xác mà Dense embedding có thể bỏ lỡ hoặc xếp hạng thấp.

---

## 4. Generation (Sprint 2)

### Grounded Prompt Template
```
Answer only from the retrieved context below.
If the context is insufficient, say you do not know.
Cite the source field when possible.
Keep your answer short, clear, and factual.

Question: {query}

Context:
[1] {source} | {section} | score={score}
{chunk_text}

[2] ...

Answer:
```

### LLM Configuration
| Tham số | Giá trị |
|---------|---------|
| Model | gpt-4o-mini |
| Temperature | 0 (để output ổn định cho eval) |
| Max tokens | 512 |

---

## 5. Failure Mode Checklist

> Dùng khi debug — kiểm tra lần lượt: index → retrieval → generation

| Failure Mode | Triệu chứng | Cách kiểm tra |
|-------------|-------------|---------------|
| Index lỗi | Retrieve về docs cũ / sai version | `inspect_metadata_coverage()` trong index.py |
| Chunking tệ | Chunk cắt giữa điều khoản | `list_chunks()` và đọc text preview |
| Retrieval lỗi | Không tìm được expected source | `score_context_recall()` trong eval.py |
| Generation lỗi | Answer không grounded / bịa | `score_faithfulness()` trong eval.py |
| Token overload | Context quá dài → lost in the middle | Kiểm tra độ dài context_block |

---

## 6. Diagram (tùy chọn)

> TODO: Vẽ sơ đồ pipeline nếu có thời gian. Có thể dùng Mermaid hoặc drawio.

```mermaid
graph LR
    A[User Query] --> B[Query Embedding]
    B --> C[ChromaDB Vector Search]
    C --> D[Top-10 Candidates]
    D --> E{Rerank?}
    E -->|Yes| F[Cross-Encoder]
    E -->|No| G[Top-3 Select]
    F --> G
    G --> H[Build Context Block]
    H --> I[Grounded Prompt]
    I --> J[LLM]
    J --> K[Answer + Citation]
```
