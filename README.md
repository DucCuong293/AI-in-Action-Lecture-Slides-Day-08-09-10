# AI in Action — Lecture Slides: Day 08 · 09 · 10

> **Course:** AI in Action – Phase 1 (Nền tảng)
> **Topic block:** Từ RAG đến Multi-Agent đến Data Pipeline — xây dựng hệ AI vận hành thực tế

---

## Overview

Ba ngày học này tạo thành một mạch kiến thức liên tục: cùng một artifact (trợ lý nội bộ cho khối CS + IT Helpdesk) được nâng cấp qua từng ngày — từ RAG có kiểm soát, sang điều phối đa agent, đến tầng data pipeline và observability đảm bảo hệ chạy bền.

```
Day 08 ─ RAG grounded          →   Day 09 ─ Supervisor-Workers      →   Day 10 ─ Data + Observe
   Retrieve đúng đoạn               Route + trace + MCP                  Freshness · quality · alert
```

---

## Day 08 — RAG Pipeline

**File:** [`day08/lecture-08.html`](day08/lecture-08.html)

### Vấn đề mở bài
Vector store đã có, nhưng agent vẫn trả lời sai — tại sao?

### Nội dung chính

| Chủ đề | Chi tiết |
|--------|----------|
| **Indexing pipeline** | Chunking đúng, metadata rõ, freshness có kiểm soát |
| **Retrieval strategy** | Dense vs Sparse vs Hybrid; query transformation; top-k & rerank funnel |
| **Grounded prompting** | Inject context đúng cách để model bớt hallucinate |
| **RAG evaluation** | Đo bằng scorecard (faithfulness, relevance, correctness), không bằng cảm giác |

### Hoạt động trong lớp
1. **Error Tree** — phân tích nguyên nhân gốc rễ của RAG failure
2. **Chunking Clinic** — so sánh chiến lược chunk
3. **Retrieval decision map** — chọn chiến lược phù hợp với use case
4. **Prompt Surgery** — sửa grounded prompt thực tế

### Deliverables
- `rag_pipeline.py` — indexing + retrieval end-to-end
- `eval_scorecard.csv` — kết quả đo retrieval và answer quality
- `rag_architecture.md` — tài liệu thiết kế

---

## Day 09 — Multi-Agent & Kết Nối Hệ Thống

**File:** [`day09/lecture-09.html`](day09/lecture-09.html)

### Vấn đề mở bài
Một agent giỏi vẫn quá tải khi bài toán phức tạp — khi nào nên tách hệ?

### Nội dung chính

| Chủ đề | Chi tiết |
|--------|----------|
| **Multi-agent patterns** | Supervisor-Workers, Pipeline, Peer-to-peer, Hierarchical |
| **Supervisor-Worker** | Route theo tín hiệu quan sát được (task type, confidence, risk) |
| **Worker contract** | Rõ input · rõ output · rõ lỗi — chuẩn để test và thay thế |
| **MCP architecture** | Agent cắm vào năng lực bên ngoài (tool, API) theo chuẩn chung |
| **A2A vs MCP** | Phân biệt giao việc cho agent khác vs lấy capability từ bên ngoài |
| **LangGraph** | Node, edge, state, route function, HITL checkpoint |
| **Trace & Observability** | Ghi task · route reason · worker IO · answer cuối để debug và học |

### Hoạt động trong lớp
1. **Agent overload map** — xác định điểm single-agent quá tải
2. **Chọn pattern** — so sánh 4 pattern cho 3 use case thực tế
3. **Tách artifact Day 08** — chia RAG agent thành supervisor + workers
4. **Phân biệt MCP với A2A** — hands-on classification

### Deliverables
- `supervisor_agent.py` — router với route logic rõ ràng
- `worker_*.py` — retrieval, policy, synthesis workers
- `trace_log.jsonl` — trace ghi đủ bước cho mỗi run
- `mcp_config.json` — khai báo tool/MCP connection

---

## Day 10 — Data Pipeline & Data Observability

**File:** [`day10/lecture-10.html`](day10/lecture-10.html)

### Vấn đề mở bài
Data từ database công ty đột nhiên sai — agent hallucinate. Hệ của bạn có biết không?

> *Garbage in → garbage out. Đừng debug model trước khi debug pipeline.*

### Nội dung chính

| Chủ đề | Chi tiết |
|--------|----------|
| **ETL vs ELT** | Transform trước hay sau load — quyết định dựa trên governance, latency, cost |
| **Batch vs Streaming** | Trade-off latency vs complexity; khi nào cần streaming thực sự |
| **Ingestion layer** | CDC, rate limit, backpressure, retry + backoff, DLQ |
| **Data transformation** | Làm sạch PII, chuẩn hoá schema, dedupe, encoding |
| **Data quality as code** | Expectation suite chạy như unit test trong CI/CD |
| **5 pillars of observability** | Freshness · Volume · Distribution · Schema · Lineage |
| **Orchestration** | DAG, dependency, retry, idempotency, SLA alert |
| **Incident triage** | Runbook — detect → isolate → fix → verify → post-mortem |

### Hoạt động trong lớp
1. **ETL hay ELT? Batch hay Streaming?** — phân loại 4 tình huống thực tế
2. **Source map & failure points** — ingestion plan cho DB + API + PDF
3. **Dirty data repair** — sửa dataset có missing, duplicate, wrong format
4. **Incident triage** — xử lý freshness breach theo runbook

### Deliverables
- `etl_pipeline.py` — ingest → clean → validate → embed end-to-end
- `quality/expectations.py` — expectation suite kiểm tra data quality
- `monitoring/freshness_check.py` — freshness + volume monitor
- `before_after_eval.csv` — bằng chứng data quality ảnh hưởng answer quality
- `pipeline_architecture.md` + `data_contract.md` + `runbook.md`

---

## Mạch xuyên suốt 3 ngày

```
                  ┌──────────────────────────────────────────────────────┐
                  │              Trợ lý nội bộ CS + IT Helpdesk          │
                  └──────────────────────────────────────────────────────┘
                            ↑               ↑               ↑
                         Day 08          Day 09          Day 10
                      RAG grounded   Supervisor +    Data pipeline
                      retrieve đúng  workers route   + observability
                      đoạn, đo được  trace rõ,MCP    detect issue
                                     A2A                 sớm
```

Mỗi ngày xây trên artifact của ngày trước:
- **Day 08** cung cấp `rag_pipeline` làm nền retrieval
- **Day 09** bọc nó vào `retrieval_worker`, thêm `policy_worker`, `synthesis_worker` và supervisor route
- **Day 10** đảm bảo dữ liệu feeding vào toàn bộ hệ không bị stale, dirty hay missing

---

## Tech Stack

| Layer | Công cụ |
|-------|---------|
| LLM | Claude / GPT-4o |
| Embedding | text-embedding-3-small / BGE |
| Vector store | ChromaDB / Qdrant / pgvector |
| Orchestration | LangGraph / CrewAI |
| MCP | MCP SDK |
| Pipeline | Python ETL / Prefect / Airflow |
| Quality | Great Expectations |
| Monitoring | Custom + Grafana |

---

## How to Use Slides

Mỗi slide deck là một file HTML độc lập, chạy thẳng trên browser — không cần cài thêm server:

```bash
# Mở trực tiếp trong browser
open day08/lecture-08.html
open day09/lecture-09.html
open day10/lecture-10.html
```

**Điều hướng:**
- `←` / `→` hoặc `Space` — chuyển slide
- `N` — toggle speaker notes
- `Home` / `End` — về đầu / cuối

---

## Completed Lab Solutions (Day 08, 09, 10)

Toàn bộ 3 bài Lab đã được hoàn thành 100% với cấu hình chuẩn và báo cáo chi tiết. Để chạy thử nghiệm và kiểm chứng, vui lòng làm theo các hướng dẫn sau:

### 1. Day 08 — Grounded RAG Pipeline
*   **Mục tiêu:** Xây dựng RAG lai (Hybrid Dense + Sparse) kết hợp RRF để cải thiện độ chính xác và giảm thiểu ảo giác của mô hình ngôn ngữ lớn (OpenAI).
*   **Cách chạy:**
    ```bash
    cd day08/lab
    pip install -r requirements.txt
    # Tạo file .env và điền các API Key (OPENAI_API_KEY)
    python index.py  # Phân đoạn, embed và lưu chỉ mục vào ChromaDB
    python eval.py   # Chạy đánh giá LLM-as-Judge và xuất scorecard so sánh A/B
    ```
*   **Kết quả:** Xem scorecard baseline vs variant và bảng so sánh tại thư mục [day08/lab/results/](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day08/lab/results/).

### 2. Day 09 — Multi-Agent Orchestration
*   **Mục tiêu:** Chuyển đổi RAG nguyên khối sang kiến trúc Supervisor-Worker điều phối bằng LangGraph kết hợp Mock MCP Server để giải quyết tác vụ phức tạp (hoàn tiền, phân quyền) và quản trị rủi ro khẩn cấp qua Human-in-the-loop (HITL).
*   **Cách chạy:**
    ```bash
    cd day09/lab
    pip install -r requirements.txt
    python build_index_day09.py  # Thiết lập collection day09_docs
    python eval_trace.py         # Chạy 15 câu hỏi kiểm thử và ghi trace log JSON
    ```
*   **Báo cáo & Phân tích:**
    *   Xem thiết kế tại [docs/system_architecture.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day09/lab/docs/system_architecture.md).
    *   Xem vết routing thực tế tại [docs/routing_decisions.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day09/lab/docs/routing_decisions.md).
    *   Xem bảng so sánh định lượng Single vs Multi-agent tại [docs/single_vs_multi_comparison.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day09/lab/docs/single_vs_multi_comparison.md).
    *   Xem báo cáo nhóm & cá nhân tại thư mục [reports/](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day09/lab/reports/).

### 3. Day 10 — Data Ingestion & Data Quality Pipeline
*   **Mục tiêu:** Thiết lập quy trình ETL nạp dữ liệu sạch vào Vector DB, lọc trùng, chuẩn hóa ngày tháng và email, loại bỏ chính sách cũ theo Date Cutoff động từ Data Contract YAML. Đo đạc freshness SLA và so sánh trước/sau khi bị inject dữ liệu bẩn để chứng minh tính hiệu quả của Data Observability.
*   **Cách chạy:**
    ```bash
    cd day10/lab
    pip install -r requirements.txt
    
    # 1. Chạy pipeline sạch chuẩn:
    python etl_pipeline.py run --run-id clean-run-final
    
    # 2. Chạy thử nghiệm inject dữ liệu bẩn (bỏ qua fix và skip validate):
    python etl_pipeline.py run --run-id inject-bad --no-refund-fix --skip-validate
    
    # 3. Đo đạc freshness và so sánh before/after retrieval:
    python eval_retrieval.py --out artifacts/eval/before_after_eval.csv
    python eval_retrieval.py --out artifacts/eval/after_inject_bad.csv
    
    # 4. Chạy bộ câu hỏi grading và chạy kiểm tra nhanh tự động:
    python grading_run.py --out artifacts/eval/grading_run.jsonl
    python instructor_quick_check.py --manifest artifacts/manifests/manifest_clean-run-final.json
    ```
*   **Báo cáo & Phân tích:**
    *   Xem thiết kế luồng tại [docs/pipeline_architecture.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/docs/pipeline_architecture.md).
    *   Xem quy định contract tại [docs/data_contract.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/docs/data_contract.md).
    *   Xem hướng dẫn xử lý sự cố tại [docs/runbook.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/docs/runbook.md).
    *   Xem số liệu chẩn đoán chi tiết tại [docs/quality_report.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/docs/quality_report.md).

---

*AI in Action · VinUniversity · 2026*

