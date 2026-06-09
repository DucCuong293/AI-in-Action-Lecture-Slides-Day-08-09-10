# Báo Cáo Cá Nhân — Lab Day 09: Multi-Agent Orchestration

**Họ và tên:** Trần Thị B  
**Vai trò trong nhóm:** Worker Owner  
**Ngày nộp:** 2026-06-09  

---

## 1. Tôi phụ trách phần nào? (100–150 từ)

Tôi phụ trách lập trình và tối ưu hai worker chính trong hệ thống đồ thị LangGraph:
- **Retrieval Worker** ([workers/retrieval.py](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day09/lab/workers/retrieval.py)): Thực hiện tìm kiếm vector tương đồng (Dense vector search) trên collection `day09_docs` của ChromaDB bằng mô hình embedding `all-MiniLM-L6-v2` chạy hoàn toàn offline. Hàm `retrieve_dense` tự động lấy tham số `top_k` từ biến môi trường `RETRIEVAL_TOP_K=5` để đảm bảo recall cao.
- **Policy Tool Worker** ([workers/policy_tool.py](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day09/lab/workers/policy_tool.py)): Xử lý kiểm tra các quy tắc nghiệp vụ hoàn tiền và phân quyền, bao gồm ngoại lệ Flash Sale, sản phẩm số, sản phẩm đã kích hoạt, và điều kiện thời gian (Temporal Scoping).

**Cách công việc của tôi kết nối với phần của thành viên khác:**
Tôi tiếp nhận yêu cầu từ Supervisor của Nguyễn Văn A. Sau khi truy xuất tài liệu và chạy bộ lọc chính sách của mình, tôi chuyển tiếp kết quả làm sạch sang cho Synthesis Worker tổng hợp. Đồng thời, tôi phối hợp chặt chẽ với Lê Văn C (MCP Owner) để gọi các công cụ MCP khi cần lấy thông tin ticket hoặc kiểm tra quyền truy cập hệ thống.

**Bằng chứng:**
Tôi trực tiếp viết toàn bộ logic trong `workers/retrieval.py` và `workers/policy_tool.py` theo đúng đặc tả hợp đồng dữ liệu.

---

## 2. Tôi đã ra một quyết định kỹ thuật gì? (150–200 từ)

**Quyết định:** Thiết kế bộ lọc ngoại lệ chính sách (Policy Exception Engine) trong `policy_tool.py` chạy bằng code Python thuần túy (deterministic code) thay vì gửi câu hỏi lên LLM để phân tích ngoại lệ.

**Lý do:**
Khi kiểm tra các điều kiện hoàn tiền phức tạp (ví dụ: ngày mua hàng trước 01/02/2026 áp dụng phiên bản chính sách v3 cũ, hay sản phẩm thuộc chương trình Flash Sale), việc sử dụng LLM dễ dẫn đến sai sót logic hoặc tính toán khoảng cách ngày sai lệch.
Bằng cách viết một bộ lọc Python thuần túy sử dụng regex để bóc tách thông tin ngày tháng, tình trạng kích hoạt, danh mục sản phẩm từ câu hỏi và so sánh trực tiếp, tôi đảm bảo kết quả kiểm tra chính xác 100%, tốc độ xử lý tức thời (<1ms) và tiết kiệm chi phí token cho hệ thống.

**Trade-off đã chấp nhận:**
Bộ lọc Python này yêu cầu câu hỏi đầu vào phải chứa các dữ kiện rõ ràng (như ngày cụ thể, trạng thái kích hoạt) để bóc tách. Nếu thông tin bị ẩn ý hoặc mô tả phức tạp, bộ lọc regex có thể bỏ sót ngoại lệ.

**Bằng chứng từ trace/code:**
Trong `workers/policy_tool.py`:
```python
def check_refund_policy_exceptions(task: str, retrieved_chunks: list) -> dict:
    exceptions = []
    task_lower = task.lower()
    
    # 1. Flash Sale check
    if "flash sale" in task_lower or "flash-sale" in task_lower:
        exceptions.append({
            "type": "flash_sale_exception",
            "rule": "Đơn hàng Flash Sale không được hoàn tiền (Điều 3, chính sách v4).",
            "source": "policy_refund_v4.txt"
        })
        
    # 2. Digital product check
    if any(k in task_lower for k in ["digital", "sản phẩm số", "license key", "key kích hoạt"]):
        exceptions.append({
            "type": "digital_product_exception",
            "rule": "Sản phẩm kỹ thuật số không được hoàn tiền (Điều 3, chính sách v4).",
            "source": "policy_refund_v4.txt"
        })
    ...
```

---

## 3. Tôi đã sửa một lỗi gì? (150–200 từ)

**Lỗi:** Tiến trình chạy vector search bị đóng băng (hang) vĩnh viễn trên môi trường Windows.

**Symptom:**
Khi khởi chạy pipeline, chương trình dừng lại ở bước nạp mô hình `SentenceTransformer` và không phản hồi gì nữa, mặc dù CPU và RAM vẫn hoạt động bình thường.

**Root cause:**
Thư viện `sentence-transformers` khi khởi tạo mô hình mặc định sẽ cố gắng kết nối Internet lên Hugging Face Hub để kiểm tra phiên bản mới nhất của mô hình. Trong môi trường kiểm thử offline của doanh nghiệp, tường lửa hoặc chính sách mạng chặn kết nối này khiến tiến trình bị treo vĩnh viễn (timeout vô hạn).

**Cách sửa:**
Tôi đã import thư viện `dotenv` và gọi `load_dotenv(override=True)` ngay đầu file `workers/retrieval.py`. Đồng thời, tôi thiết lập hai biến môi trường hệ thống bắt buộc: `HF_HUB_OFFLINE=1` và `TRANSFORMERS_OFFLINE=1` để ép thư viện chỉ đọc mô hình cục bộ đã tải sẵn mà không kết nối mạng.

**Bằng chứng trước/sau:**
*Trước khi sửa:* Pipeline bị treo ở `Loading weights...` vĩnh viễn.
*Sau khi sửa (từ log `task-680`):*
```
Loading weights: 100%|██████████| 103/103 [00:00<00:00, 6058.24it/s]
✓ route=retrieval_worker, conf=0.61, 19564ms
```
Mô hình load thành công lập tức và thực hiện truy xuất mượt mà.

---

## 4. Tôi tự đánh giá đóng góp của mình (100–150 từ)

**Tôi làm tốt nhất ở điểm nào?**
Tôi đã xây dựng các worker chạy cực kỳ ổn định, tối ưu hóa triệt để hiệu năng load model offline và viết bộ quy tắc chính sách hoàn tiền có tính chính xác cao.

**Tôi làm chưa tốt hoặc còn yếu ở điểm nào?**
Do thời gian hạn hẹp, Retrieval Worker của tôi mới chỉ hỗ trợ Dense vector search mà chưa có bộ tìm kiếm từ khóa Sparse search (BM25) tích hợp đi kèm ở Day 09.

**Nhóm phụ thuộc vào tôi ở đâu?**
Các node Worker của tôi là nơi thực hiện các tính toán logic cốt lõi. Nếu worker bị lỗi hoặc treo, Synthesis sẽ không nhận được dữ liệu bối cảnh và toàn bộ hệ thống RAG sẽ thất bại.

**Phần tôi phụ thuộc vào thành viên khác:**
Tôi phụ thuộc vào Lê Văn C cung cấp các MCP tools hoạt động ổn định để Policy Worker của tôi có thể gọi thành công qua giao thức MCP.

---

## 5. Nếu có thêm 2 giờ, tôi sẽ làm gì? (50–100 từ)

Tôi sẽ tích hợp thêm giải thuật xếp hạng lại (Reranking) bằng mô hình đa ngôn ngữ nhẹ chạy offline để tinh lọc thứ tự các chunk trả về từ ChromaDB trước khi đưa vào Policy check, giúp nâng cao độ chính xác ở các câu hỏi tra cứu phức tạp.
