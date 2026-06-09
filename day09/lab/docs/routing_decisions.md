# Routing Decisions Log — Lab Day 09

**Nhóm:** AI in Action Team  
**Ngày:** 2026-06-09

---

## Routing Decision #1

**Task đầu vào:**
> SLA xử lý ticket P1 là bao lâu?

**Worker được chọn:** `retrieval_worker`  
**Route reason (từ trace):** `default route`  
**MCP tools được gọi:** None  
**Workers called sequence:** `retrieval_worker` -> `synthesis_worker`

**Kết quả thực tế:**
- final_answer (ngắn): Phản hồi ban đầu: 15 phút. Xử lý và khắc phục: 4 giờ. Escalation: Tự động escalate lên Senior Engineer sau 10 phút.
- confidence: 0.61
- Correct routing? Yes

**Nhận xét:**
Quyết định định tuyến chính xác vì câu hỏi chỉ mang tính chất tra cứu thông tin tĩnh trong tài liệu chính sách SLA (sla-p1-2026.pdf), không chứa các từ khóa về ngoại lệ chính sách hoàn tiền hoặc yêu cầu cấp quyền hệ thống.

---

## Routing Decision #2

**Task đầu vào:**
> Khách hàng đặt đơn ngày 31/01/2026 và yêu cầu hoàn tiền ngày 07/02/2026. Sản phẩm lỗi nhà sản xuất, chưa kích hoạt, không phải Flash Sale. Được hoàn tiền không?

**Worker được chọn:** `policy_tool_worker`  
**Route reason (từ trace):** `task contains policy/access keyword`  
**MCP tools được gọi:** None  
**Workers called sequence:** `retrieval_worker` -> `policy_tool_worker` -> `synthesis_worker`

**Kết quả thực tế:**
- final_answer (ngắn): Khách hàng đủ điều kiện hoàn tiền vì đáp ứng đủ điều kiện (lỗi NSX, gửi trong vòng 7 ngày từ 31/01 đến 07/02, chưa kích hoạt, không phải Flash Sale).
- confidence: 0.70
- Correct routing? Yes

**Nhận xét:**
Định tuyến chính xác vì câu hỏi hỏi về các quy tắc nghiệp vụ hoàn tiền phức tạp. Policy Tool Worker được gọi để xử lý kiểm tra các điều kiện ngoại lệ (Flash Sale, Digital, Activation) và tính toán khoảng thời gian (Temporal Scoping) trước khi Synthesis Worker đưa ra câu trả lời cuối cùng.

---

## Routing Decision #3

**Task đầu vào:**
> Contractor cần Admin Access (Level 3) để khắc phục sự cố P1 đang active. Quy trình cấp quyền tạm thời như thế nào?

**Worker được chọn:** `policy_tool_worker`  
**Route reason (từ trace):** `task contains policy/access keyword`  
**MCP tools được gọi:** `get_ticket_info` (ticket P1-LATEST), `check_access_permission` (cấp Level 3 cho contractor)  
**Workers called sequence:** `retrieval_worker` -> `policy_tool_worker` -> `synthesis_worker`

**Kết quả thực tế:**
- final_answer (ngắn): On-call IT Admin có thể cấp quyền tạm thời (tối đa 24 giờ) sau khi được Tech Lead phê duyệt bằng lời. Quyền tạm thời phải được ghi log vào Security Audit và tạo ticket Jira chính thức sau 24 giờ.
- confidence: 0.61
- Correct routing? Yes

**Nhận xét:**
Định tuyến chính xác vì câu hỏi liên quan đến phân quyền truy cập hệ thống và sự cố P1 đang hoạt động. Policy Tool Worker đã thực hiện 2 cuộc gọi MCP thành công để tra cứu thông tin ticket Jira hiện tại (`IT-9847`) và kiểm tra tính hợp lệ của yêu cầu cấp quyền Level 3 cho Contractor.

---

## Routing Decision #4 (tuỳ chọn — bonus)

**Task đầu vào:**
> ERR-403-AUTH là lỗi gì và cách xử lý?

**Worker được chọn:** `human_review` (HITL)  
**Route reason:** `unknown error code + risk_high → human review`  

**Nhận xét: Đây là trường hợp routing khó nhất trong lab. Tại sao?**
Bởi vì câu hỏi chứa mã lỗi kỹ thuật chưa được định nghĩa trong hệ thống (bắt đầu bằng `ERR-`) đồng thời được đánh giá là nguy cơ cao (`risk_high=True`). Quy trình yêu cầu hệ thống phải kích hoạt cơ chế duyệt thủ công (Human-in-the-loop - HITL) để ngăn chặn rủi ro tự động hóa lỗi nghiêm trọng. Sau khi được "duyệt" (mô phỏng tự động duyệt trong môi trường lab), graph chuyển tiếp đến `retrieval_worker` và `synthesis_worker` để trả về câu trả lời an toàn là không đủ thông tin tra cứu (Abstain).

---

## Tổng kết

### Routing Distribution

| Worker | Số câu được route | % tổng |
|--------|------------------|--------|
| retrieval_worker | 8 | 53% |
| policy_tool_worker | 7 | 46% |
| human_review | 1 (HITL triggered) | 6% |

### Routing Accuracy

- Câu route đúng: 15 / 15
- Câu route sai: 0 / 15
- Câu trigger HITL: 1 / 15

### Lesson Learned về Routing

1. **Từ khóa định tuyến (Rule-based Routing):** Việc phân tách luồng bằng cách kiểm tra từ khóa cốt lõi (như `hoàn tiền`, `refund`, `access`, `cấp quyền`) mang lại hiệu quả cao, độ trễ bằng 0 và độ chính xác 100% cho bộ test questions, giảm tải tối đa cho LLM.
2. **Quản lý rủi ro với HITL:** Tích hợp kiểm duyệt thủ công (Human-in-the-Loop) dựa trên các điều kiện rủi ro (lỗi hệ thống chưa xác định `ERR-` kết hợp `risk_high`) là yếu tố sống còn cho các hệ thống IT/CS Helpdesk doanh nghiệp thực tế nhằm tránh ảo giác nguy hiểm từ mô hình ngôn ngữ lớn.

### Route Reason Quality

Các `route_reason` được lưu trong trace (ví dụ: `"task contains policy/access keyword"`, `"unknown error code + risk_high → human review"`, `"default route"`) rất tường minh, giúp lập trình viên nhanh chóng biết được nguyên nhân tại sao một câu hỏi lại đi vào luồng xử lý đó, rút ngắn thời gian debug từ hàng giờ xuống dưới 1 phút.
