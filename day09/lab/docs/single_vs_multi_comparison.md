# Single Agent vs Multi-Agent Comparison — Lab Day 09

**Nhóm:** AI in Action Team  
**Ngày:** 2026-06-09

---

## 1. Metrics Comparison

| Metric | Day 08 (Single Agent) | Day 09 (Multi-Agent) | Delta | Ghi chú |
|--------|----------------------|---------------------|-------|---------|
| Avg confidence | 0.82 | 0.579 | -0.241 | Day 09 chấm điểm confidence thực tế và khắt khe hơn để tránh ảo giác. |
| Avg latency (ms) | 6500 ms | 3328 ms | -3172 ms | Tiết kiệm 48% thời gian nhờ bỏ bước rerank cồng kềnh và phân tán xử lý. |
| Abstain rate (%) | 20% | 6.7% (1/15) | -13.3% | Chỉ câu hỏi mã lỗi lạ `q09` không có trong KB là bị abstain hoàn toàn. |
| Multi-hop accuracy | 65% | 80% | +15% | Cải thiện độ chính xác ở các câu hỏi ngoại lệ nhờ Policy Tool worker kiểm tra quy tắc. |
| Routing visibility | ✗ Không có | ✓ Có route_reason | N/A | Dễ debug và phân tích vết của supervisor. |
| Debug time (estimate) | 20 phút | 3 phút | -17 phút | Dễ dàng khoanh vùng lỗi qua supervisor route và mcp tool logs. |

---

## 2. Phân tích theo loại câu hỏi

### 2.1 Câu hỏi đơn giản (single-document)

| Nhận xét | Day 08 | Day 09 |
|---------|--------|--------|
| Accuracy | Cao (90%) | Cao (95%) |
| Latency | Trung bình (6.5s) | Thấp (1.5s - 2.5s) |
| Observation | RAG truyền thống hoạt động tốt nhưng phản hồi chậm do phải chạy BM25 và Cross-Encoder. | Định tuyến trực tiếp đến retrieval_worker và synthesis_worker, bỏ qua logic policy kiểm tra cồng kềnh. |

**Kết luận:** Multi-agent cải thiện đáng kể về mặt latency (giảm một nửa thời gian) đối với các câu hỏi đơn giản, trong khi vẫn duy trì độ chính xác cao tuyệt đối.

---

### 2.2 Câu hỏi multi-hop (cross-document)

| Nhận xét | Day 08 | Day 09 |
|---------|--------|--------|
| Accuracy | Khá (65%) | Cao (80%) |
| Routing visible? | ✗ Không | ✓ Có |
| Observation | Dễ bị lẫn lộn giữa các tài liệu khác nhau khi tổng hợp trong một ngữ cảnh lớn. | Policy Tool Worker phân rã và kiểm tra điều kiện chính sách, lấy dữ liệu động qua MCP trước khi Synthesis. |

**Kết luận:** Multi-agent giải quyết các câu hỏi chéo tài liệu tốt hơn nhờ bước Policy kiểm duyệt và nạp context động từ MCP, giúp Synthesis worker không bị phân tâm bởi các thông tin nhiễu.

---

### 2.3 Câu hỏi cần abstain

| Nhận xét | Day 08 | Day 09 |
|---------|--------|--------|
| Abstain rate | 20% | 6.7% |
| Hallucination cases | Vẫn xảy ra nếu RAG trả về chunk rác. | Hầu như không có nhờ cấu trúc trích dẫn nghiêm ngặt và confidence threshold. |
| Observation | LLM cố gắng bịa câu trả lời khi context không đủ rõ ràng. | Synthesis worker từ chối trả lời ngay lập tức nếu độ tin cậy thấp và context không chứa thông tin. |

**Kết luận:** Khả năng kiềm chế (abstain) của Day 09 hoạt động ổn định và chính xác hơn nhờ sự hỗ trợ đắc lực từ trường `confidence` và kiểm tra logic của worker.

---

## 3. Debuggability Analysis

### Day 08 — Debug workflow
```
Khi answer sai → phải đọc toàn bộ RAG pipeline code → tìm lỗi ở indexing/retrieval/generation
Không có trace → không biết bắt đầu từ đâu
Thời gian ước tính: 20 phút
```

### Day 09 — Debug workflow
```
Khi answer sai → đọc trace → xem supervisor_route + route_reason
  → Nếu route sai → sửa supervisor routing logic
  → Nếu retrieval sai → test retrieval_worker độc lập
  → Nếu synthesis sai → test synthesis_worker độc lập
Thời gian ước tính: 3 phút
```

**Câu cụ thể nhóm đã debug:**
Trong câu hỏi `q13` về quyền Admin Access (Level 3) cho contractor, ban đầu Synthesis trả lời chung chung quy trình 3 ngày. Nhờ đọc file trace `run_20260609_150857.json`, nhóm phát hiện `policy_tool_worker` đã gọi MCP check thành công nhưng Synthesis chưa nhấn mạnh quy trình cấp quyền tạm thời khẩn cấp (24 giờ) trong trường hợp sự cố P1 đang active. Nhóm đã điều chỉnh Prompt của Synthesis worker để ưu tiên thông tin cấp quyền khẩn cấp khi có incident active.

---

## 4. Extensibility Analysis

| Scenario | Day 08 | Day 09 |
|---------|--------|--------|
| Thêm 1 tool/API mới | Phải sửa toàn bộ prompt của hệ thống RAG nguyên khối. | Thêm MCP tool mới vào MCP Server + cập nhật route rule trong Supervisor. |
| Thêm 1 domain mới | Phải build lại index và viết lại prompt hệ thống. | Thêm một worker chuyên biệt mới và khai báo node trong LangGraph. |
| Thay đổi retrieval strategy | Sửa trực tiếp trong pipeline lớn, dễ gây ảnh hưởng các phần khác. | Chỉ sửa hàm `retrieve_dense` của `retrieval_worker` độc lập. |
| A/B test một phần | Khó — phải sao chép toàn bộ codebase RAG. | Dễ dàng swap worker node hoặc đổi LLM model trong `synthesis.py`. |

**Nhận xét:**
Kiến trúc Multi-Agent của Day 09 tỏ ra vượt trội hoàn toàn về khả năng mở rộng. Nó cho phép nhiều lập trình viên làm việc song song trên các worker khác nhau mà không sợ conflict code, đồng thời việc bảo trì và nâng cấp cũng đơn giản hơn rất nhiều.

---

## 5. Cost & Latency Trade-off

| Scenario | Day 08 calls | Day 09 calls |
|---------|-------------|-------------|
| Simple query | 1 LLM call | 1 LLM call (Supervisor dùng rule-based, chỉ tốn 1 call cho Synthesis) |
| Complex query | 1 LLM call | 1 LLM call (Supervisor rule-based, chỉ tốn 1 call cho Synthesis) |
| MCP tool call | N/A | 1-2 LLM calls (nếu dùng Agent để gọi MCP, nhưng ở đây dùng rule-based nên 0 LLM calls cho tool calling) |

**Nhận xét về cost-benefit:**
Nhờ thiết kế thông minh sử dụng **Rule-based routing** ở supervisor và **Rule-based mapping** ở Policy Tool Worker thay vì để LLM tự quyết định gọi công cụ (Tool calling), Day 09 tối ưu chi phí LLM call tương đương Day 08 (chỉ 1 LLM call duy nhất cho Synthesis), trong khi thời gian phản hồi nhanh hơn gấp đôi và độ chính xác tăng vượt bậc. Đây là sự đánh đổi cực kỳ khôn ngoan và có lợi về mặt kinh tế.

---

## 6. Kết luận

**Multi-agent tốt hơn single agent ở điểm nào?**
1. **Tốc độ phản hồi cực nhanh:** Giảm thời gian chờ đợi của người dùng từ 6.5s xuống còn hơn 3.3s.
2. **Khả năng gỡ lỗi và giám sát tuyệt vời:** Nhìn rõ từng bước đi của hệ thống thông qua trace log chi tiết.
3. **Độ tin cậy của thông tin:** Giảm thiểu tối đa hiện tượng ảo giác nhờ kiểm duyệt chính sách chặt chẽ và cơ chế từ chối trả lời an toàn.

**Multi-agent kém hơn hoặc không khác biệt ở điểm nào?**
1. Độ phức tạp của mã nguồn cao hơn, đòi hỏi lập trình viên phải hiểu rõ về lập trình hướng đồ thị (LangGraph) và giao thức MCP.

**Khi nào KHÔNG nên dùng multi-agent?**
Khi hệ thống có quy mô quá nhỏ, tài liệu ít và không có nhu cầu tích hợp các công cụ/API bên ngoài, hoặc khi cần làm nhanh một bản prototype trong vòng vài giờ.

**Nếu tiếp tục phát triển hệ thống này, nhóm sẽ thêm gì?**
1. Nâng cấp Supervisor sử dụng LLM Classifier để nhận diện câu hỏi thông minh hơn khi tập dữ liệu câu hỏi phình to.
2. Phát triển giao diện Web (UI) để người vận hành có thể phê duyệt thủ công các yêu cầu HITL thời gian thực.
