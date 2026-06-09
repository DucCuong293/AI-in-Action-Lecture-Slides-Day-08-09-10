# System Architecture — Lab Day 09

**Nhóm:** AI in Action Team  
**Ngày:** 2026-06-09  
**Version:** 1.0

---

## 1. Tổng quan kiến trúc

Hệ thống được thiết kế theo mô hình **Supervisor-Worker Pattern**, sử dụng một bộ điều phối trung tâm (Supervisor) để phân loại câu hỏi của người dùng và quyết định luồng xử lý tương ứng thông qua các Worker chuyên biệt. 

**Pattern đã chọn:** Supervisor-Worker  
**Lý do chọn pattern này (thay vì single agent RAG):**
- **Tính module hóa cao:** Tách rời nhiệm vụ tìm kiếm (retrieval), kiểm tra chính sách (policy/tool check), và tổng hợp (synthesis).
- **Khả năng quan sát (Observability):** Trace log chi tiết cho từng bước giúp dễ dàng khoanh vùng lỗi ở phần nào (routing, search, tool call, hay generation).
- **Khả năng mở rộng:** Dễ dàng tích hợp thêm các công cụ mới thông qua MCP (Model Context Protocol) mà không cần phải thay đổi cấu trúc Prompt của toàn bộ hệ thống.

---

## 2. Sơ đồ Pipeline

Sơ đồ hoạt động thực tế của hệ thống:

```
                  User Request
                       │
                       ▼
               ┌───────────────┐
               │  Supervisor   │  ← Phân loại & Gán Risk Flag
               └───────┬───────┘
                       │
                 [route_decision]
                       │
      ┌────────────────┼────────────────┐
      ▼                ▼                ▼
Retrieval Worker  Policy Worker   Human Review (HITL)
 (Dense search)    (MCP Tools)     (Bypass/Approve)
      │                │                │
      └────────┬───────┴────────────────┘
               │ (Chroma Chunks + MCP results)
               ▼
        Synthesis Worker (OpenAI GPT-4o-mini)
               │ (Grounded Synthesis & Citation)
               ▼
          Final Answer
```

---

## 3. Vai trò từng thành phần

### Supervisor (`graph.py`)

| Thuộc tính | Mô tả |
|-----------|-------|
| **Nhiệm vụ** | Nhận câu hỏi, phân tích từ khóa, quyết định chọn worker tiếp theo, đánh dấu high risk và nhu cầu gọi MCP. |
| **Input** | `task` (Câu hỏi từ người dùng) |
| **Output** | `supervisor_route`, `route_reason`, `risk_high`, `needs_tool` |
| **Routing logic** | - Keywords `hoàn tiền`, `refund`, `flash sale`, `access`, `cấp quyền` -> `policy_tool_worker` & `needs_tool=True`. <br>- Keywords `emergency`, `khẩn cấp`, `2am`, `err-` -> `risk_high=True`. <br>- Lỗi `err-` kết hợp high risk -> `human_review` (HITL). <br>- Còn lại -> `retrieval_worker`. |
| **HITL condition** | Trigger khi `risk_high=True` và truy vấn chứa chuỗi `"err-"` (mã lỗi lạ không xác định). |

### Retrieval Worker (`workers/retrieval.py`)

| Thuộc tính | Mô tả |
|-----------|-------|
| **Nhiệm vụ** | Nhận task, thực hiện truy vấn vector similarity trên ChromaDB và trả về chunks tài liệu liên quan. |
| **Embedding model** | Local SentenceTransformer `all-MiniLM-L6-v2` chạy offline. |
| **Top-k** | 5 (đọc từ environment `RETRIEVAL_TOP_K` để nâng cao recall cho vector search). |
| **Stateless?** | Yes |

### Policy Tool Worker (`workers/policy_tool.py`)

| Thuộc tính | Mô tả |
|-----------|-------|
| **Nhiệm vụ** | Nhận chunks từ retrieval hoặc tìm kiếm qua MCP. Áp dụng các rules để kiểm tra ngoại lệ chính sách và gọi MCP tools lấy thông tin ticket / cấp quyền truy cập. |
| **MCP tools gọi** | `search_kb`, `get_ticket_info`, `check_access_permission` |
| **Exception cases xử lý** | Đơn hàng Flash Sale (không hoàn tiền), Sản phẩm số / License Key (không hoàn tiền), Sản phẩm đã kích hoạt (không hoàn tiền), Đơn hàng trước 01/02/2026 (áp dụng v3). |

### Synthesis Worker (`workers/synthesis.py`)

| Thuộc tính | Mô tả |
|-----------|-------|
| **LLM model** | gpt-4o-mini |
| **Temperature** | 0.1 |
| **Grounding strategy** | Chỉ sử dụng thông tin trong context block được truyền từ state. Trích dẫn rõ nguồn [tên_file] ở cuối câu. |
| **Abstain condition** | Khi context block không chứa đủ thông tin để trả lời câu hỏi, phản hồi rõ: "Không đủ thông tin trong tài liệu nội bộ". |

### MCP Server (`mcp_server.py`)

| Tool | Input | Output |
|------|-------|--------|
| `search_kb` | query, top_k | chunks, sources |
| `get_ticket_info` | ticket_id | ticket details (priority, status, notifications_sent...) |
| `check_access_permission` | access_level, requester_role, is_emergency | can_grant, required_approvers, notes |
| `create_ticket` | priority, title, description | ticket_id, url, created_at |

---

## 4. Shared State Schema

| Field | Type | Mô tả | Ai đọc/ghi |
|-------|------|-------|-----------|
| `task` | str | Câu hỏi đầu vào | Supervisor đọc |
| `supervisor_route` | str | Worker được chọn | Supervisor ghi, Conditional Edge đọc |
| `route_reason` | str | Lý do route | Supervisor ghi, Trace log đọc |
| `retrieved_chunks` | list | Chunks tài liệu thu thập được | Retrieval ghi, Synthesis/Policy đọc |
| `policy_result` | dict | Kết quả kiểm tra chính sách & thông tin MCP | Policy ghi, Synthesis đọc |
| `mcp_tools_used` | list | Log các cuộc gọi công cụ MCP | Policy ghi, Trace log đọc |
| `final_answer` | str | Câu trả lời cuối cùng | Synthesis ghi |
| `confidence` | float | Điểm tin cậy ước tính | Synthesis ghi |
| `history` | list | Lịch sử xử lý trong graph | Tất cả ghi |
| `workers_called` | list | Danh sách workers đã chạy | Tất cả ghi |

---

## 5. Lý do chọn Supervisor-Worker so với Single Agent (Day 08)

| Tiêu chí | Single Agent (Day 08) | Supervisor-Worker (Day 09) |
|----------|----------------------|--------------------------|
| Debug khi sai | Khó — không rõ lỗi ở đâu | Dễ hơn — test từng worker độc lập |
| Thêm capability mới | Phải sửa toàn prompt | Thêm worker/MCP tool riêng |
| Routing visibility | Không có | Có route_reason trong trace |
| Phân tách bối cảnh | Dễ bị nhiễu do nhồi nhét tất cả logic | Rõ ràng, bối cảnh được chắt lọc qua các tầng |

**Nhóm điền thêm quan sát từ thực tế lab:**
Trong quá trình chạy 15 test questions, chúng tôi nhận thấy các câu hỏi phức tạp (như `q11` thông báo P1 lúc 22:47 hay `q13` quy trình cấp quyền khẩn cấp) được trả lời rất hệ thống và chi tiết nhờ thông tin bối cảnh được chuẩn hóa từ MCP server trước khi đưa vào Synthesis.

---

## 6. Giới hạn và điểm cần cải tiến

1. **Routing còn đơn giản:** Routing hiện tại đang dựa vào so khớp từ khóa cơ bản (rule-based). Với các truy vấn phức tạp hoặc diễn đạt khác biệt, supervisor có thể phân loại sai. Cần nâng cấp supervisor sử dụng LLM Tool Calling để phân loại động.
2. **Mock MCP Server:** Hiện tại MCP server đang chạy mock cùng tiến trình (in-process mock). Cần chuyển đổi thành server thật qua kết nối HTTP / SSE theo đặc tả chuẩn MCP để có thể mở rộng độc lập.
3. **HITL tự động hóa:** HITL mới chỉ dừng lại ở placeholder tự động duyệt. Cần phát triển giao diện web hoặc dòng lệnh tương tác để cho phép quản trị viên phê duyệt thực tế (Human-in-the-loop).
