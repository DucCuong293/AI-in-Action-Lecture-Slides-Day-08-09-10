# Báo Cáo Cá Nhân — Lab Day 10: Data Pipeline & Data Observability

**Họ và tên:** Trần Thị B  
**Vai trò trong nhóm:** Cleaning & Quality Owner  
**Ngày nộp:** 2026-06-09  

---

## 1. Tôi phụ trách phần nào? (100–150 từ)

Tôi đảm nhiệm vai trò Cleaning & Quality Owner, chịu trách nhiệm xây dựng bộ quy tắc làm sạch dữ liệu và thiết lập bộ kiểm tra chất lượng tri thức. Các phần tôi trực tiếp lập trình bao gồm:
- Mở rộng file [transform/cleaning_rules.py](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/transform/cleaning_rules.py) với 3 quy tắc làm sạch mới: Loại bỏ ký tự điều khiển/BOM, chuẩn hóa khoảng trắng thừa và chuẩn hóa email về dạng chữ thường.
- Lập trình cơ chế tải Date Cutoff động từ file contract YAML để lọc bỏ chính sách HR cũ.
- Triển khai 3 Expectations mới (`no_empty_exported_at`, `chunk_max_length_1000`, `no_malformed_emails`) trong [quality/expectations.py](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/quality/expectations.py) với các mức độ cảnh báo (warn/halt) rõ ràng.
- Hoàn thiện tài liệu [docs/data_contract.md](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/docs/data_contract.md) và file cấu hình [contracts/data_contract.yaml](file:///e:/VinUni/Lab/AI%20in%20Action%20%E2%80%94%20Lecture%20Slides%20Day%2008%20%C2%B7%2009%20%C2%B7%2010/Lecture-Day-08-09-10/day10/lab/contracts/data_contract.yaml).

**Cách công việc của tôi kết nối với phần của thành viên khác:**
Tôi tiếp nhận danh sách bản ghi thô từ Nguyễn Văn A. Sau khi chạy bộ lọc làm sạch và chạy suite kiểm tra chất lượng, tôi chuyển giao dữ liệu sạch dạng CSV cho Lê Văn C để nạp vào ChromaDB, đồng thời cung cấp số liệu quarantine để phục vụ viết báo cáo của Phạm Văn D.

**Bằng chứng:**
Tôi trực tiếp viết các rule `_strip_control_characters`, `_normalize_whitespace`, `_normalize_emails` và logic validate E7, E8, E9.

---

## 2. Tôi đã ra một quyết định kỹ thuật gì? (150–200 từ)

**Quyết định:** Nạp ngày giới hạn hiệu lực (Date Cutoff) của chính sách HR động từ file `contracts/data_contract.yaml` thay vì hard-code chuỗi ngày `"2026-01-01"` trong code Python.

**Lý do:**
Việc hard-code các mốc thời gian nghiệp vụ trực tiếp trong logic code là cực kỳ nguy hiểm và thiếu tính bảo trì. Khi doanh nghiệp chuyển giao sang năm tài chính mới hoặc áp dụng phiên bản chính sách mới, lập trình viên sẽ phải mở mã nguồn để tìm kiếm và sửa đổi trực tiếp các chuỗi ngày tháng, rất dễ bỏ sót hoặc gây lỗi conflict code khi merge.
Bằng cách đọc cấu hình động thông qua thư viện `PyYAML` trỏ vào trường `policy_versioning.hr_leave_min_effective_date` của file contract, tôi tách biệt hoàn toàn giữa cấu hình nghiệp vụ (Data Contract) và logic vận hành (Code). Khi cần thay đổi mốc thời gian lọc, nhóm vận hành chỉ cần cập nhật file YAML mà không cần đụng vào code.

**Trade-off đã chấp nhận:**
Pipeline sẽ tốn thêm một chút tài nguyên đĩa và thời gian nhỏ (~2ms) để đọc và parse file YAML ở mỗi lượt chạy, nhưng đây là chi phí hoàn toàn xứng đáng để đổi lấy tính sạch sẽ và linh hoạt của hệ thống.

**Bằng chứng từ trace/code:**
Trong `transform/cleaning_rules.py`:
```python
def _get_hr_leave_cutoff() -> str:
    try:
        contract_path = Path(__file__).resolve().parent.parent / "contracts" / "data_contract.yaml"
        if contract_path.is_file():
            with contract_path.open("r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                cutoff = data.get("policy_versioning", {}).get("hr_leave_min_effective_date")
                if cutoff:
                    return str(cutoff).strip()
    except Exception:
        pass
    return "2026-01-01"
```

---

## 3. Tôi đã sửa một lỗi gì? (150–200 từ)

**Lỗi:** Expectation kiểm tra email malformed (`no_malformed_emails`) liên tục báo động giả (False Positive) trên dữ liệu văn bản thông thường.

**Symptom:**
Khi chạy thử nghiệm, mặc dù email trong văn bản hoàn toàn hợp lệ (ví dụ: `techlead@company.com.`), expectation vẫn đánh giá là FAIL và in ra cảnh báo có email malformed.

**Root cause:**
Tôi đã tách văn bản thành các từ bằng hàm `text.split()` và chạy regex kiểm tra trực tiếp. Tuy nhiên, trong văn bản tự nhiên, email thường đứng ở cuối câu và đi liền với các dấu câu như dấu chấm (`.`), dấu phẩy (`,`), hoặc nằm trong dấu ngoặc đơn `(techlead@company.com)`. Trình so khớp regex nghiêm ngặt sẽ coi cả dấu chấm ở đuôi là một phần của email, dẫn đến việc đánh giá email sai cú pháp do chứa ký tự đặc biệt ở cuối.

**Cách sửa:**
Tôi đã thêm bước làm sạch từ trước khi validate: sử dụng hàm `.strip(".,;:?!()[]{}'\"")` để bóc tách toàn bộ các dấu câu bao quanh email ra trước khi chạy regex so khớp.

**Bằng chứng trước/sau:**
*Trước khi sửa:* Cảnh báo `malformed_emails_count=1: ['techlead@company.com.']`
*Sau khi sửa (từ log `task-906`):*
```
expectation[no_malformed_emails] OK (warn) :: malformed_emails_count=0: []
```
Expectation chạy chính xác, không còn báo động giả.

---

## 4. Tôi tự đánh giá đóng góp của mình (100–150 từ)

**Tôi làm tốt nhất ở điểm nào?**
Tôi đã thiết kế bộ quy tắc làm sạch văn bản mạnh mẽ, giúp nâng cao chất lượng embedding và thiết lập chất lượng kiểm duyệt chặt chẽ, ngăn ngừa triệt để dữ liệu rác đi vào database.

**Tôi làm chưa tốt hoặc còn yếu ở điểm nào?**
Mặc dù tôi đã normalize khoảng trắng nhưng chưa xử lý chuẩn hóa font chữ hoặc dấu tiếng Việt dạng tổ hợp/dựng sẵn, điều này có thể gây sai lệch nhỏ khi so khớp vector.

**Nhóm phụ thuộc vào tôi ở đâu?**
Các rules làm sạch và expectations của tôi quyết định dữ liệu có được phép nạp hay không. Nếu code của tôi bị crash hoặc viết sai logic validate, pipeline sẽ bị Halt oan hoặc nạp dữ liệu bẩn.

**Phần tôi phụ thuộc vào thành viên khác:**
Tôi cần Nguyễn Văn A truyền đúng định dạng bảng thô đầu vào và Lê Văn C nạp dữ liệu sạch vào ChromaDB một cách idempotent.

---

## 5. Nếu có thêm 2 giờ, tôi sẽ làm gì? (50–100 từ)

Tôi sẽ tích hợp thêm thư viện Great Expectations thực tế thay vì dùng custom class để tận dụng các hàm kiểm tra phân phối dữ liệu (data distribution checking) mạnh mẽ của thư viện, giúp phát hiện hiện tượng lệch phân phối (data skew) tốt hơn.
