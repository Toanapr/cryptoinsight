# Phase 4 – Tài liệu và luyện vấn đáp

Thời gian: 29–30/12. Ngày 31/12 để dự phòng và nộp. Không thêm tính năng trong phase này.

Phase này chỉ có 2 ngày, nên ADR và các phần tài liệu đã phải được viết dần từ các phase trước; ở đây chỉ ghép, rà soát và luyện tập.

## Mục tiêu

Hoàn tất sản phẩm nộp ở mục 45 của đề và chuẩn bị để mỗi thành viên trả lời được câu hỏi kiến trúc.

## Sản phẩm

| Sản phẩm | Người chính | Nội dung |
|---|---|---|
| README | D | Cài đặt, chạy, tóm tắt kiến trúc, kịch bản demo |
| Tài liệu kiến trúc | D ghép, cả nhóm viết phần mình | System context, phân rã module, trách nhiệm component, luồng dữ liệu, luồng realtime, luồng strategy, luồng search và backtest |
| ADR | Mỗi người | A: WebSocket và gateway. B: plugin strategy và version spec. C: queue cho backtest, leaderboard tính từ experiment. D: tách sentiment |
| Bảng component | Cả nhóm | Dùng ngay, dùng khi có điều kiện, không dùng; kèm vấn đề, trade-off, phương án đơn giản hơn |
| Bảng tiến hóa V1–V4 | Cả nhóm | Mỗi bước: nút thắt, số liệu, thay đổi, đánh đổi, metric kiểm chứng |

## Luyện vấn đáp

- Diễn tập trọn kịch bản demo 10 bước ít nhất hai lần.
- Diễn tập hai màn trực tiếp: thêm MACD và đổi generator.
- Mỗi người trả lời thử 8 câu hỏi mục 40 của đề theo khuôn: vấn đề, component, vị trí, giá trị, trade-off, phương án đơn giản hơn.
- Thuộc các số đo thật: thời gian một backtest, thông lượng theo số worker, độ trễ từ Binance đến chart.

## Mốc kiểm tra

- Một người ngoài nhóm làm theo README và chạy được hệ thống.
- Đủ 9 tiêu chí hoàn thành trong `plan.md`.

## Rủi ro

- Demo phụ thuộc mạng và Binance. Chuẩn bị sẵn dữ liệu lịch sử trong database và tải trước model sentiment.
