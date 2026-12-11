---
title: "Crypto Strategy Lab – Kế hoạch tổng quát"
description: "Xây nền tảng phân tích, kết hợp và đánh giá chiến lược giao dịch crypto cho đồ án Kiến trúc phần mềm."
status: in-progress
priority: P1
effort: 20d
branch: main
tags: [feature, backend, frontend, docs]
blockedBy: []
blocks: []
created: 2026-12-11
---

# Crypto Strategy Lab – Kế hoạch tổng quát

Trạng thái: bản tổng quát, chưa có bước thực thi chi tiết. Mỗi phase sẽ được viết chi tiết sau khi nhóm duyệt bản này.

## Kết quả mong muốn

Một nền tảng chạy được kịch bản demo của đề (mục 46): 4 chart realtime, chọn strategy, chạy search, leaderboard tự cập nhật, xem trade trên chart, tin tức có sentiment, đưa SentimentStrategy vào search space. Đi kèm là tài liệu kiến trúc và ADR đủ để trả lời 8 câu hỏi ở mục 40 của đề.

## Ràng buộc

- Hạn mục tiêu của nhóm là 31/12/2026, đặt sớm để đẩy nhanh tiến độ. Chỉ nộp một lần cuối, không có mốc kiểm tra giữa kỳ.
- Nhóm 4 người, kỹ năng ngang nhau, mỗi người khoảng 10–20 giờ mỗi tuần. Với 20 ngày, tổng quỹ thời gian khoảng 170 giờ.
- Máy của nhóm gồm cả macOS và Windows, nên mọi thứ chạy qua Docker Compose.
- Stack đã chốt: FastAPI, PostgreSQL, Redis, RQ, React với `lightweight-charts`, FinBERT.
- Mỗi component phải có vấn đề cụ thể, trade-off và phương án đơn giản hơn, theo tiêu chí hai bài tập thiết kế của thầy.

## Ngoài phạm vi

- Đặt lệnh thật, tài khoản người dùng và phân quyền VIP.
- Microservices, Kafka, sharding, API Gateway, Load Balancer, CDN. Các thứ này chỉ xuất hiện trong bảng tiến hóa trên giấy.
- Chứng minh strategy có lãi.

## Tiêu chí hoàn thành

1. `docker compose up` chạy được toàn bộ hệ thống trên macOS và Windows.
2. Chạy trọn kịch bản demo 10 bước của đề mà không cần refresh trang.
3. Thêm `MACDStrategy` chỉ bằng một file mới và một lần đăng ký, không sửa module khác.
4. Đổi Random sang Domain-guided hoặc Genetic generator mà không sửa Backtester, Evaluator, Leaderboard.
5. Ngắt kết nối Binance rồi nối lại, chart không thiếu nến.
6. Tắt sentiment worker, chart và backtest vẫn chạy.
7. Mỗi kết quả trên leaderboard truy ra được đúng spec, version và dataset đã dùng.
8. Có số đo thông lượng backtest với 1, 2, 4 worker.
9. Đủ sản phẩm nộp: source, README, tài liệu kiến trúc, ADR, demo.

## Các phase

| Phase | Thời lượng | Mục tiêu | Chi tiết |
|---|---|---|---|
| 0 | 2 ngày | Hợp đồng chung và khung repo | [phase-00](phase-00-contracts-and-skeleton.md) |
| 1 | 5 ngày | Từng lát cắt chạy riêng | [phase-01](phase-01-vertical-slices.md) |
| 2 | 6 ngày | Ghép thành MVP | [phase-02](phase-02-mvp-integration.md) |
| 3 | 4 ngày | Mở rộng và độ tin cậy | [phase-03](phase-03-extensions-and-reliability.md) |
| 4 | 2 ngày | Tài liệu và luyện vấn đáp | [phase-04](phase-04-docs-and-defense.md) |

Sau phase 4 có một ngày dự phòng để nộp, không thêm tính năng.

## Phụ thuộc giữa các phase

- Phase 0 chặn tất cả: chưa chốt hợp đồng dữ liệu thì bốn người không làm song song được.
- Trong phase 1, bản backtester tối giản của B chặn vòng search của C; định dạng overlay chặn phần vẽ của A.
- Phase 3 chỉ bắt đầu khi mốc MVP của phase 2 đạt. Nếu phase 2 trễ, cắt theo thứ tự ghi trong phase 3.
- Phase 4 chỉ có 2 ngày, nên ADR và tài liệu phải được viết dần từ phase 1, phase 4 chỉ còn ghép và rà soát.

## Tài liệu liên quan

- [Phân công theo người](team-ownership.md)
- [Tổng quan kiến trúc và công nghệ sử dụng](../../docs/architecture-overview.md)
- Đề bài: `Crypto Strategy Lab – Đồ án cuối kỳ (1) (1).pdf` ở thư mục gốc

## Câu hỏi còn mở

- Ngày nộp chính thức của thầy và hình thức vấn đáp (cả nhóm hay từng người).
- Ai nhận vai A, B, C, D.
