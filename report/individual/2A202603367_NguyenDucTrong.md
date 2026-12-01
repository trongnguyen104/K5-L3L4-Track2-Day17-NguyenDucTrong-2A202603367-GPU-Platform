# Báo cáo cá nhân · Lab 17

> Đổi tên file theo `MSSV_HoTen.md`, điền thông tin thật và thay các đoạn hướng dẫn bên dưới bằng phần trình bày của bạn. Không dùng AI viết báo cáo thay mình. Các link có sẵn trỏ đến nơi bạn sẽ tạo bằng chứng; kiểm tra lại trước khi nộp.

## 1. Thông tin học viên

- Họ và tên: Nguyễn Đức Trọng
- MSSV: 2A202603367
- Lớp: L3-Track2
- Email: 26ai.trongnd3@vinuni.edu.vn
- Link repo bài nộp: https://github.com/trongnguyen104/K5-L3L4-Track2-Day17-NguyenDucTrong-2A202603367-GPU-Platform
- Ngày học Day17 theo lịch lớp: 01/12/2026
- Môi trường S1 và laptop S2: S1 là Google Colab, NVIDIA Tesla T4. S2 là Laptop Windows Lenovo Ideapad, Python 3.12.10
- Nguồn S1: Số đo GPU thực tế của tôi

## 2. Tóm tắt cách làm

- S1: Profile GPU, chạy baseline, thử các cấu hình tối ưu và export kết quả.
- S2: Lưu dự đoán trước khi đo, chạy matrix 12/12, xử lý multiprocessing theo spawn, triển khai shard và queue policy.
- S3: Thiết kế ứng dụng HVAC sử dụng XGBoost + DQN, xây dựng sizing, failure modes và Kubernetes manifests.

## 3. Kết quả và bằng chứng

### S1 — GPU

| Cấu hình  | Train (img/s) | Inference (img/s) | p50 (ms) | p95 (ms) |
|-----------|--------------:|-----------------:|---------:|---------:|
| Baseline  | 655           | 1.742,96         | 3,52     | 3,96     |
| workers2  | 768           | 1.022            | 10,08    | 12,97    |
| amp       | 724           | 1.271            | 4,74     | 5,94     |
| infer_amp | 783           | 1.624            | 3,87     | 5,25     |

Dẫn đến [STACK.md](../../submission/s1/STACK.md), [OPTIMISE.md](../../submission/s1/OPTIMISE.md) và [s1.json](../../results/s1.json). Ghi tag baseline, các tag tối ưu, tag được export và đường dẫn raw benchmark/profile tương ứng.

Các cấu hình tối ưu train throughput không đồng nghĩa cải thiện inference. Ví dụ workers2 tăng train từ 655 lên 768 img/s nhưng inference giảm từ 1.742,96 xuống 1.022 img/s và p95 tăng từ 3,96 lên 12,97 ms.

### S2 — Cụm worker

**Matrix 12/12:**
| Workload | Sequential | Threads | Processes | Async |
|----------|-----------:|--------:|----------:|------:|
| W1       | 1,00×      | 0,98×   | 1,84×     | 1,01× |
| W2       | 1,00×      | 6,07×   | 2,53×     | 1,01× |
| W3       | 1,00×      | 9,04×   | 5,10×     | 7,90× |

**Scaling W1 – processes:**
| Workers | Speed-up | Efficiency |
|--------:|---------:|-----------:|
| 1       | 1,00×    | 100%       |
| 2       | 1,67×    | 84%        |
| 4       | 2,56×    | 64%        |
| 8       | 2,19×    | 27%        |

**Kết quả shard:**
- 6.000 parcels.
- 4 processes.
- 0 duplicates.
- 0 missing.
- Imbalance 1,03×.

**Queue policy, seed 13:**
| Metric            | CPU policy | Queue policy |
|-------------------|-----------:|-------------:|
| Cost              | 19.536,8   | 470,4        |
| Worker-seconds    | 206        | 245          |
| Late task-seconds | 96.654     | 1.127        |
| p95 wait          | 122 giây   | 4 giây       |
| SLO violation     | 94,0%      | 46,4%        |

Dẫn đến [dự đoán ban đầu](../../submission/s2/predictions.yaml), [FINDINGS.md](../../submission/s2/FINDINGS.md) và [s2.json](../../results/s2.json). Ghi commit lưu dự đoán trước matrix; chỉ ra bằng chứng spawn, matrix, scaling, shard và so sánh hai policy.

### S3 — Thiết kế scale

Các quyết định đã xác nhận:
- Ứng dụng HVAC dùng XGBoost + DQN.
- XGBoost dự đoán nhiệt độ trong nhà ở bước tiếp theo.
- DQN chọn hành động điều khiển.
- Dữ liệu ASHRAE.
- Tải giả định: 10 phòng, 300 giây/lần/phòng.
- Peak load: 0,06667 RPS.
- p95 SLO: 5.000 ms.
- Hai tier: telemetry-ingestion và hvac-inference-control.
- CPU-only là phương án thiết kế ban đầu.
- Kiến trúc nhiều phòng là mục tiêu mở rộng, chưa kiểm thử hoàn chỉnh.
- Đã có hai manifest: telemetry.yaml và hvac-inference.yaml.

Dẫn đến [design.yaml](../../submission/s3/design.yaml), file `DESIGN.*` thực tế và từng manifest trong `submission/s3/manifests/`. Ghi ứng dụng được chọn và vị trí trả lời tám câu hỏi. Nếu làm bonus, dẫn đến các lệnh, số đo và giải thích tương ứng.

## 4. Quyết định kỹ thuật

1. S1: Baseline được chọn vì inference throughput 1.742,96 img/s và p95 3,96 ms tốt hơn các cấu hình còn lại.
2. S2: W1 đạt tốt nhất tại 4 workers (2,56×); lên 8 workers giảm còn 2,19× do overhead và contention.
3. S2: W2 threads đạt 6,07× vì tác vụ SHA-256 xử lý dữ liệu lớn trong C và giải phóng GIL.
4. S2: W3 threads đạt 9,04× do workload I/O-bound.
5. S3: Tải peak 0,06667 RPS khá thấp; CPU-only là phương án ban đầu hợp lý hơn GPU chuyên dụng.

## 5. Khó khăn và cách xử lý

Ghi lỗi thực tế, dấu hiệu quan sát, cách xử lý và kết quả kiểm tra lại. Nếu dùng fixture, mô tả giới hạn và những phần chưa được đo trên GPU thật.

## 6. Tự đánh giá

- multiprocessing trên Windows yêu cầu dùng spawn; đã sửa demo_spawn.py.
- Executor process và async cần triển khai riêng; matrix sau đó đạt 12/12.
- Shard cần hash ổn định; đã sử dụng SHA-256 thay cho hash không đảm bảo ổn định giữa các process.
- S3 ban đầu thiếu sizing và manifest; đã hoàn thiện để đạt 18/18 checks.

## 7. Tài liệu tham khảo

Liệt kê nguồn code, dữ liệu và tài liệu ngoài repo đã sử dụng, kèm link và phần được tham khảo. Nếu không dùng nguồn ngoài, ghi rõ.

- Link code github: https://github.com/newgate104/HVAC-XGB-DQN
- Database: https://ashraeobdatabase.com/#/