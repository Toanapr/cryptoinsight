# Phase 1 – Từng lát cắt chạy riêng

Thời gian: 14–18/12. Bốn người làm song song.

## Mục tiêu

Mỗi lát cắt chạy được độc lập ở mức tối giản, dùng dữ liệu thật hoặc dữ liệu mẫu theo đúng hợp đồng của phase 0.

## Việc theo người

| Vai | Việc | Mốc kiểm tra cuối phase |
|---|---|---|
| A | Binance adapter (REST lịch sử và WebSocket realtime), lưu candles, gateway phát cho frontend | Một chart BTCUSDT cập nhật realtime qua backend, frontend không gọi thẳng Binance |
| B | Strategy contract, registry, MA và RSI, backtester tối giản (chỉ long, không phí) | Backtest một strategy trên dữ liệu lịch sử bằng dòng lệnh, in ra danh sách trade |
| C | Queue, worker, Random generator | Một job backtest đi từ API qua queue đến worker và kết quả được lưu |
| D | RSS provider, chuẩn hóa thành `NewsItem`, loại trùng, lưu database | Tin tức BTC được thu thập định kỳ và lưu không trùng |

## Phụ thuộc

- C cần bản backtester tối giản của B. B giao bản đầu trong 2 ngày đầu phase; trước đó C dùng một hàm giả trả kết quả cố định theo đúng hợp đồng.
- A cần định dạng overlay đã chốt ở phase 0 để chuẩn bị phần vẽ cho phase 2.

## Rủi ro

- Mỗi người làm lệch hợp đồng mà không biết. Giữa phase nên có một buổi ghép thử ngắn.
- Tính toán nặng chạy trong tiến trình API sẽ làm đứng WebSocket. Mọi việc tốn CPU phải nằm trong worker ngay từ đầu.
