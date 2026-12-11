# Phase 2 – Ghép thành MVP

Thời gian: 19–24/12. Kết thúc bằng buổi demo nội bộ bắt buộc ngày 24/12.

## Mục tiêu

Nối bốn lát cắt thành luồng hoàn chỉnh, đạt đủ mức MVP ở mục 37 của đề.

## Việc theo người

| Vai | Việc |
|---|---|
| A | Đủ 4 chart, mỗi chart đổi timeframe độc lập; vẽ overlay (MA, Bollinger, vùng Support/Resistance) và điểm Buy/Sell, Entry/Exit |
| B | Bollinger và Support/Resistance; composite với combiner (majority, weighted); evaluator tính Return, Win Rate, Max Drawdown, số trade; version của spec; bảng chi tiết trade |
| C | Vòng search với stop condition, pause và resume; ranking và công thức điểm; leaderboard Top-K cập nhật qua WebSocket; màn hình trạng thái search |
| D | Sentiment worker dùng FinBERT; lưu nhãn, điểm và version model; trang news với tỉ lệ tích cực, trung lập, tiêu cực; README bản đầu |

## Mốc kiểm tra

Chạy được các bước 1 đến 8 trong kịch bản demo của đề:

1. Mở BTCUSDT với 4 chart realtime.
2. Chọn MA, RSI, Bollinger, Support/Resistance.
3. Bấm START SEARCH, thấy số candidate đã thử và candidate đang chạy.
4. Leaderboard tự thay đổi, không refresh trang.
5. Bấm vào Top 1, chart hiện overlay và điểm Buy/Sell; xem được metrics và bảng trade.
6. Chuyển sang trang news, thấy tin có sentiment.

## Phụ thuộc

- Phần vẽ của A cần kết quả backtest thật từ B.
- Leaderboard của C cần evaluator của B.

## Rủi ro

- Đây là phase dễ trễ nhất vì là lần đầu ghép toàn bộ. Nếu đến 24/12 chưa đạt mốc, phase 3 cắt phần mở rộng theo thứ tự đã ghi.
- Look-ahead bias khi tính tín hiệu trên cả cột dữ liệu. B cần test: cắt dữ liệu phía sau thì tín hiệu phía trước không đổi.
