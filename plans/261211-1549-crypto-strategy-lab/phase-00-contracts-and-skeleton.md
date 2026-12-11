# Phase 0 – Hợp đồng chung và khung repo

Thời gian: 12–13/12. Cả nhóm làm cùng nhau.

## Mục tiêu

Chốt mọi thứ mà bốn lát cắt cùng dùng, để từ phase 1 mỗi người làm độc lập mà khi ghép vẫn khớp.

## Kết quả cần có

1. **Kiểu dữ liệu chung**: `Candle`, `Signal`, `StrategySpec` (JSON mô tả tổ hợp và tham số), `Trade`, `ExperimentResult`, `NewsItem`, định dạng overlay để vẽ lên chart (line, band, zone, marker).
2. **Danh sách event** và nội dung mỗi event, dựa trên mục 34 của đề: `CandleClosed`, `StrategyGenerated`, `BacktestCompleted`, `StrategyEvaluated`, `LeaderboardUpdated`, `NewsCollected`, `SentimentAnalyzed`.
3. **API**: các endpoint REST và các kênh WebSocket mà frontend dùng.
4. **Khung repo**: cấu trúc thư mục theo module, Docker Compose với `api`, `worker`, `sentiment`, `postgres`, `redis`, khung frontend.
5. **Quy ước**: `.gitattributes` ép LF, version Python cố định, công cụ kiểm tra kiểu, cách đặt nhánh và review.

## Mốc kiểm tra

- `docker compose up` chạy được trên ít nhất một máy macOS và một máy Windows.
- Mỗi người mô tả được dữ liệu vào và ra của phần mình bằng các kiểu đã chốt.

## Rủi ro

- Chốt hợp đồng quá kỹ sẽ ăn vào thời gian phase 1. Giới hạn 2 ngày; chỗ nào chưa chắc thì ghi lại và chốt tạm.
- Windows cần Docker Desktop với WSL2 và code đặt trong WSL; kiểm tra ngay trong phase này.
