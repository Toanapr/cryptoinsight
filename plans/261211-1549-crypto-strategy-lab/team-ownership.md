# Phân công theo người

Nhóm chia theo lát cắt tính năng trọn vẹn: mỗi người sở hữu một tính năng từ backend đến phần giao diện của nó. Ranh giới giữa bốn người trùng với ranh giới module trong kiến trúc.

## Bốn vai

| Vai | Tính năng | Backend | Giao diện |
|---|---|---|---|
| A | Market Data và Chart | Binance adapter, lưu candles, WebSocket gateway, reconnect và bù nến | Khung giao diện chung, màn hình 4 chart, thành phần vẽ overlay và điểm Buy/Sell |
| B | Strategy và Backtest | Hợp đồng Strategy, registry, 4 strategy, composite và combiner, backtester, evaluator, version của spec | Bộ chọn strategy, bảng chi tiết trade |
| C | Search và Leaderboard | Queue và worker, các generator, vòng search với stop condition, ranking, số liệu quan sát | Bảng điều khiển search, trạng thái vòng lặp, leaderboard realtime |
| D | News, Sentiment và nền tảng | News provider, loại trùng, sentiment worker, chuỗi sentiment cho strategy | Trang news và thống kê sentiment |

D có phần tính năng nhỏ hơn nên kiêm thêm: Docker Compose, README, ghép tài liệu kiến trúc, đo benchmark worker.

## Việc theo phase

| Phase | A | B | C | D |
|---|---|---|---|---|
| 0 | Cùng chốt hợp đồng; dựng khung frontend | Cùng chốt hợp đồng; viết kiểu dữ liệu chung | Cùng chốt hợp đồng; danh sách event | Cùng chốt hợp đồng; repo và Docker Compose |
| 1 | Adapter, lưu candles, 1 chart realtime | Strategy contract, registry, MA và RSI, backtester tối giản | Queue, worker, Random generator | RSS provider, lưu tin |
| 2 | 4 chart, đổi timeframe, vẽ overlay và Buy/Sell | Bollinger, Support/Resistance, composite, evaluator, bảng trade | Vòng search, ranking, leaderboard realtime, pause/resume | Sentiment worker, trang news, README bản đầu |
| 3 | Reconnect, bù nến, highlight trade | SentimentStrategy (cùng D), test chống look-ahead, diễn tập MACD | Domain-guided, retry và idempotency, số liệu quan sát, Genetic nếu còn thời gian | Chuỗi sentiment theo thời gian, benchmark worker, tài liệu kiến trúc bản đầu |
| 4 | ADR realtime | ADR plugin strategy | ADR queue và search | ADR sentiment, ghép tài liệu |

## Quy ước làm việc chung

- Hợp đồng dữ liệu chung chỉ đổi khi cả nhóm đồng ý, vì mọi lát cắt phụ thuộc vào nó.
- Mỗi người viết ADR cho quyết định trong phần mình ngay khi ra quyết định, không để dồn đến phase 4.
- Cuối mỗi phase có một buổi ghép và chạy thử chung. Buổi demo nội bộ cuối phase 2 là bắt buộc.

## Điểm cần chú ý

- B là nút thắt của phase 1. B giao bản backtester tối giản (chỉ long, không phí) trong 2 ngày đầu để C không phải chờ.
- A giữ khung giao diện chung; B, C, D thêm màn hình của mình vào khung đó theo cùng quy ước.
