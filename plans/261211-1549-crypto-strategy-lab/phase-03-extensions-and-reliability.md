# Phase 3 – Mở rộng và độ tin cậy

Thời gian: 25–28/12. Chỉ bắt đầu khi mốc MVP của phase 2 đạt. Phase này chỉ có 4 ngày nên Genetic generator là mục tùy chọn.

## Mục tiêu

Biến các scenario vấn đáp của đề (mục 41–43) và các câu hỏi về lỗi (câu 5, 7 mục 40) thành thứ chạy được trước giảng viên.

## Việc theo người

| Vai | Việc |
|---|---|
| A | Reconnect có backoff khi Binance ngắt kết nối; bù nến thiếu qua REST; highlight một trade trên chart khi bấm vào bảng |
| B | SentimentStrategy cùng D; test chống look-ahead; diễn tập thêm MACDStrategy để xác nhận không phải sửa module khác |
| C | Domain-guided generator; retry, idempotency và danh sách job lỗi; số liệu quan sát (trạng thái vòng lặp, số candidate, thời gian backtest, số job lỗi); Genetic generator nếu còn thời gian |
| D | Chuỗi sentiment theo thời gian để strategy dùng; đo thông lượng backtest với 1, 2, 4 worker; tài liệu kiến trúc bản đầu |

## Mốc kiểm tra

- Thêm MACD bằng một file mới và một lần đăng ký.
- Đổi Random sang Domain-guided generator mà Backtester, Evaluator, Leaderboard không đổi.
- Rút mạng rồi cắm lại, chart không thiếu nến.
- Tắt sentiment worker, chart và search vẫn chạy.
- Chạy bước 9 và 10 của kịch bản demo: đưa SentimentStrategy vào search space và chạy lại.
- Có bảng số đo 1, 2, 4 worker.

## Thứ tự cắt nếu trễ

Cắt từ trên xuống, dừng khi đủ thời gian:

1. Genetic generator.
2. Highlight trade trên chart.
3. Chuỗi sentiment chi tiết (dùng trung bình đơn giản theo giờ).

Không cắt: Domain-guided generator, reconnect và bù nến, diễn tập MACD, benchmark worker. Các mục này trả lời trực tiếp câu hỏi vấn đáp.

## Rủi ro

- Backtest SentimentStrategy cần tin lịch sử có thời gian xuất bản. D nên thu thập tin liên tục từ phase 1 để đủ dữ liệu.
