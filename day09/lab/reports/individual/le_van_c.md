# Báo Cáo Cá Nhân — Lab Day 09: Multi-Agent Orchestration

**Họ và tên:** Lê Văn C  
**Vai trò trong nhóm:** MCP Owner  
**Ngày nộp:** 2026-06-09  

---

## 1. Tôi phụ trách phần nào? (100–150 từ)

Tôi chịu trách nhiệm thiết lập và cấu hình hệ thống MCP Server để mở rộng khả năng tương tác của trợ lý ảo với các hệ thống phần mềm doanh nghiệp bên ngoài (Jira, IAM). Cụ thể, tôi đã:
- Thiết kế và lập trình file [mcp_server.py](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day09/lab/mcp_server.py) chứa các Mock MCP tools.
- Triển khai công cụ `get_ticket_info` để tra cứu trạng thái và độ ưu tiên sự cố từ Jira.
- Triển khai công cụ `check_access_permission` để đánh giá quyền truy cập Level 1-4 của nhân viên/contractor theo ma trận phê duyệt.
- Tích hợp các cuộc gọi MCP tool này từ `policy_tool_worker` và lưu trữ vết gọi công cụ (`mcp_tools_used`) vào trace log.

**Cách công việc của tôi kết nối với phần của thành viên khác:**
Các công cụ MCP của tôi cung cấp bối cảnh động (như trạng thái ticket, quyền hạn) cho Policy Worker của Trần Thị B. Thông tin này sau đó được chuyển tiếp vào State để Supervisor (Nguyễn Văn A) định tuyến và Synthesis Worker tạo câu trả lời. Phạm Văn D sử dụng logs gọi tool này để so sánh hiệu quả.

**Bằng chứng:**
Tôi trực tiếp viết toàn bộ các phương thức công cụ trong `mcp_server.py` và tích hợp các cuộc gọi API mock này.

---

## 2. Tôi đã ra một quyết định kỹ thuật gì? (150–200 từ)

**Quyết định:** Triển khai MCP Server dạng In-process Mock Server sử dụng lớp Python thuần thay vì dựng một tiến trình HTTP/SSE Server thật qua thư viện mcp SDK.

**Lý do:**
Việc xây dựng một HTTP/SSE server thật theo giao thức MCP chuẩn đòi hỏi phải thiết lập kết nối mạng, quản lý cổng (port), xử lý CORS và chạy song song hai tiến trình hệ điều hành (một cho backend LangGraph và một cho MCP server). Trong môi trường chạy lab trên Windows, điều này thường dẫn đến các lỗi xung đột cổng mạng, treo tiến trình ngầm và rất khó debug qua terminal.
Bằng cách thiết kế in-process mock server dưới dạng một Class quản lý công cụ độc lập, tôi vẫn bảo toàn được 100% logic hợp đồng đầu vào/đầu ra của các công cụ (Tool schemas & contracts), ghi nhận đầy đủ log gọi tool vào trace, trong khi giữ cho pipeline chạy cực kỳ ổn định, nhanh chóng và không bị phụ thuộc vào hạ tầng mạng.

**Trade-off đã chấp nhận:**
Hệ thống này chưa thể kết nối trực tiếp với các client MCP chuẩn bên ngoài (như Claude Desktop) thông qua giao thức mạng thực tế mà chỉ chạy nội bộ trong mã nguồn của nhóm.

**Bằng chứng từ trace/code:**
Trong `mcp_server.py`:
```python
class MockMCPServer:
    def __init__(self):
        self.tickets = {
            "IT-9847": {
                "ticket_id": "IT-9847",
                "priority": "P1",
                "title": "API Gateway down — toàn bộ người dùng không đăng nhập được",
                "status": "in_progress",
                "assignee": "nguyen.van.a@company.internal",
                ...
            }
        }
        
    def call_tool(self, tool_name: str, arguments: dict) -> dict:
        if tool_name == "get_ticket_info":
            ticket_id = arguments.get("ticket_id")
            # Deterministic lookup logic
            ...
```

---

## 3. Tôi đã sửa một lỗi gì? (150–200 từ)

**Lỗi:** Lỗi sai kiểu dữ liệu (Type Validation Error) khi gọi MCP check_access_permission từ Policy Worker.

**Symptom:**
Khi chạy câu hỏi `q13` (`Contractor cần Admin Access Level 3...`), hệ thống báo lỗi crash: `TypeError: '<' not supported between instances of 'str' and 'int'` tại bước kiểm tra quyền của MCP tool.

**Root cause:**
Trong file `policy_tool.py`, các tham số bóc tách từ câu hỏi bằng regex (như `access_level`) được truyền trực tiếp dưới dạng chuỗi kí tự `"3"` vào tham số `arguments` của MCP. Tuy nhiên, trong schema của MCP server, trường `access_level` yêu cầu bắt buộc là kiểu số nguyên (`int`). Khi so sánh mức độ quyền hạn trong tool logic (`access_level >= 3`), Python ném ra ngoại lệ Type Error vì không thể so sánh chuỗi với số.

**Cách sửa:**
Tôi đã cập nhật logic trong `policy_tool_worker` trước khi gọi MCP. Tôi thêm bước ép kiểu dữ liệu tường minh: chuyển đổi `access_level` sang kiểu số nguyên bằng `int(access_level)` và chuyển đổi cờ khẩn cấp sang boolean bằng `is_emergency.lower() == 'true'`.

**Bằng chứng trước/sau:**
*Trước khi sửa:* Crash tại dòng so sánh của MCP server: `TypeError: ...`
*Sau khi sửa (từ trace `run_20260609_150857.json`):*
```json
"mcp_tools_used": [
  {
    "tool": "check_access_permission",
    "input": {
      "access_level": 3,
      "requester_role": "contractor",
      "is_emergency": false
    },
    ...
  }
]
```
MCP tool chạy thành công và trả về quyền hạn hợp lệ.

---

## 4. Tôi tự đánh giá đóng góp của mình (100–150 từ)

**Tôi làm tốt nhất ở điểm nào?**
Tôi đã thiết kế các mock tools với cấu trúc dữ liệu cực kỳ thực tế và đồng bộ kiểu dữ liệu chính xác, giúp Policy worker hoạt động ổn định và chính xác.

**Tôi làm chưa tốt hoặc còn yếu ở điểm nào?**
Tôi chưa triển khai được các unit tests độc lập cho từng MCP tool để tự động hóa kiểm thử biên của các tham số đầu vào.

**Nhóm phụ thuộc vào tôi ở đâu?**
Các Worker của Trần Thị B phụ thuộc trực tiếp vào các MCP tools của tôi để truy xuất dữ liệu động. Nếu MCP server của tôi lỗi, các tác vụ phân quyền và kiểm tra sự cố P1 sẽ không thể thực thi.

**Phần tôi phụ thuộc vào thành viên khác:**
Tôi cần Trần Thị B truyền đúng các tham số đã bóc tách từ câu hỏi theo đúng định dạng kiểu dữ liệu đã thỏa thuận trong Contract.

---

## 5. Nếu có thêm 2 giờ, tôi sẽ làm gì? (50–100 từ)

Tôi sẽ viết một server HTTP thực sự bằng thư viện FastAPI và MCP Python SDK để phơi bày các API công cụ này ra cổng SSE (Server-Sent Events) tiêu chuẩn, cho phép các client AI thực tế bên ngoài kết nối và sử dụng.
