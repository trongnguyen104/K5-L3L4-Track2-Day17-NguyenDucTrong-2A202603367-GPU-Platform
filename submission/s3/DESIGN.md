# <Tên ứng dụng của bạn>

> Định dạng tự do. File này chỉ là gợi ý. Bạn có thể nộp `DESIGN.pdf`, slide, ảnh sơ đồ vẽ tay hoặc notebook. Điều bắt buộc là trả lời được 8 câu hỏi bên dưới và các con số phải khớp với `design.yaml`.

## 1. Ứng dụng và tải
Tên ứng dụng: Hệ thống HVAC tối ưu tiện nghi nhiệt và năng lượng sử dụng XGBoost + DQN.

Các thông tin thiết kế đã xác nhận:
- XGBoost dự đoán nhiệt độ trong nhà ở bước tiếp theo.
- DQN sử dụng trạng thái môi trường và thông tin dự đoán để lựa chọn hành động.
- Hành động gồm bật/tắt điều hòa, cài nhiệt độ 18–30°C và đóng/mở cửa sổ.
- Mục tiêu cân bằng tiện nghi nhiệt và năng lượng tiêu thụ.
- Dữ liệu đầu vào: ASHRAE Global Building Occupant Behavior.
- Kiến trúc mục tiêu: điều khiển tập trung cho tòa nhà nhiều tầng; xử lý dữ liệu từng phòng rồi tổng hợp trạng thái toàn tòa nhà.
- Một cặp XGBoost + DQN dùng chung, đầu ra dự kiến gồm hành động riêng cho từng phòng.
- Kiến trúc nhiều phòng là mục tiêu mở rộng, chưa phải chức năng đã kiểm thử hoàn chỉnh.
## 2. Nút thắt nằm ở đâu, và bạn biết bằng cách nào
- Telemetry ingestion: Đo thời gian nhận và xử lý request
- XGBoost inference: Đo latency và throughput khi tăng số request
DQN inference: Profile thời gian suy luận và mức sử dụng tài nguyên
## 3. Sizing
| Service                  | Tier | Load share | Per-replica RPS | Latency (s) | Target utilization |
|--------------------------|------|------------|-----------------|-------------|--------------------|
| telemetry-ingestion      | 1.0  | Chưa đo    | Chưa đo         | Chưa đo     | 0.7 (giả định thiết kế) |
| hvac-inference-control   | 1.0  | Chưa đo    | Chưa đo         | Chưa đo     | 0.7 (giả định thiết kế) |
## 4. Kiến trúc (vẽ đi)
![diagram](mermaid-diagram.png)
## 5. GPU: loại nào, bao nhiêu, chia sẻ thế nào
- Telemetry ingestion: CPU.
- XGBoost inference: benchmark CPU trước.
- DQN inference: benchmark CPU trước, sau đó mới so sánh GPU nếu mô hình và tải thực tế đủ lớn.
- GPU sharing: chưa cần đặt MIG hoặc GPU partition khi chưa có số đo chứng minh nhu cầu.
## 6. Manifest (đặt trong manifests/)
## 7. Khi nó hỏng
| Failure mode           | Detection                                              | Response đề xuất                                      |
|------------------------|--------------------------------------------------------|-------------------------------------------------------|
| Sensor data invalid    | Giá trị thiếu, sai định dạng hoặc ngoài phạm vi hợp lý | Loại bỏ dữ liệu lỗi, không đưa vào trạng thái điều khiển |
| Model inference failure | Timeout, exception hoặc model không nạp được          | Đánh dấu replica không sẵn sàng, thử replica khác     |
| Invalid DQN action     | Nhiệt độ ngoài 18–30°C hoặc action không hợp lệ        | Từ chối action, áp dụng giới hạn an toàn              |
## 8. Chi phí và một phương án rẻ hơn
| Phương án       | Ưu điểm                                      | Hạn chế                              |
|-----------------|----------------------------------------------|--------------------------------------|
| CPU-only        | Chi phí thấp, triển khai đơn giản            | Phải đo latency inference            |
| GPU chuyên dụng | Có thể tăng tốc mô hình phù hợp              | Chi phí cao, GPU có thể nhàn rỗi     |
| GPU dùng chung  | Tận dụng tài nguyên của workload khác        | Cạnh tranh GPU, latency khó dự đoán  |

Phương án rẻ hơn cần nêu: chạy telemetry và inference trên CPU, chỉ cân nhắc GPU khi benchmark cho thấy CPU không đáp ứng p95 SLO 5 giây.