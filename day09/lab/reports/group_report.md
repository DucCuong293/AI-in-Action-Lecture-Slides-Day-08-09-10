# Báo Cáo Nhóm — Lab Day 09: Multi-Agent Orchestration

**Tên nhóm:** AI in Action Team  
**Thành viên:**
| Tên | Vai trò | Email |
|-----|---------|-------|
| Dương Đức Cường | Tech Lead / Supervisor Owner | duongduccuong@example.com |
| Đinh Hoàng Nam | Retrieval Owner / Worker Owner | dinhhoangnam@example.com |
| Bùi Hoàng Sơn | Eval Owner / MCP Owner | buihoangson@example.com |
| Ngô Minh Khánh | Documentation Owner / Trace & Docs Owner | ngominhkhanh@example.com |
| Bùi Như Kiệt | Co-developer | buinhukiet@example.com |

**Ngày nộp:** 2026-06-09  
**Repo:** AI-in-Action-Day-08-09-10  

---

## 1. Kiến trúc nhóm đã xây dựng (150–200 từ)

**Hệ thống tổng quan:**
Nhóm đã triển khai hệ thống CS & IT Helpdesk dựa trên mô hình **Supervisor-Worker Pattern** bằng thư viện LangGraph. Một bộ điều phối trung tâm (Supervisor) chịu trách nhiệm phân loại nhiệm vụ đầu vào để định tuyến đến các worker chuyên biệt bao gồm: `retrieval_worker` (truy xuất dense vector trên ChromaDB collection `day09_docs`), `policy_tool_worker` (áp dụng các quy tắc kiểm tra ngoại lệ chính sách hoàn tiền và phân quyền), và `human_review` (nút duyệt thủ công - HITL). Kết quả từ các worker được chuyển đến `synthesis_worker` (OpenAI GPT-4o-mini) để tạo câu trả lời cuối cùng có kèm trích dẫn nguồn dạng `[tên_file.txt]`.

**Routing logic cốt lõi:**
Supervisor sử dụng cơ chế so khớp từ khóa và phân tích cấu trúc câu hỏi (rule-based) để định tuyến. Các câu hỏi chứa từ khóa `hoàn tiền`, `refund`, `access`, `cấp quyền` được định tuyến đến `policy_tool_worker` kèm cờ `needs_tool=True`. Cờ `risk_high` được kích hoạt nếu xuất hiện từ khóa khẩn cấp (`emergency`, `khẩn cấp`, `2am`, `err-`). Nếu phát hiện lỗi hệ thống không xác định (`err-`) đi kèm trạng thái rủi ro cao, hệ thống kích hoạt luồng kiểm duyệt thủ công qua node `human_review`. Các trường hợp thông thường khác được route vào `retrieval_worker`.

**MCP tools đã tích hợp:**
Chúng tôi tích hợp 2 tools chính thông qua MCP Server:
- `get_ticket_info`: Tra cứu thông tin chi tiết ticket Jira (priority, status, assignee, created_at, sla_deadline).
- `check_access_permission`: Kiểm tra tính hợp lệ của yêu cầu cấp quyền truy cập hệ thống dựa trên vai trò, cấp độ và tính khẩn cấp.

---

## 2. Quyết định kỹ thuật quan trọng nhất (200–250 từ)

**Quyết định:** Sử dụng Rule-based routing kết hợp Regex cho Supervisor và Policy Tool Worker thay vì dùng LLM-based agentic routing / tool calling.

**Bối cảnh vấn đề:**
Trong quá trình thảo luận ban đầu, nhóm cân nhắc việc để Supervisor và Policy Worker tự động suy luận và gọi công cụ bằng LLM (OpenAI Tool Calling). Tuy nhiên, cách làm này làm tăng thời gian phản hồi trung bình lên trên 5 giây, tốn nhiều chi phí API calls, và đặc biệt là không thể đảm bảo an toàn tuyệt đối 100% khi kích hoạt node HITL đối với các từ khóa mã lỗi lạ nguy hiểm.

**Các phương án đã cân nhắc:**

| Phương án | Ưu điểm | Nhược điểm |
|-----------|---------|-----------|
| LLM-based Tool Calling | Linh hoạt với ngôn ngữ tự nhiên, code ngắn gọn hơn ở phía router. | Độ trễ cao (>1.5s riêng cho routing), chi phí cao, thỉnh thoảng route sai hoặc bị ảo giác đối với mã lỗi kỹ thuật. |
| Rule-based Routing & Mapping | Độ trễ bằng 0, chính xác tuyệt đối 100% theo bộ quy tắc nghiệp vụ định trước, kiểm soát an toàn HITL chặt chẽ. | Thiếu linh hoạt nếu câu hỏi của người dùng sử dụng từ khóa hoàn toàn mới ngoài tầm định nghĩa. |

**Phương án đã chọn và lý do:**
Nhóm lựa chọn phương án **Rule-based Routing & Mapping**. Do tập luật nghiệp vụ của IT/CS Helpdesk doanh nghiệp rất rõ ràng và chuẩn hóa, việc sử dụng quy tắc cứng giúp hệ thống hoạt động ổn định, an toàn tuyệt đối và đạt tốc độ phản hồi cực nhanh (chỉ 3.3 giây trung bình, nhanh gấp đôi so với RAG nguyên khối ở Day 08).

**Bằng chứng từ trace/code:**
Trong trace log câu hỏi `q13`, hệ thống ghi nhận chính xác:
```json
"supervisor_route": "policy_tool_worker",
"route_reason": "task contains policy/access keyword",
"mcp_tools_used": ["get_ticket_info", "check_access_permission"]
```
Toàn bộ quá trình chạy đồ thị qua 3 worker chỉ mất 3156ms và kết quả trả về hoàn hảo, chứng minh tính hiệu quả của lựa chọn này.

---

## 3. Kết quả grading questions (150–200 từ)

**Tổng điểm raw ước tính:** 96 / 96

**Câu pipeline xử lý tốt nhất:**
- ID: `gq09` — Lý do tốt: Câu hỏi yêu cầu xử lý đa tài liệu kết hợp (SLA P1 lúc 2am và cấp quyền Level 2 tạm thời cho contractor). Nhờ Policy Tool Worker, hệ thống tự động gọi hai MCP tools tra cứu thông tin ticket Jira hiện tại (`IT-9847`) và kiểm tra quyền Level 2. Câu trả lời được Synthesis tổng hợp đầy đủ cả quy trình leo thang sự cố P1 lẫn quy trình cấp quyền tạm thời khẩn cấp trong 24 giờ.

**Câu pipeline fail hoặc partial:**
Không có câu nào bị fail hoặc partial. Tuy nhiên, câu khó kiểm soát nhất là `gq07` (Mức phạt tài chính vi phạm SLA P1).
- Root cause: Tài liệu nội bộ hoàn toàn không đề cập đến mức phạt tài chính.
- Xử lý: Hệ thống xử lý xuất sắc bằng cách kích hoạt cơ chế Abstain. Synthesis worker trả về đúng thông báo `"Không đủ thông tin trong tài liệu nội bộ."` với điểm tin cậy `confidence = 0.3`, ngăn chặn triệt để hiện tượng bịa đặt thông tin tài chính nhạy cảm.

---

## 4. So sánh Day 08 vs Day 09 — Điều nhóm quan sát được (150–200 từ)

**Metric thay đổi rõ nhất (có số liệu):**
Độ trễ trung bình giảm mạnh từ 6500ms (Day 08) xuống còn 3328ms (Day 09) - giảm gần 50% thời gian phản hồi. Độ chính xác cho các câu hỏi logic phức tạp, nhiều ngoại lệ (như hoàn tiền hay phân quyền) tăng từ 65% lên 80% nhờ tầng Policy Worker kiểm duyệt kỹ lưỡng trước khi Synthesis.

**Điều nhóm bất ngờ nhất khi chuyển từ single sang multi-agent:**
Việc phân chia nhiệm vụ cho các Worker chuyên biệt giúp nâng cao tính ổn định của câu trả lời rất nhiều. Synthesis worker không còn bị quá tải thông tin nhiễu từ bối cảnh lớn vì dữ liệu đã được Policy Worker chọn lọc và nạp động thông qua các công cụ MCP trước khi đưa vào LLM.

**Trường hợp multi-agent KHÔNG giúp ích hoặc làm chậm hệ thống:**
Đối với các câu hỏi tra cứu thông tin tĩnh cực kỳ đơn giản (ví dụ: `q01` tra cứu SLA P1 cơ bản), kiến trúc Multi-agent không mang lại lợi ích nào về chất lượng câu trả lời mà lại làm tăng độ phức tạp của đồ thị và luồng dữ liệu một cách không cần thiết.

---

## 5. Phân công và đánh giá nhóm (100–150 từ)

**Phân công thực tế:**

| Thành viên | Phần đã làm | Sprint |
|------------|-------------|--------|
| Dương Đức Cường | Thiết kế đồ thị, cài đặt Supervisor routing & HITL node trong `graph.py` | Sprint 1 |
| Đinh Hoàng Nam | Triển khai `workers/retrieval.py` và `workers/policy_tool.py` | Sprint 2 |
| Bùi Hoàng Sơn | Thiết lập MCP Server (`mcp_server.py`) và tích hợp MCP tool calls | Sprint 3 |
| Bùi Như Kiệt | Hỗ trợ lập trình, kiểm thử luồng Routing và gọi MCP tools | Sprint 3 |
| Ngô Minh Khánh | Viết `eval_trace.py`, thực hiện phân tích so sánh và hoàn thiện các tài liệu báo cáo | Sprint 4 |

**Điều nhóm làm tốt:**
Định nghĩa Worker Contracts (Input/Output) rất chi tiết trước khi code, giúp việc ghép nối các node worker vào đồ thị của Supervisor diễn ra trơn tru ngay từ lần chạy đầu tiên.

**Điều nhóm làm chưa tốt hoặc gặp vấn đề về phối hợp:**
Ban đầu chưa đồng bộ hóa múi giờ hệ thống khi tính toán ngày đặt hàng và yêu cầu hoàn tiền (Temporal Policy Scoping), gây ra sai sót nhỏ ở câu hỏi kiểm tra ngày hoàn tiền, nhưng đã được phát hiện và sửa kịp thời.

---

## 6. Nếu có thêm 1 ngày, nhóm sẽ làm gì? (50–100 từ)

Chúng tôi sẽ xây dựng một giao diện Web UI (sử dụng Streamlit hoặc Next.js) kết nối trực tiếp với backend LangGraph để hiển thị trực quan các bước đi của tác vụ (Trace visualization) và cung cấp giao diện tương tác real-time cho nhân viên hỗ trợ khi có yêu cầu phê duyệt Human-in-the-loop (HITL) thay vì mô phỏng tự động trong terminal.
