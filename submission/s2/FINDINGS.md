# Kết quả thực nghiệm: Các mô hình xử lý song song, phân mảnh dữ liệu và chính sách tự động mở rộng

## 1. So sánh dự đoán và kết quả đo lường (Prediction vs Measurement)

Kết quả thực nghiệm cho thấy chế độ thực thi phù hợp phụ thuộc đáng kể vào đặc điểm của từng loại workload. Với 8 workers, W1 đạt speed-up cao nhất khi sử dụng processes (1.84×), trong khi threads và async gần như không cải thiện so với thực thi tuần tự (lần lượt là 0.98× và 1.01×). Đối với W2, threads đạt kết quả tốt nhất với 6.07×. Trong khi đó, W3 tận dụng tốt cả ba phương thức thực thi đồng thời, với threads đạt 9.04× và async đạt 7.90×.

Nhìn chung, các kết quả phù hợp với mối quan hệ thường thấy giữa đặc điểm workload và chiến lược xử lý đồng thời: công việc thiên về tính toán CPU thường phù hợp với đa tiến trình, còn công việc dành nhiều thời gian chờ có thể tận dụng threads hoặc asynchronous execution. Tuy nhiên, các giá trị này chỉ phản ánh kết quả đo được với cách triển khai và môi trường thử nghiệm hiện tại, không phải cam kết hiệu năng áp dụng cho mọi hệ thống.

## 2. W1 – Workload phụ thuộc CPU (CPU-bound workload)

W1 là workload phụ thuộc CPU, tức phần lớn thời gian thực thi được sử dụng cho các phép tính thay vì chờ các thao tác bên ngoài. Kết quả đo với 8 workers như sau:

| Chế độ thực thi | Speed-up |
|---|---:|
| Threads | 0.98× |
| Processes | 1.84× |
| Async | 1.01× |

Processes cho kết quả tốt nhất vì mỗi process có không gian thực thi riêng và có thể thực hiện công việc tính toán song song trên các lõi CPU khả dụng. Ngược lại, các threads trong CPython tiêu chuẩn chịu ảnh hưởng của Global Interpreter Lock (GIL) đối với việc thực thi bytecode Python. Do đó, nhiều threads không nhất thiết có thể đồng thời thực hiện các phép tính Python. Chi phí lập lịch và đồng bộ hóa thậm chí có thể khiến kết quả chậm hơn một chút so với thực thi tuần tự.

Async cũng không phải lựa chọn phù hợp tự nhiên cho workload này. Event loop giúp tăng khả năng tận dụng tài nguyên khi các tác vụ thường xuyên nhường quyền điều khiển trong lúc chờ I/O, nhưng không tự làm cho các phép tính CPU chạy song song. Một tác vụ tính toán kéo dài có thể chiếm event loop và ngăn các coroutine khác tiếp tục thực thi. Điều này giải thích vì sao speed-up của async chỉ đạt 1.01×, gần như tương đương thực thi tuần tự.

Processes có phát sinh chi phí khởi tạo tiến trình, tuần tự hóa dữ liệu, truyền dữ liệu giữa các tiến trình và quản lý tài nguyên. Tuy nhiên, speed-up 1.84× cho thấy trong cấu hình W1 đã thử nghiệm, lợi ích từ xử lý song song ở mức process vẫn lớn hơn các chi phí này.

## 3. W2 – Workload tính checksum (Checksum workload)

Đối với W2, threads đạt speed-up cao nhất:

| Chế độ thực thi | Speed-up |
|---|---:|
| Threads | 6.07× |
| Processes | 2.53× |
| Async | 1.01× |

Trong thử nghiệm này, workload checksum cho thấy khả năng tận dụng threads tốt. Một nguyên nhân có thể là quá trình triển khai dành một phần đáng kể thời gian cho các thao tác có thể giải phóng GIL hoặc cho phép các threads khác tiếp tục hoạt động. Threads có thể chồng lấp thời gian thực thi của những thao tác này mà không phải chịu nhiều chi phí khởi tạo, tuần tự hóa và giao tiếp giữa các process.

Processes vẫn đạt speed-up 2.53×, cho thấy việc phân phối công việc qua nhiều tiến trình có mang lại lợi ích. Tuy nhiên, chi phí quản lý tiến trình có thể lớn hơn lợi ích bổ sung so với phương án threads trong cấu hình này.

Async chỉ đạt 1.01×. Nếu quá trình tính checksum không thực hiện các thao tác chờ bất đồng bộ, event loop sẽ có ít cơ hội che giấu độ trễ. Công việc CPU được thực thi trực tiếp bên trong coroutine vẫn chiếm dụng event loop cho đến khi coroutine nhường quyền điều khiển.

Cần lưu ý rằng kết quả phụ thuộc vào cách triển khai checksum và thư viện nền tảng được sử dụng. Nếu thuật toán chủ yếu thực hiện tính toán bằng Python thuần thay vì các thao tác native, thứ tự hiệu năng giữa các phương thức có thể thay đổi.

## 4. W3 – Workload I/O từ xa (Remote I/O workload)

W3 đạt được mức cải thiện hiệu năng đáng kể khi sử dụng xử lý đồng thời:

| Chế độ thực thi | Speed-up |
|---|---:|
| Threads | 9.04× |
| Processes | 5.10× |
| Async | 7.90× |

Các tác vụ Remote I/O thường dành một phần đáng kể thời gian để chờ phản hồi từ dịch vụ từ xa hoặc kết quả từ mạng. Xử lý đồng thời cho phép các tác vụ khác tiếp tục hoạt động trong khoảng thời gian chờ, nhờ đó cải thiện mức độ sử dụng tài nguyên và giảm tổng thời gian hoàn thành.

Threads đạt kết quả cao vì một thread đang chờ I/O không nhất thiết ngăn các threads khác tiếp tục thực thi. Async cũng hoạt động hiệu quả vì coroutine có thể nhường quyền điều khiển khi chờ các thao tác mạng. Event loop nhờ đó có thể lập lịch cho những tác vụ đã sẵn sàng mà không cần tạo một thread hệ điều hành cho mỗi tác vụ.

Processes đạt speed-up 5.10×, nhưng không nhất thiết là lựa chọn hiệu quả nhất đối với workload thiên về I/O. Chi phí tạo process, giao tiếp giữa các tiến trình và tài nguyên bị nhân bản có thể làm tăng overhead mà không tạo ra lợi ích tương ứng, bởi nút thắt chính nằm ở thời gian chờ từ xa thay vì năng lực tính toán CPU cục bộ.

Trong thử nghiệm này, threads đạt speed-up cao nhất (9.04×), tiếp theo là async (7.90×). Tuy nhiên, kết quả này không chứng minh threads luôn tốt hơn async đối với Remote I/O. Hiệu năng thực tế còn phụ thuộc vào thư viện client, cách quản lý kết nối, giới hạn số tác vụ đồng thời, đặc điểm của máy chủ từ xa và cách triển khai.

## 5. Phân tích khả năng mở rộng W1 (W1 Scaling Analysis)

Kết quả thay đổi hiệu năng của W1 khi tăng số lượng processes:

| Số workers | Speed-up | Efficiency |
|---:|---:|---:|
| 1 | 1.00× | 100% |
| 2 | 1.67× | 84% |
| 4 | 2.56× | 64% |
| 8 | 2.19× | 27% |

Khi tăng số workers từ 1 lên 4, hiệu năng được cải thiện. Speed-up tăng từ 1.00× lên 2.56×, mặc dù efficiency giảm từ 100% xuống 64%. Đây là hiện tượng thường gặp: bổ sung workers làm tăng khả năng thực thi song song, nhưng chi phí điều phối, lập lịch, truy cập bộ nhớ và các overhead khác khiến lợi ích biên của mỗi worker giảm dần.

Khi tăng từ 4 lên 8 workers, hiệu năng không tiếp tục cải thiện. Ngược lại, speed-up giảm từ 2.56× xuống 2.19× và efficiency giảm còn 27%. Điều này cho thấy trong cấu hình hiện tại, chi phí phát sinh hoặc tình trạng tranh chấp tài nguyên do tăng số workers lớn hơn phần lợi ích từ xử lý song song. Các nguyên nhân có thể bao gồm số lõi CPU khả dụng có hạn, context switching, tranh chấp băng thông bộ nhớ, chi phí quản lý process hoặc các nút thắt tài nguyên dùng chung khác.

Vì vậy, trong các cấu hình đã thử nghiệm, 4 workers là lựa chọn tốt nhất cho W1. Kết quả cho thấy tăng số lượng workers không đảm bảo thông lượng sẽ tăng tương ứng. Số workers cần được lựa chọn dựa trên hiệu năng đo được và tài nguyên thực tế của hệ thống.

## 6. Phân tích phân mảnh dữ liệu (Sharding Analysis)

Thử nghiệm sharding phân phối 6.000 parcels qua 4 processes và thu được kết quả:

| Chỉ số | Kết quả |
|---|---:|
| Tổng số parcels | 6.000 |
| Số processes | 4 |
| Duplicates | 0 |
| Missing | 0 |
| Imbalance | 1.03× |

Thử nghiệm hoàn thành việc phân phối dữ liệu mà không ghi nhận parcel trùng lặp hoặc bị thiếu. Kết quả này cho thấy trong lần chạy được báo cáo, toàn bộ parcels đều được xử lý và ghi nhận đúng một lần.

Giá trị imbalance 1.03× cho thấy khối lượng công việc giữa các shard tương đối đồng đều: shard có khối lượng lớn nhất chỉ cao hơn khoảng 3% so với mức tham chiếu được sử dụng trong chỉ số imbalance. Đây là dấu hiệu cho thấy phương pháp sharding đã phân phối công việc cân bằng trong thử nghiệm này.

Tính đúng đắn và tính cân bằng là hai thuộc tính khác nhau. Không có duplicates và missing là bằng chứng cho tính đúng đắn của việc phân chia dữ liệu; imbalance thấp phản ánh chất lượng cân bằng khối lượng công việc. Tuy nhiên, kết quả này chưa đủ để kết luận 4 processes là cấu hình tối ưu hoặc mức cân bằng tương tự sẽ được duy trì với phân phối dữ liệu hay tập dữ liệu có quy mô khác.

## 7. So sánh các chính sách tự động mở rộng (Autoscaling Policy Comparison)

Chính sách dựa trên queue được so sánh với chính sách dựa trên CPU qua ba seed. Kết quả đo được:

| Seed | Policy | Cost | Late tasks | p95 |
|---:|---|---:|---:|---:|
| 11 | CPU | 33.202,20 | 164.741 | 170s |
| 11 | Queue | 644,00 | 1.795 | 4s |
| 12 | CPU | 36.410,80 | 180.749 | 177s |
| 12 | Queue | 598,20 | 1.566 | 4s |
| 13 | CPU | 19.536,80 | 96.654 | 122s |
| 13 | Queue | 470,40 | 1.127 | 4s |

Trong cả ba seed được thử nghiệm, chính sách Queue đều có cost thấp hơn, ít late tasks hơn và độ trễ p95 thấp hơn so với chính sách CPU.

| Seed | Mức giảm cost | Mức giảm late tasks | Mức giảm p95 |
|---:|---:|---:|---:|
| 11 | 98,06% | 98,91% | 97,65% |
| 12 | 98,36% | 99,13% | 97,74% |
| 13 | 97,59% | 98,83% | 96,72% |

Chính sách Queue có vẻ phản ánh trực tiếp hơn lượng công việc đang chờ xử lý. Độ dài hàng đợi là một chỉ báo về nhu cầu và lượng backlog: khi số lượng tác vụ chờ tăng lên, điều đó có thể cho thấy năng lực xử lý hiện tại không đủ để đáp ứng tốc độ phát sinh công việc. Mở rộng tài nguyên dựa trên tín hiệu này có thể bổ sung năng lực xử lý trước khi backlog gây ra thời gian chờ kéo dài.

Ngược lại, chính sách CPU phản ứng dựa trên mức sử dụng CPU. Với các workload mà workers dành nhiều thời gian chờ, hoặc mức sử dụng CPU không tăng tương ứng với sự gia tăng của hàng đợi, chỉ số CPU có thể không phản ánh đầy đủ nhu cầu xử lý thực tế.

Mức cải thiện quan sát được là lớn và nhất quán qua cả ba seed. Ở mỗi lần chạy, p95 của Queue là 4 giây, trong khi CPU nằm trong khoảng 122–177 giây. Queue cũng giảm cost từ khoảng 19.536,80–36.410,80 xuống 470,40–644,00 và giảm late tasks từ 96.654–180.749 xuống 1.127–1.795.

Tuy nhiên, chính sách Queue cũng có những đánh đổi trong vận hành. Cơ chế này phụ thuộc vào việc lựa chọn metric hàng đợi phù hợp, thiết lập ngưỡng scaling hợp lý và giới hạn tốc độ bổ sung tài nguyên. Nếu ngưỡng quá nhạy, hệ thống có thể cấp phát workers không cần thiết; nếu ngưỡng quá cao, backlog vẫn có thể tích tụ. Việc tăng số workers cũng có thể làm tăng chi phí hạ tầng hoặc tạo thêm áp lực lên các dịch vụ phía sau.

Các kết quả cho thấy Queue tốt hơn CPU trên cả ba chỉ số được cung cấp trong những lần chạy này. Tuy nhiên, số liệu hiện có chưa định lượng tất cả các chi phí vận hành hoặc tác động phụ có thể phát sinh.

## 8. Hạn chế và kết luận (Limitations and Conclusion)

Các kết quả được phân tích trong báo cáo dựa trên những số liệu đã cung cấp và cần được hiểu trong phạm vi triển khai cũng như môi trường thử nghiệm hiện tại.

Thứ nhất, phép so sánh ba chế độ thực thi sử dụng 8 workers và phân tích scaling của W1 chỉ bao gồm các cấu hình được trình bày. Kết quả chưa thể đại diện cho mọi máy tính, phiên bản Python, thư viện hoặc quy mô workload. Năng lực CPU, điều kiện mạng, hành vi của dịch vụ từ xa, chi phí khởi tạo process và chi tiết triển khai đều có thể ảnh hưởng đến hiệu năng.

Thứ hai, kết quả sharding là một lần thử nghiệm được báo cáo trên 6.000 parcels với 4 processes. Không có duplicates, không có missing và imbalance 1.03× là những kết quả tích cực trong lần chạy này. Tuy nhiên, cần thử nghiệm thêm với các cách phân phối dữ liệu và nhiều lần chạy khác nhau để đánh giá độ ổn định của phương pháp.

Thứ ba, phép so sánh autoscaling chỉ sử dụng ba seed: 11, 12 và 13. Chính sách Queue tốt hơn chính sách CPU về cost, late tasks và p95 trong cả ba lần chạy được cung cấp. Tuy nhiên, ba seed chưa đủ để khẳng định ý nghĩa thống kê hoặc đảm bảo mức cải thiện tương tự trong mọi workload và điều kiện ngẫu nhiên. Cần bổ sung nhiều seed, lặp lại thử nghiệm và kiểm tra ở các tốc độ phát sinh tác vụ cũng như mẫu workload khác nhau để củng cố kết luận. Ngoài ra, đơn vị và cách định nghĩa metric cost chưa được cung cấp, do đó báo cáo giữ nguyên các giá trị đo được và không tự diễn giải chúng thành một loại tiền tệ hay đơn vị tính phí cụ thể.

Nhìn chung, các thử nghiệm ủng hộ việc lựa chọn chiến lược thực thi và mở rộng tài nguyên dựa trên đặc điểm của workload. Processes là phương án tốt nhất trong các cấu hình đã thử cho W1; threads đạt kết quả cao nhất với W2; còn threads và async đều cải thiện đáng kể hiệu năng của W3. Đối với W1, cấu hình 4 processes tốt hơn cấu hình 8 processes, cho thấy hiệu quả song song có thể giảm khi số workers tăng quá mức và gây tranh chấp tài nguyên. Thử nghiệm sharding ghi nhận dữ liệu được phân phối đầy đủ, không trùng lặp và có mức mất cân bằng thấp. Cuối cùng, chính sách autoscaling Queue liên tục cho kết quả tốt hơn chính sách CPU về cost, số tác vụ trễ và p95 qua cả ba seed đã thử nghiệm. Những kết luận này được hỗ trợ bởi số liệu thực nghiệm hiện có; để khái quát hóa cho các môi trường khác, cần tiến hành thêm các thử nghiệm.
