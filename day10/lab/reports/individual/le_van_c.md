# Báo Cáo Cá Nhân — Lab Day 10: Data Pipeline & Data Observability

**Họ và tên:** Lê Văn C  
**Vai trò trong nhóm:** Embed & Idempotency Owner  
**Ngày nộp:** 2026-06-09  

---

## 1. Tôi phụ trách phần nào? (100–150 từ)

Tôi đảm nhiệm vai trò Embed & Idempotency Owner, chịu trách nhiệm lưu trữ và lập chỉ mục (indexing) dữ liệu vào vector store. Các nhiệm vụ tôi phụ trách chính bao gồm:
- Triển khai hàm `cmd_embed_internal` trong [etl_pipeline.py](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/etl_pipeline.py) để nạp dữ liệu sạch vào ChromaDB collection `day10_kb`.
- Thiết lập mô hình embedding offline `all-MiniLM-L6-v2` và đồng bộ cấu hình thông qua file `.env`.
- Xây dựng cơ chế dọn dẹp vector rác (`embed_prune_removed`) để đảm bảo tính nhất quán của index.
- Viết và chạy file [grading_run.py](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/grading_run.py) để phục vụ việc tự động đánh giá 3 câu hỏi của giảng viên.

**Cách công việc của tôi kết nối với phần của thành viên khác:**
Tôi nhận file CSV chứa các dòng dữ liệu sạch từ Trần Thị B (Cleaning Owner). Sau khi lập chỉ mục thành công vào ChromaDB, tôi ghi nhận thông tin `embed_upsert` và `embed_prune_removed` vào log và manifest để Nguyễn Văn A (Ingest Owner) xuất manifest hoàn thiện và Phạm Văn D (Monitoring Owner) chạy chẩn đoán before/after.

**Bằng chứng:**
Tôi trực tiếp viết các logic kết nối ChromaDB, prune vector cũ, thực hiện upsert trong `etl_pipeline.py` và viết code kiểm thử trong `grading_run.py`.

---

## 2. Tôi đã ra một quyết định kỹ thuật gì? (150–200 từ)

**Quyết định:** Áp dụng thuật toán Index Pruning (Xóa vector mồi cũ) bằng cách so sánh tập ID cũ trong DB với tập ID mới trước khi thực hiện upsert ở mỗi lượt chạy publish.

**Lý do:**
Trong các hệ thống RAG thực tế, khi một tài liệu bị sửa đổi nội dung hoặc bị loại bỏ (ví dụ: chính sách hoàn tiền 14 ngày bị sửa thành 7 ngày, hoặc chính sách nghỉ phép 10 ngày cũ bị quarantine), các chunk dữ liệu này sẽ không còn xuất hiện trong tệp kết quả của lượt chạy mới. Nếu chúng ta chỉ thực hiện upsert thông thường, các vector cũ này vẫn tồn tại lơ lửng trong database. Khi người dùng hoặc Agent thực hiện truy vấn, các vector stale này vẫn sẽ bị kéo lên trong top-k (gây ra lỗi `hits_forbidden=yes`).
Bằng cách lấy danh sách toàn bộ ID hiện có trong collection, trừ đi tập ID của lượt chạy mới, và gọi lệnh `col.delete(ids=drop)` cho tập hiệu số, tôi đảm bảo index của cơ sở dữ liệu luôn là một hình ảnh phản chiếu hoàn hảo (snapshot) của lượt chạy gần nhất.

**Trade-off đã chấp nhận:**
Việc truy vấn toàn bộ ID (`col.get()`) và so sánh tập hợp sẽ tốn thêm thời gian xử lý và CPU khi quy mô database phình to lên hàng triệu bản ghi, nhưng với quy mô tri thức của doanh nghiệp vừa và nhỏ, giải pháp này hoạt động vô cùng hiệu quả và tin cậy.

**Bằng chứng từ trace/code:**
Trong `etl_pipeline.py`:
```python
    ids = [r["chunk_id"] for r in rows]
    try:
        prev = col.get(include=[])
        prev_ids = set(prev.get("ids") or [])
        drop = sorted(prev_ids - set(ids))
        if drop:
            col.delete(ids=drop)
            log(f"embed_prune_removed={len(drop)}")
    except Exception as e:
        log(f"WARN: embed prune skip: {e}")
```

---

## 3. Tôi đã sửa một lỗi gì? (150–200 từ)

**Lỗi:** Dung lượng cơ sở dữ liệu ChromaDB phình to gấp đôi và báo lỗi trùng khóa (Duplicate Key Error) sau mỗi lượt chạy thử nghiệm pipeline.

**Symptom:**
Khi tôi chạy lại lệnh `python etl_pipeline.py run` lần thứ hai mà không thay đổi dữ liệu đầu vào, số lượng bản ghi trong collection bị nhân đôi, và đôi khi ChromaDB báo lỗi không thể chèn bản ghi do xung đột ID.

**Root cause:**
Trong code baseline ban đầu, hàm nạp dữ liệu sử dụng phương thức `col.add(ids=ids, ...)` và ID được sinh bằng hàm sinh ngẫu nhiên UUID ở mỗi lượt chạy. Do ID thay đổi ở mỗi lượt chạy mặc dù nội dung chunk giống hệt nhau, ChromaDB hiểu đó là các bản ghi mới và tiếp tục chèn vào, làm phình to DB. Khi tôi cố gắng cấu hình ID tĩnh nhưng vẫn giữ hàm `col.add()`, ChromaDB ném ra lỗi xung đột khóa chính khi chạy lại.

**Cách sửa:**
Tôi đã chuyển đổi toàn bộ hàm nạp từ `col.add` sang `col.upsert(ids=ids, ...)` và phối hợp với Trần Thị B để sinh `chunk_id` ổn định dựa trên mã băm nội dung SHA256 (`_stable_chunk_id`).

**Bằng chứng trước/sau:**
*Trước khi sửa:* DB phình to liên tục sau mỗi lần chạy lại, báo lỗi chèn trùng ID.
*Sau khi sửa (từ log `task-906`):*
```
embed_prune_removed=1
embed_upsert count=6 collection=day10_kb
```
Khi chạy lại, hệ thống tự động ghi đè và dọn dẹp bản ghi cũ, giữ nguyên số lượng 6 records trong collection mà không bị phình dung lượng.

---

## 4. Tôi tự đánh giá đóng góp của mình (100–150 từ)

**Tôi làm tốt nhất ở điểm nào?**
Tôi đã thiết kế cơ chế lưu trữ idempotent ổn định và bộ dọn dẹp vector rác hiệu quả, giúp vượt qua bài đánh giá chất lượng retrieval của giảng viên một cách xuất sắc.

**Tôi làm chưa tốt hoặc còn yếu ở điểm nào?**
Đường dẫn thư mục lưu trữ ChromaDB hiện đang lấy từ biến môi trường mặc định, chưa cấu hình sao lưu (backup) định kỳ cho database trước khi dọn dẹp.

**Nhóm phụ thuộc vào tôi ở đâu?**
Nếu Embed layer của tôi không hoạt động hoặc không prune sạch vector rác, Agent Day 09 sẽ truy xuất ra dữ liệu stale và làm thất bại toàn bộ bài kiểm tra grading.

**Phần tôi phụ thuộc vào thành viên khác:**
Tôi phụ thuộc vào Trần Thị B cung cấp tập dữ liệu sạch CSV với `chunk_id` ổn định và không chứa lỗi trùng lặp text.

---

## 5. Nếu có thêm 2 giờ, tôi sẽ làm gì? (50–100 từ)

Tôi sẽ nghiên cứu triển khai cơ chế swap alias (Blue/Green Deployment) cho Vector Store. Dữ liệu mới sẽ được embed vào một collection tạm (Staging), sau khi toàn bộ expectations pass mới thực hiện trỏ alias sang collection mới, loại bỏ hoàn toàn downtime của Agent trong lúc nạp.
