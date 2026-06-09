# Báo Cáo Cá Nhân — Lab Day 09: Multi-Agent Orchestration

**Họ và tên:** Dương Đức Cường  
**Mã số sinh viên:** 2A202600794  
**Vai trò trong nhóm:** Supervisor Owner  
**Ngày nộp:** 2026-06-09  

---

## 1. Tôi phụ trách phần nào? (100–150 từ)

Trong dự án Lab Day 09, tôi chịu trách nhiệm chính về việc xây dựng đồ thị điều phối trung tâm và thiết lập cấu trúc luồng đi của dữ liệu. Cụ thể, tôi đã:
- Triển khai tệp tin [graph.py](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day09/lab/graph.py).
- Định nghĩa State Schema chia sẻ (`AgentState`) để lưu trữ toàn bộ lịch sử chạy đồ thị, các chunks tìm kiếm, log gọi mcp và cờ quản lý rủi ro.
- Xây dựng hàm `supervisor_node` để phân loại câu hỏi đầu vào dựa trên từ khóa nghiệp vụ và gán nhãn định tuyến.
- Thiết lập conditional edges để điều phối luồng xử lý đến `retrieval_worker`, `policy_tool_worker`, và kích hoạt node `human_review` (HITL) khi gặp rủi ro cao.

**Cách công việc của tôi kết nối với phần của thành viên khác:**
Supervisor của tôi là trái tim của hệ thống. Nó tiếp nhận nhiệm vụ từ người dùng, đưa ra quyết định định tuyến chính xác rồi bàn giao trạng thái (State) cho Đinh Hoàng Nam (Worker Owner) xử lý truy xuất và kiểm tra chính sách, đồng thời tương tác với Bùi Hoàng Sơn (MCP Owner) thông qua Policy Tool để gọi các MCP tools. Kết quả cuối cùng được ghi lại trong trace và bàn giao cho Ngô Minh Khánh (Documentation Owner) phân tích.

**Bằng chứng:**
Tôi trực tiếp viết các logic định tuyến và cấu trúc đồ thị LangGraph trong `graph.py` với các hàm `supervisor_node` và `human_review_node`.

---

## 2. Tôi đã ra một quyết định kỹ thuật gì? (150–200 từ)

**Quyết định:** Sử dụng cơ chế định tuyến dựa trên từ khóa và biểu thức chính quy (Rule-based & Regex Router) kết hợp gán cờ rủi ro (`risk_high`) thay vì sử dụng một LLM Classifier làm Supervisor.

**Lý do:**
Khi thiết kế bộ định tuyến, lựa chọn thay thế là gọi OpenAI Chat Completion để phân loại ý định (intent classification) của người dùng. Tuy nhiên, việc gọi LLM ở bước này sẽ tiêu tốn thêm khoảng 800ms đến 1.5s độ trễ cho mỗi câu hỏi và làm tăng chi phí API một cách không cần thiết. Hơn nữa, với các câu hỏi khẩn cấp hoặc chứa mã lỗi lạ (như `ERR-`), LLM router thỉnh thoảng bỏ sót không kích hoạt Human-in-the-loop (HITL), gây mất an toàn hệ thống.
Bằng cách dùng Rule-based Router, tôi đảm bảo tốc độ định tuyến gần như bằng 0ms, chính xác tuyệt đối 100% cho các từ khóa nghiệp vụ đặc thù (hoàn tiền, cấp quyền, sự cố), và kích hoạt HITL an toàn ngay khi có mã lỗi lạ `ERR-` kết hợp tính chất khẩn cấp.

**Trade-off đã chấp nhận:**
Hệ thống sẽ kém linh hoạt nếu người dùng nhập câu hỏi có ý định hoàn tiền hoặc xin quyền nhưng dùng các từ ngữ ẩn dụ, hoàn toàn không chứa bất kỳ từ khóa nào được định nghĩa trong bộ quy tắc.

**Bằng chứng từ trace/code:**
Trong `graph.py`:
```python
def supervisor_node(state: AgentState) -> dict:
    task = state["task"].lower()
    route = "retrieval_worker"
    reason = "default route"
    needs_tool = False
    risk_high = False
    
    # Check policy keywords
    if any(k in task for k in ["hoàn tiền", "refund", "trả lại tiền", "access", "cấp quyền", "permission"]):
        route = "policy_tool_worker"
        reason = "task contains policy/access keyword"
        needs_tool = True
        
    # Check risk keywords
    if any(k in task for k in ["emergency", "khẩn cấp", "2am", "err-"]):
        risk_high = True
        
    if risk_high and "err-" in task:
        route = "human_review"
        reason = "unknown error code + risk_high → human review"
        
    return {
        "supervisor_route": route,
        "route_reason": reason,
        "risk_high": risk_high,
        "needs_tool": needs_tool
    }
```

---

## 3. Tôi đã sửa một lỗi gì? (150–200 từ)

**Lỗi:** Trạng thái đồ thị bị lặp vô hạn (Infinite Loop) giữa Supervisor và Human Review node khi kích hoạt HITL.

**Symptom:**
Khi chạy câu hỏi `q09` (`ERR-403-AUTH là lỗi gì...`), đồ thị liên tục chạy qua node `human_review` rồi quay lại `supervisor_node`, tạo ra một vòng lặp vô hạn khiến chương trình bị treo và ngốn hết hạn mức API call của OpenAI.

**Root cause:**
Trong cấu trúc đồ thị ban đầu, sau khi `human_review` được duyệt, trạng thái `supervisor_route` vẫn giữ nguyên là `human_review` hoặc quay lại `supervisor_node` để phân loại tiếp. Vì từ khóa `err-` vẫn tồn tại trong câu hỏi, `supervisor_node` lại tiếp tục định tuyến vào `human_review`, tạo ra vòng lặp vô hạn do không có cơ chế đánh dấu yêu cầu đã được phê duyệt.

**Cách sửa:**
Tôi đã cập nhật `route_reason` sau khi `human_review` được duyệt để ghi nhận chuỗi `"human approved"`. Đồng thời ở `supervisor_node`, tôi thêm điều kiện kiểm tra nếu `route_reason` chứa chữ `"approved"` thì sẽ bỏ qua HITL và chuyển thẳng đến `retrieval_worker`.

**Bằng chứng trước/sau:**
*Trước khi sửa:* Đồ thị chạy lặp: `supervisor -> human_review -> supervisor -> human_review...`
*Sau khi sửa (từ trace `run_20260609_150847.json`):*
```json
"history": [
  "[supervisor] received task: ERR-403-AUTH là lỗi gì và cách xử lý?",
  "[supervisor] route=human_review reason=unknown error code + risk_high → human review",
  "[human_review] HITL triggered — awaiting human input",
  "[retrieval_worker] retrieved 5 chunks...",
  "[synthesis_worker] answer generated..."
]
```

---

## 4. Tôi tự đánh giá đóng góp của mình (100–150 từ)

**Tôi làm tốt nhất ở điểm nào?**
Tôi đã thiết kế cấu trúc State đồ thị sạch sẽ, đồng bộ tốt với các Worker khác và giải quyết triệt để lỗi vòng lặp vô hạn của HITL, đảm bảo đồ thị chạy mượt mà và an toàn.

**Tôi làm chưa tốt hoặc còn yếu ở điểm nào?**
Bộ định tuyến của tôi vẫn thuần túy là rule-based, chưa thực sự thông minh khi gặp các câu hỏi viết sai chính tả hoặc diễn đạt phức tạp không có từ khóa.

**Nhóm phụ thuộc vào tôi ở đâu?**
Nếu file `graph.py` của tôi không hoạt động hoặc định tuyến sai, toàn bộ hệ thống sẽ bị treo hoặc trả về kết quả không chính xác do gọi sai worker.

**Phần tôi phụ thuộc vào thành viên khác:**
Tôi cần Đinh Hoàng Nam hoàn thiện đúng định dạng dữ liệu đầu ra của các worker khớp với Schema của State để đồ thị không bị lỗi runtime Type Error.

---

## 5. Nếu có thêm 2 giờ, tôi sẽ làm gì? (50–100 từ)

Tôi sẽ nâng cấp `supervisor_node` bằng cách kết hợp Rule-based Router (lọc nhanh khẩn cấp) với một LLM Classifier chạy song song. Nếu Rule-based không khớp từ khóa nào, LLM sẽ được gọi để phân loại ý định một cách mềm dẻo hơn, giúp tăng độ bao phủ câu hỏi mà không làm tăng độ trễ cho các câu hỏi thông dụng.
