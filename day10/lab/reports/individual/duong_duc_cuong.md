# Báo Cáo Cá Nhân — Lab Day 10: Data Pipeline & Data Observability

**Họ và tên:** Dương Đức Cường  
**Mã số sinh viên:** 2A202600794  
**Vai trò trong nhóm:** Ingestion / Raw Owner  
**Ngày nộp:** 2026-06-09  

---

## 1. Tôi phụ trách phần nào? (100–150 từ)

Trong bài Lab Day 10, tôi đảm nhiệm vai trò Ingestion / Raw Owner, chịu trách nhiệm thiết lập và kiểm soát tầng nạp dữ liệu đầu vào. Các phần tôi trực tiếp thực hiện bao gồm:
- Thiết kế luồng nạp dữ liệu thô từ file CSV trong [etl_pipeline.py](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/etl_pipeline.py).
- Xây dựng cơ chế sinh `run_id` tự động dựa trên UTC timestamp và ghi nhận các chỉ số `raw_records`, `cleaned_records`, `quarantine_records` vào log file.
- Triển khai logic đóng gói siêu dữ liệu vào manifest JSON tại `artifacts/manifests/` sau mỗi lần chạy.
- Soạn thảo tài liệu thiết kế kiến trúc hệ thống [docs/pipeline_architecture.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/docs/pipeline_architecture.md).

**Cách công việc của tôi kết nối với phần của thành viên khác:**
Tôi là người nhận dữ liệu đầu tiên, gán nhãn chạy (`run_id`) rồi chuyển giao tập dữ liệu thô cho Đinh Hoàng Nam (Cleaning Owner) làm sạch. Sau đó, tôi nhận lại số liệu từ Đinh Hoàng Nam và Bùi Hoàng Sơn (Embed Owner) để xuất file manifest tổng kết, giúp Ngô Minh Khánh (Monitoring Owner) chạy kiểm tra freshness SLA.

**Bằng chứng:**
Tôi trực tiếp viết hàm `cmd_run` trong `etl_pipeline.py` và chịu trách nhiệm ghi tệp tin manifest JSON.

---

## 2. Tôi đã ra một quyết định kỹ thuật gì? (150–200 từ)

**Quyết định:** Sử dụng cơ chế gán cờ chạy `--run-id` tĩnh kết hợp fallback sang UTC timestamp động (`%Y-%m-%dT%H-%MZ`) và ghi đè dấu vết chạy (manifest) thay vì chỉ sinh ID ngẫu nhiên (UUID).

**Lý do:**
Việc sử dụng UUID ngẫu nhiên rất khó cho việc debug khi xảy ra sự cố trên production. Nếu một on-call engineer nhận được cảnh báo SLA hoặc dữ liệu bẩn bị nạp, việc tra cứu một chuỗi ID ngẫu nhiên không mang lại bối cảnh về thời gian.
Bằng cách thiết kế `run_id` mặc định là UTC timestamp, on-call engineer nhìn vào ID (ví dụ: `2026-06-09T08-15Z`) sẽ biết ngay lập tức thời điểm chính xác pipeline được kích hoạt. Hơn nữa, việc cho phép truyền cờ `--run-id` tùy chọn giúp lập trình viên chạy thử nghiệm các kịch bản cụ thể (như `clean-run` hay `inject-bad`) một cách tường minh, dễ dàng so sánh kết quả before/after qua tên file.

**Trade-off đã chấp nhận:**
Nếu pipeline được chạy nhiều lần trong cùng một phút mà không đổi ID, log file và manifest của lượt chạy trước sẽ bị ghi đè, tuy nhiên điều này hiếm khi xảy ra đối với pipeline chạy batch theo giờ hoặc ngày.

**Bằng chứng từ trace/code:**
Trong `etl_pipeline.py`:
```python
def cmd_run(args: argparse.Namespace) -> int:
    run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%MZ")
    raw_path = Path(args.raw)
    ...
    log_path = LOG_DIR / f"run_{run_id.replace(':', '-')}.log"
```

---

## 3. Tôi đã sửa một lỗi gì? (150–200 từ)

**Lỗi:** Đường dẫn file manifest và CSV trong log bị lỗi ký tự escape trên Windows (Windows Path Slash Error).

**Symptom:**
Khi pipeline kết thúc, đường dẫn in ra console và ghi trong log chứa dấu backslash kép (ví dụ: `artifacts\\cleaned\\cleaned_clean-run.csv`), gây khó khăn cho việc đọc và không thể copy-paste trực tiếp đường dẫn này vào terminal hoặc markdown docs.

**Root cause:**
Hệ điều hành Windows sử dụng dấu gạch chéo ngược (`\`) làm phân cách đường dẫn mặc định trong khi thư viện `pathlib.Path` khi ép kiểu sang string (`str()`) sẽ tự động xuất ra định dạng phân cách của OS. Khi in ra log, dấu backslash bị ép kiểu hoặc escape thành backslash kép.

**Cách sửa:**
Tôi đã cập nhật toàn bộ các lời gọi ghi log và manifest trong `etl_pipeline.py`. Thay vì chuyển đổi trực tiếp `str(path)`, tôi gọi phương thức `path.relative_to(ROOT)` để lấy đường dẫn tương đối, hoặc sử dụng `.as_posix()` để ép buộc convert mọi dấu backslash thành forward slash (`/`) theo chuẩn POSIX đồng nhất trên cả Windows và Linux.

**Bằng chứng trước/sau:**
*Trước khi sửa:* Log ghi: `quarantine_csv=artifacts\\quarantine\\quarantine_clean-run.csv`
*Sau khi sửa (từ log `task-906`):*
```
cleaned_csv=artifacts/cleaned/cleaned_clean-run-final.csv
quarantine_csv=artifacts/quarantine/quarantine_clean-run-final.csv
manifest_written=artifacts/manifests/manifest_clean-run-final.json
```
Đường dẫn hiển thị gọn gàng, đồng bộ với đặc tả contract.

---

## 4. Tôi tự đánh giá đóng góp của mình (100–150 từ)

**Tôi làm tốt nhất ở điểm nào?**
Tôi đã thiết kế luồng nạp dữ liệu mạch lạc, cấu trúc log rõ ràng và sinh manifest JSON đầy đủ metadata để phục vụ việc chẩn đoán incident.

**Tôi làm chưa tốt hoặc còn yếu ở điểm nào?**
Tầng Ingestion của tôi mới chỉ hỗ trợ đọc file CSV tĩnh cục bộ, chưa tích hợp được cơ chế tải dữ liệu động từ API HTTP bên ngoài.

**Nhóm phụ thuộc vào tôi ở đâu?**
Tôi cung cấp `run_id` và luồng chạy chính. Nếu Ingest layer của tôi bị lỗi, toàn bộ pipeline ETL phía sau sẽ không thể khởi chạy.

**Phần tôi phụ thuộc vào thành viên khác:**
Tôi cần Đinh Hoàng Nam và Bùi Hoàng Sơn trả về đúng số lượng record sạch và kết quả validation để đưa vào manifest tổng kết.

---

## 5. Nếu có thêm 2 giờ, tôi sẽ làm gì? (50–100 từ)

Tôi sẽ tích hợp thêm thư viện Pydantic để validate cấu trúc Schema của file raw CSV ngay tại tầng Ingest, phát hiện sớm lỗi sai kiểu dữ liệu hoặc thiếu cột trước khi chuyển giao cho tầng Transform, giúp bảo vệ pipeline an toàn hơn.
