# Báo Cáo Cá Nhân — Lab Day 09: Multi-Agent Orchestration

**Họ và tên:** Phạm Văn D  
**Vai trò trong nhóm:** Trace & Docs Owner  
**Ngày nộp:** 2026-06-09  

---

## 1. Tôi phụ trách phần nào? (100–150 từ)

Tôi phụ trách giám sát chất lượng hệ thống, thu thập số liệu vận hành và lập tài liệu kỹ thuật cho dự án Lab Day 09. Cụ thể, các công việc của tôi bao gồm:
- Viết file [eval_trace.py](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day09/lab/eval_trace.py) để tự động hóa việc chạy 15 câu hỏi kiểm thử, đo đạc độ trễ (latency_ms) và độ tin cậy (confidence).
- Lập trình bộ phân tích trace logs (`analyze_traces` và `compare_single_vs_multi`) để trích xuất các chỉ số như tỷ lệ định tuyến, tỷ lệ gọi MCP, và so sánh hiệu năng giữa Day 08 và Day 09.
- Hoàn thiện các tài liệu thiết kế hệ thống và báo cáo bao gồm: `docs/system_architecture.md`, `docs/routing_decisions.md`, `docs/single_vs_multi_comparison.md`, và Báo cáo nhóm `reports/group_report.md`.

**Cách công việc của tôi kết nối với phần của thành viên khác:**
Tôi là người nghiệm thu cuối cùng. Tôi thu thập kết quả chạy đồ thị từ Nguyễn Văn A, kết quả chạy worker từ Trần Thị B và các mầm mống gọi MCP của Lê Văn C dưới dạng các file trace JSON. Tôi phân tích dữ liệu này để đưa ra các đánh giá định lượng cho nhóm.

**Bằng chứng:**
Tôi trực tiếp viết toàn bộ logic phân tích trace trong `eval_trace.py` và soạn thảo toàn bộ các tài liệu hướng dẫn trong thư mục `docs/` và `reports/`.

---

## 2. Tôi đã ra một quyết định kỹ thuật gì? (150–200 từ)

**Quyết định:** Thiết kế trace log dưới dạng cấu trúc JSON chi tiết ghi lại IO của từng Worker (`worker_io_logs`) và lịch sử chạy đồ thị (`history`) thay vì chỉ ghi log dạng chuỗi kí tự thuần (text log).

**Lý do:**
Việc ghi log dạng text rất khó để phân tích tự động bằng mã nguồn. Khi cần thống kê số lượng cuộc gọi MCP, tính độ trễ trung bình của riêng từng worker, hay đếm tỷ lệ định tuyến của supervisor trên 15 câu hỏi, lập trình viên sẽ phải viết các bộ parser regex phức tạp để đọc log dạng text, điều này cực kỳ dễ lỗi.
Bằng cách lưu trace dưới dạng một cấu trúc JSON phân cấp chứa đầy đủ thông tin đầu vào/đầu ra và siêu dữ liệu của từng bước, tôi có thể dễ dàng dùng Python để parse, tính toán metrics tổng hợp và tự động xuất báo cáo so sánh `eval_report.json` chỉ trong vài mili-giây.

**Trade-off đã chấp nhận:**
Kích thước file trace JSON lớn hơn một chút so với log text thông thường, nhưng dung lượng đĩa cứng không phải là vấn đề đối với hệ thống này.

**Bằng chứng từ trace/code:**
Trong `eval_trace.py`, hàm phân tích và trích xuất chỉ số tự động từ các trace file JSON:
```python
def analyze_traces(traces_dir: str = "artifacts/traces") -> dict:
    trace_files = [f for f in os.listdir(traces_dir) if f.endswith(".json")]
    traces = []
    for fname in trace_files:
        with open(os.path.join(traces_dir, fname), encoding="utf-8") as f:
            traces.append(json.load(f))
            
    routing_counts = {}
    confidences = []
    latencies = []
    mcp_calls = 0
    ...
    # Tính toán các giá trị trung bình định lượng
    ...
```

---

## 3. Tôi đã sửa một lỗi gì? (150–200 từ)

**Lỗi:** Script `eval_trace.py` bị crash do lỗi mã hóa ký tự (UnicodeDecodeError) khi đọc file trace trên hệ điều hành Windows.

**Symptom:**
Khi tôi chạy lệnh `python eval_trace.py --analyze`, chương trình bị dừng đột ngột giữa chừng và ném ra lỗi: `UnicodeDecodeError: 'charmap' codec can't decode byte 0x9d in position 1245: character maps to <undefined>`.

**Root cause:**
Mặc định trên hệ điều hành Windows, khi gọi hàm `open(file_path)` mà không truyền tham số `encoding`, Python sẽ sử dụng bảng mã mặc định của hệ thống (thường là CP1252 hoặc CP1258). Tuy nhiên, các file trace sinh ra từ các câu hỏi tiếng Việt chứa nhiều ký tự Unicode có dấu (UTF-8). Khi đọc các file này bằng bảng mã Windows mặc định, Python không thể giải mã các byte tiếng Việt và gây crash chương trình.

**Cách sửa:**
Tôi đã rà soát toàn bộ các hàm đọc và ghi file trong `eval_trace.py` (cũng như trong `graph.py` khi ghi trace) và thêm tham số bắt buộc `encoding="utf-8"` vào tất cả các lời gọi hàm `open()`. Ngoài ra, tôi hướng dẫn nhóm luôn chạy python với cờ `-X utf8` trên Windows để cưỡng chế UTF-8 toàn hệ thống.

**Bằng chứng trước/sau:**
*Trước khi sửa:* Crash chương trình khi phân tích trace file thứ hai: `UnicodeDecodeError`.
*Sau khi sửa (từ log chạy thành công của task-680):*
```
✅ Done. 15 / 15 succeeded.
📊 Trace Analysis:
  total_traces: 15
  routing_distribution:
    retrieval_worker: 8/15 (53%)
    policy_tool_worker: 7/15 (46%)
  avg_confidence: 0.579
  avg_latency_ms: 3328
```
Chương trình chạy hoàn tất trơn tru, hiển thị đầy đủ kết quả tiếng Việt.

---

## 4. Tôi tự đánh giá đóng góp của mình (100–150 từ)

**Tôi làm tốt nhất ở điểm nào?**
Tôi đã thiết kế hệ thống báo cáo so sánh tự động rất chi tiết và giải quyết dứt điểm các lỗi Unicode trên môi trường Windows, giúp việc chấm điểm và kiểm thử của nhóm diễn ra trơn tru.

**Tôi làm chưa tốt hoặc còn yếu ở điểm nào?**
Tôi chưa tự động hóa việc điền trực tiếp các con số thống kê từ file `eval_report.json` vào các tài liệu markdown, vẫn phải thực hiện sao chép thủ công.

**Nhóm phụ thuộc vào tôi ở đâu?**
Nhóm phụ thuộc vào script `eval_trace.py` của tôi để nộp file kết quả `grading_run.jsonl`. Nếu script của tôi lỗi, nhóm sẽ không thể nộp bài và nhận điểm grading.

**Phần tôi phụ thuộc vào thành viên khác:**
Tôi phụ thuộc vào Trần Thị B và Lê Văn C viết các worker sinh ra đúng định dạng log JSON để hàm phân tích của tôi không bị lỗi khi bóc tách.

---

## 5. Nếu có thêm 2 giờ, tôi sẽ làm gì? (50–100 từ)

Tôi sẽ viết thêm một đoạn mã Python tự động xuất các biểu đồ trực quan (như biểu đồ cột so sánh độ trễ, biểu đồ tròn phân phối định tuyến) ra định dạng hình ảnh PNG và tự động nhúng chúng vào báo cáo `group_report.md` để báo cáo chuyên nghiệp hơn.
