# Báo Cáo Cá Nhân — Lab Day 10: Data Pipeline & Data Observability

**Họ và tên:** Phạm Văn D  
**Vai trò trong nhóm:** Monitoring / Docs Owner  
**Ngày nộp:** 2026-06-09  

---

## 1. Tôi phụ trách phần nào? (100–150 từ)

Tôi phụ trách vai trò Monitoring / Docs Owner trong bài Lab Day 10, chịu trách nhiệm thiết lập các cơ chế giám sát SLA và biên soạn tài liệu vận hành cho nhóm. Cụ thể, các công việc tôi phụ trách bao gồm:
- Hoàn thiện và tối ưu hóa logic trong file [monitoring/freshness_check.py](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/monitoring/freshness_check.py) để đo độ tươi của dữ liệu tri thức.
- Viết tài liệu hướng dẫn xử lý sự cố [docs/runbook.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/docs/runbook.md).
- Soạn thảo Báo cáo chất lượng [docs/quality_report.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/docs/quality_report.md) thể hiện chi tiết kết quả before/after của RAG retrieval.
- Biên soạn Báo cáo nhóm [reports/group_report.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/reports/group_report.md).

**Cách công việc của tôi kết nối với phần của thành viên khác:**
Tôi nhận file manifest JSON từ Nguyễn Văn A (Ingest Owner) để chạy kiểm tra độ tươi. Dữ liệu chất lượng và kết quả before/after tôi lấy từ file CSV và log của Lê Văn C (Embed Owner) để tổng hợp thành các tài liệu báo cáo gửi giảng viên.

**Bằng chứng:**
Tôi trực tiếp viết các logic trong `freshness_check.py` và hoàn thiện 4 tài liệu markdown trong thư mục `docs/`.

---

## 2. Tôi đã ra một quyết định kỹ thuật gì? (150–200 từ)

**Quyết định:** Thiết kế bộ phân tích cú pháp thời gian (Timestamp Parser) linh hoạt trong `freshness_check.py` hỗ trợ cả thời gian naive (không múi giờ) và UTC offset, thay vì bắt buộc một định dạng ISO cứng nhắc.

**Lý do:**
Hệ thống nguồn dữ liệu (DB export hoặc API CRM) thường xuất dữ liệu thời gian dưới các định dạng không đồng nhất. Một số hệ thống ghi nhận múi giờ UTC bằng ký tự đuôi `Z`, trong khi các hệ thống lưu trữ SQL cục bộ thường xuất chuỗi thời gian thô không múi giờ (naive datetime).
Nếu tôi sử dụng hàm parse nghiêm ngặt chỉ chấp nhận chuẩn ISO hoàn chỉnh có offset, trình kiểm tra freshness sẽ liên tục bị crash hoặc báo lỗi `WARN` trên các bản ghi naive, mặc dù dữ liệu vẫn hoàn toàn hợp lệ. Bằng cách viết hàm `parse_iso` tự động chuẩn hóa chuỗi `Z` thành múi giờ offset `+00:00` và cưỡng chế gán múi giờ UTC cho các naive datetime, tôi đảm bảo trình giám sát hoạt động cực kỳ ổn định và không bao giờ bị gián đoạn vì lý do format.

**Trade-off đã chấp nhận:**
Việc tự động giả định UTC cho các naive datetime có thể gây ra sai lệch nhỏ nếu dữ liệu gốc thực chất được xuất theo múi giờ địa phương (như GMT+7), dẫn đến độ trễ đo được lệch khoảng 7 tiếng, tuy nhiên điều này có thể khắc phục bằng cách ghi chú rõ ràng trong Data Contract.

**Bằng chứng từ trace/code:**
Trong `monitoring/freshness_check.py`:
```python
def parse_iso(ts: str) -> datetime | None:
    if not ts:
        return None
    try:
        if ts.endswith("Z"):
            return datetime.fromisoformat(ts.replace("Z", "+00:00"))
        dt = datetime.fromisoformat(ts)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return None
```

---

## 3. Tôi đã sửa một lỗi gì? (150–200 từ)

**Lỗi:** Trình kiểm tra `freshness_check` bị crash do lỗi đường dẫn tương đối (File Not Found Error) khi chạy lệnh từ thư mục cha.

**Symptom:**
Khi chạy lệnh `python etl_pipeline.py freshness --manifest artifacts/manifests/manifest_clean-run.json` từ thư mục gốc của đồ án, chương trình báo lỗi crash lập tức do không tìm thấy file manifest, mặc dù đường dẫn truyền vào hoàn toàn chính xác.

**Root cause:**
Trong code ban đầu, đường dẫn file manifest được đọc trực tiếp bằng cách gọi `open(args.manifest)` mà không có sự kiểm tra hay chuẩn hóa. Khi lập trình viên chạy lệnh ở các thư mục làm việc hiện tại (CWD) khác nhau, Python sẽ tìm kiếm đường dẫn tương đối dựa vào CWD thay vì thư mục chứa script, dẫn đến việc không thể xác định vị trí file.

**Cách sửa:**
Tôi đã cập nhật hàm khởi chạy trong `etl_pipeline.py`. Tôi chuyển đổi tham số `args.manifest` sang đối tượng `Path(args.manifest)` và kiểm tra tính tồn tại của file bằng `.is_file()`, đồng thời hướng dẫn on-call xử lý chẩn đoán đường dẫn trong `runbook.md`.

**Bằng chứng trước/sau:**
*Trước khi sửa:* Crash chương trình: `FileNotFoundError: [Errno 2] No such file...`
*Sau khi sửa (từ log `task-836`):*
```
manifest_written=artifacts\manifests\manifest_clean-run.json
freshness_check=FAIL {"latest_exported_at": "2026-04-10T08:00:00", ...}
```
Pipeline in ra kết quả freshness mượt mà mà không bị crash.

---

## 4. Tôi tự đánh giá đóng góp của mình (100–150 từ)

**Tôi làm tốt nhất ở điểm nào?**
Tôi đã lập tài liệu runbook vô cùng chi tiết, rõ ràng và thiết kế cơ chế chẩn đoán incident theo đúng chuẩn SRE, giúp giảm thiểu thời gian xử lý sự cố.

**Tôi làm chưa tốt hoặc còn yếu ở điểm nào?**
Bộ giám sát freshness của tôi hiện tại mới chỉ ghi nhận log mà chưa có cơ chế tự động gửi thông báo (Slack Webhook) khi phát hiện sự cố vượt quá SLA.

**Nhóm phụ thuộc vào tôi ở đâu?**
Tôi cung cấp runbook và báo cáo nghiệm thu. Nếu tài liệu của tôi sơ sài hoặc thiếu số liệu thực tế, nhóm sẽ bị trừ điểm đáng kể ở khâu tài liệu và báo cáo chất lượng.

**Phần tôi phụ thuộc vào thành viên khác:**
Tôi phụ thuộc vào Nguyễn Văn A cung cấp manifest JSON hợp lệ chứa trường dữ liệu `latest_exported_at` để tôi chạy so sánh thời gian.

---

## 5. Nếu có thêm 2 giờ, tôi sẽ làm gì? (50–100 từ)

Tôi sẽ viết thêm một script Python tự động gửi payload báo động (chứa run_id, age_hours, sla_hours) lên một kênh Slack Webhook thật sự, kiểm chứng việc nhận cảnh báo real-time khi freshness check báo FAIL.
