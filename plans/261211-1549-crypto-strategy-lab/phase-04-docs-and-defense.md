---
phase: 4
title: "Tài liệu và luyện vấn đáp"
status: pending
priority: P1
effort: "2d"
dependencies: [3]
---

# Phase 4: Tài liệu và luyện vấn đáp

Bản nháp: rà lại cuối phase 3 theo những gì các phase trước thực sự làm ra.

Thời lượng: 2 ngày, thêm ngày 3 để dự phòng và nộp. Mỗi người khoảng 6–8 giờ việc riêng, cộng khoảng 5 giờ làm chung (hai lần diễn tập, một buổi hỏi thử), tổng khoảng 50 giờ.

Tài liệu nền: [kế hoạch tổng quát](plan.md) (9 tiêu chí hoàn thành), [phân công](team-ownership.md), [phase 0](phase-00-contracts-and-skeleton.md) (hợp đồng, event, API), [phase 1](phase-01-vertical-slices.md), [phase 3](phase-03-extensions-and-reliability.md), [tổng quan kiến trúc](../../docs/architecture-overview.md). Đề bài: mục 32, 34, 39–47, đặc biệt mục 40 (8 câu hỏi), 45 (sản phẩm nộp), 46 (kịch bản demo).

## Goal

Nộp đủ năm sản phẩm của mục 45 với mọi con số là số đo thật, và mỗi thành viên trả lời được 8 câu hỏi mục 40 bằng cách chỉ vào file cụ thể và chạy một thao tác demo chứng minh.

## Ngoài phạm vi của phase này

- Tính năng mới, kể cả Genetic generator nếu phase 3 đã cắt. Chỉ sửa lỗi chặn demo; mỗi lỗi một pull request `fix/<module>-<mô-tả>` có một người xem.
- Refactor, đổi tên module, đổi hợp đồng `contracts/`. Tài liệu mô tả code như nó đang có; chỗ lệch thì ghi vào mục hạn chế, không sửa code cho khớp tài liệu.
- Slide thuyết trình riêng. Buổi vấn đáp dùng README, tài liệu kiến trúc và hệ thống đang chạy.
- Các phiên bản V2–V4: chỉ có trên giấy, không dựng thử.

## Phụ thuộc và điểm giao nhau

Phase này chỉ chạy kịp nếu những thứ dưới đây đã có trước sáng ngày 1. Buổi ghép cuối phase 3 kiểm từng dòng; dòng nào thiếu thì người giao làm ngay tối hôm đó.

| Người chờ | Người giao | Thứ được giao | Hạn |
|---|---|---|---|
| Cả nhóm | Cả nhóm | Máy demo đã chốt; có `main` đã qua mốc phase 3 và tag `phase-3` | Cuối phase 3 |
| Cả nhóm | A, B, C, D | Mỗi ADR nháp đã có trong `docs/adr/` (mỗi người một bản cuối phase 1, thêm các bản nháp của phase 2 và 3) | Cuối phase 3 |
| Cả nhóm | D | Tài liệu kiến trúc bản đầu và bảng benchmark 1, 2, 4 worker từ phase 3 | Cuối phase 3 |
| D, A | A | Nến BTCUSDT khung `5m`, `15m`, `1h`, `4h` đã backfill trên máy demo; ingest chạy đủ bốn khung này | Cuối phase 3 |
| A | A | Cách đo độ trễ đến chart (so thời điểm đóng nến `1m` với lúc frontend nhận message), làm trong phase 3 | Cuối phase 3 |
| B | B | Nhánh `demo/macd` chứa kết quả diễn tập MACD của phase 3 (file strategy, một dòng đăng ký, file test), chưa gộp vào `main` | Cuối phase 3 |
| D | D | Tin BTC đã được thu thập liên tục từ giữa phase 1 và đã có sentiment trên máy demo; model FinBERT đã nằm trong volume | Cuối phase 3 |

Trong phase: B và C chờ D gộp `docs/measurements.md` (trưa ngày 1) để trích số; D chờ A, B, C nộp phần tài liệu kiến trúc (tối ngày 1) để ghép.

## Files to Create / Modify

Sản phẩm nộp:

- Modify: `README.md` (D).
- Modify: `docs/architecture-overview.md`: trở thành Architecture Document chính thức (D ghép, mỗi người viết phần mình). Không tạo file kiến trúc thứ hai để tránh hai bản lệch nhau.
- Modify: `docs/measurements.md` (D): mọi số đo thật ở một chỗ, kèm cách đo, cấu hình máy, ngày đo, mã commit. File này được tạo từ phase 3; phase 4 đo lại trên máy demo và hoàn thiện. Các tài liệu khác chỉ dẫn link tới đây, không chép số.
- Create: `docs/architecture-fit.md` (cả nhóm): bảng Architecture Fit.
- Create: `docs/architecture-questions.md` (cả nhóm): trả lời 8 câu hỏi mục 40, nộp kèm tài liệu kiến trúc.
- Create: `docs/demo-script.md` (C chủ trì): kịch bản demo, màn sửa code trực tiếp, màn lỗi, màn scale, phương án dự phòng.
- Modify: `docs/scenario-evidence.md` (có từ phase 3): nguồn bằng chứng cho các câu trả lời; rà lại tên file và kết quả diễn tập trên máy demo.
- Create: `docs/adr/README.md` (B): mẫu ADR và mục lục.
- Create hoặc đổi tên từ bản nháp: chín file ADR trong `docs/adr/` theo bảng ADR bên dưới.

Phụ trợ: `plans/261211-1549-crypto-strategy-lab/plan.md` (cập nhật trạng thái khi xong). Code chỉ đổi qua pull request sửa lỗi chặn demo.

## Sản phẩm nộp

| Sản phẩm | File | Người chính | Tiêu chí xong |
|---|---|---|---|
| Source code | Repo GitHub, tag `v1.0.0` | Cả nhóm | CI xanh trên commit được tag; mọi tiêu chí trong bảng kiểm tra cuối đạt |
| README | `README.md` | D | Người ngoài nhóm làm theo chạy được hệ thống không cần hỏi |
| Architecture Document | `docs/architecture-overview.md` | D ghép | Đủ bảy mục của đề; mọi tên file, event, endpoint nhắc đến đều tồn tại trong code |
| Architectural Decisions | `docs/adr/`, `docs/architecture-fit.md` | Mỗi người | Chín ADR theo đúng mẫu, mỗi ADR có người rà khác người viết |
| Demo | `docs/demo-script.md`, video dự phòng | C chủ trì | Hai lần diễn tập trọn vẹn đạt thời lượng; video quay xong |

Mục lục dự kiến của `README.md` (D viết, A rà phần frontend): giới thiệu ba câu; Yêu cầu (Docker Desktop, WSL2 trên Windows, Git); Install (clone, tạo `.env` từ `.env.example`, build image, tải model sentiment); Run (`docker compose up`, bật profile `sentiment`, `--scale worker=N`, lệnh backfill, địa chỉ frontend và tài liệu OpenAPI); Architecture (sơ đồ tổng thể, mười dòng tóm tắt, link tài liệu kiến trúc, ADR, Architecture Fit); Demo (link `docs/demo-script.md` và video); Test (`pytest`, `ruff`, `pyright`, build frontend); Xử lý sự cố thường gặp (cổng bị chiếm, Windows ngoài WSL, model chưa tải).

Mục lục dự kiến của `docs/architecture-overview.md` và người viết:

| Mục | Người viết | Nội dung chính |
|---|---|---|
| 1. Architectural drivers | D | Bảy thuộc tính chất lượng của mục 32 đề bài, mỗi thuộc tính trỏ tới mục và ADR trả lời nó |
| 2. System Context | D | Hệ thống, người dùng, Binance, nguồn RSS; sơ đồ Mermaid |
| 3. Container/Module decomposition | D | Ba tiến trình, PostgreSQL, Redis; tám module và quy tắc phụ thuộc |
| 4. Component responsibilities | Mỗi người phần module mình | Một bảng: component, trách nhiệm, file, interface, event phát và nhận |
| 5. Data Flow | D | Nến, experiment và trade, tin và sentiment đi vào bảng nào, ai ghi, ai đọc |
| 6. Realtime Flow | A | Sơ đồ tuần tự từ Binance qua ingest, `events:CandleUpdated`, gateway, `/ws` đến chart; nhánh `LeaderboardUpdated` do C bổ sung |
| 7. Strategy Flow | B | Registry, `build(spec)`, `analyze`, combiner, backtester, evaluator, `spec_hash` |
| 8. Search/Backtest Flow | C | `propose`, `enqueue`, worker, `BacktestCompleted`, `StrategyEvaluated`, ranking, `feedback`, stop condition, pause và resume |
| 9. Quyết định chính và công nghệ | D | Giữ bảng hiện có, mỗi dòng thêm link ADR |
| 10. Lộ trình scale V1–V4 | D, mỗi người rà dòng liên quan | Bảng tiến hóa với số đo thật |
| 11. Giảm chức năng khi lỗi, mức nhất quán | D | Giữ nội dung hiện có, đối chiếu với kết quả màn diễn tập lỗi |
| 12. Hạn chế đã biết | Mỗi người | Chỗ code khác thiết kế, chỗ chưa làm |

Các sơ đồ viết bằng Mermaid trong Markdown để GitHub hiển thị được. Câu mở đầu "Hệ thống chưa có code" và câu "các con số là ước lượng" phải được thay.

## Danh sách ADR

Mẫu thống nhất do B viết trong `docs/adr/README.md`. Mỗi ADR có phần đầu (số, tiêu đề, trạng thái, ngày, người viết, người rà) và sáu mục:

1. Bối cảnh: vấn đề cụ thể kèm số liệu, trích từ `docs/measurements.md` hoặc từ ước lượng tải có ghi rõ là ước lượng.
2. Quyết định: một đoạn, nói rõ đặt ở module và file nào.
3. Phương án đã cân nhắc: ít nhất hai, trong đó bắt buộc có một phương án đơn giản hơn, và lý do không chọn.
4. Hệ quả và đánh đổi: được gì, mất gì, rủi ro còn lại.
5. Điều kiện xem xét lại: metric và ngưỡng làm quyết định này hết đúng, gắn với bước V1–V4 tương ứng.
6. Bằng chứng: file, test và thao tác demo chứng minh quyết định đang có hiệu lực.

| File | Quyết định | Viết | Rà |
|---|---|---|---|
| `docs/adr/0001-modular-monolith-three-processes.md` | Modular monolith ba tiến trình thay vì microservices | D chấp bút, cả nhóm duyệt | Cả nhóm |
| `docs/adr/0002-websocket-shared-binance-connection.md` | WebSocket, một kết nối Binance, gateway phát lại qua pub/sub | A | C |
| `docs/adr/0003-binance-reconnect-and-gap-fill.md` | Reconnect có backoff và bù nến qua REST | A | D |
| `docs/adr/0004-strategy-plugin-registry.md` | Strategy tự mô tả và đăng ký qua registry | B | A |
| `docs/adr/0005-spec-hash-versioning.md` | Version bằng hash của spec để tái lập | B | C |
| `docs/adr/0006-backtest-queue-and-workers.md` | Queue và worker cho backtest, `job_id` suy ra từ spec và dataset | C | D |
| `docs/adr/0007-leaderboard-from-experiments.md` | Leaderboard tính từ bảng `experiments`, chưa cache | C | B |
| `docs/adr/0008-generator-propose-feedback.md` | Generator theo kiểu `propose` và `feedback` | C | B |
| `docs/adr/0009-separate-sentiment-service.md` | Tách sentiment service, news provider tách khỏi sentiment | D | A |

ADR 0007 ghi lại quyết định đã thay đổi sau khi tự phản biện, với trạng thái "Accepted, thay thế phương án cache Top-K ban đầu". ADR 0003 thêm vào ngoài danh sách tối thiểu vì nó là bằng chứng cho câu hỏi 7.

Các bản nháp của phase 2 và 3 không có số riêng thì gộp vào ADR gần nhất: composite và combiner cùng việc mở rộng `StrategyContext` vào 0004; search loop là máy trạng thái vào 0008; retry và idempotency vào 0006; chuỗi sentiment theo giờ vào 0009.

## Bảng Architecture Fit

Đặt ở `docs/architecture-fit.md`, theo mẫu bài tập "Architecture Fit". Mỗi dòng có các cột: vấn đề cụ thể kèm số liệu, component, đặt ở đâu trong hệ thống, giá trị mang lại, trade-off, phương án đơn giản hơn, kết luận (dùng ngay, dùng khi có điều kiện, không nên dùng), nguồn số liệu. Không dòng nào được viết theo kiểu "dùng X vì nhanh": phải có con số và ngưỡng.

| Tình huống | Người điền | Nguồn số liệu |
|---|---|---|
| Load Balancer | A | Số kết nối `/ws` một tiến trình `api` giữ được trên máy demo (nếu không đo được thì ghi là ước lượng và lý do); bước V2 sang V3 |
| CDN | A | Kích thước bản build frontend (`npm run build`), vị trí người dùng giả định |
| Cache | C | `EXPLAIN ANALYZE` truy vấn leaderboard trên số dòng `experiments` thật của máy demo; tần suất `LeaderboardUpdated` trong một lần search |
| Queue và Worker | C | Thời gian một backtest (p50, p95 từ cột `duration_ms`), thông lượng 1, 2, 4 worker |
| Sharding | B | Số dòng và dung lượng bảng `candles`, `experiments`, bảng trade trên máy demo; ước lượng 8 triệu dòng trade mỗi ngày ở V3 |
| Microservices | D | Số tiến trình hiện có, số module, quy mô nhóm; kết quả màn tắt sentiment và dừng worker |
| Chưa dùng 1: Kafka hoặc RabbitMQ | D | Số event và job mỗi phút đo được trong một lần search |
| Chưa dùng 2: CQRS và Event Sourcing (đề nêu ở mục 38) | B | Cách `spec_hash`, `code_version` và `DatasetRef` đã đủ để tái lập một experiment |
| Quyết định đã thay đổi: cache Top-K đổi thành truy vấn thẳng database | C | Cùng số liệu với dòng Cache; ghi lại lập luận ban đầu, lập luận phản biện, ngưỡng lượt đọc để quay lại dùng cache |

## Bảng tiến hóa V1–V4

D thay số ước lượng trong mục lộ trình scale của `docs/architecture-overview.md` bằng số đo thật lấy từ `docs/measurements.md`; chỗ nào vẫn là ước lượng thì ghi rõ chữ "ước lượng" và công thức. Mỗi bước có đủ sáu cột: yêu cầu hoặc số liệu mới, nút thắt, thay đổi, lý do, đánh đổi, metric kiểm chứng. Bảng hiện có thiếu cột "lý do", cần thêm.

Ba số đo bắt buộc, tất cả đo trên máy demo với cùng mã commit:

| Số đo | Người đo | Cách đo |
|---|---|---|
| Thời gian một backtest | C | p50, p95 của `duration_ms` trong bảng `experiments` sau một lần search ít nhất 200 candidate, BTCUSDT `1h` từ 01/09 đến 01/12 |
| Thông lượng với 1, 2, 4 worker | D | Chạy lại kịch bản benchmark của phase 3 trên máy demo; ghi số candidate mỗi phút và số nhân CPU của máy |
| Độ trễ từ Binance đến chart | A | Cách đo đã làm ở phase 3, ít nhất 100 mẫu nến `1m`, ghi p50 và p95 |

Người rà: A rà dòng realtime, C rà dòng backtest và leaderboard, B rà dòng lưu trade.

## Bảng 8 câu hỏi mục 40

Đặt ở `docs/architecture-questions.md`. Mỗi câu trả lời theo khuôn: vấn đề, component, vị trí trong code (đường dẫn file), giá trị, trade-off, phương án đơn giản hơn, số liệu nếu có, thao tác demo chứng minh, link ADR. Người chính viết; người dự bị đọc lại và phải tự trả lời được trong buổi hỏi thử.

| Câu | Chính | Dự bị | Code cần chỉ vào | Thao tác demo |
|---|---|---|---|---|
| 1. Thêm MACDStrategy sửa những gì | B | C | `backend/app/strategy/registry.py`, `backend/app/strategy/strategies/__init__.py`, `backend/app/strategy/base.py` | Màn sửa code MACD |
| 2. Random sang Genetic có ảnh hưởng Backtesting Engine không | C | B | `backend/app/search/generator.py`, `backend/app/search/generators/` | Màn đổi generator |
| 3. Thêm OKX có phải sửa frontend không | A | D | `backend/app/market_data/provider.py`, `binance.py`, `gateway.py`; trường `exchange` trong `contracts/market.py` | `grep` cho thấy gateway và `frontend/src` không nhắc đến Binance |
| 4. Backtest tăng từ 100 lên 100.000 | C | D | `backend/app/search/rq_job_queue.py`, `backend/app/worker.py`, `docker-compose.yml` | Màn scale worker 1, 2, 4 và bảng V1–V4 |
| 5. News Service lỗi thì chart còn chạy không | D | A | `docker-compose.yml` (service `sentiment` riêng), `backend/app/news/` | Màn tắt sentiment |
| 6. Đổi sentiment model có ảnh hưởng Strategy Engine không | D | B | `backend/app/news/sentiment.py` (`SentimentAnalyzer`), `SentimentResult.model_version`, phần SentimentStrategy đọc chuỗi sentiment của phase 3 | Cho xem cột `model_version` và chỗ SentimentStrategy chỉ đọc chuỗi đã tính |
| 7. Binance WebSocket disconnect thì phục hồi thế nào | A | C | `backend/app/market_data/ingest.py`, `backfill.py`, phần bù nến của phase 3 | Màn rút mạng |
| 8. Kết quả trên leaderboard do version strategy nào tạo | B | A | `contracts/strategy.py` (`spec_hash`), bảng `experiments` (`spec`, `code_version`), `GET /api/experiments/{id}` | Bấm Top 1, gọi `GET /api/experiments/{id}`, đối chiếu `spec_hash` và `code_version` với `git log` |

Mỗi người chính hai câu, dự bị hai câu. Vì chưa biết vấn đáp theo nhóm hay từng người, buổi hỏi thử ngày 2 có một vòng mỗi người trả lời một câu không phải của mình.

## Tasks & Steps

### Ngày 1

Sáng, mỗi người làm phần mình (khoảng 3,5 giờ):

- [ ] A: đo độ trễ Binance đến chart trên máy demo, ghi vào `docs/measurements.md`; hoàn thiện ADR 0002 và 0003 từ bản nháp, đổi tên file theo bảng ADR.
- [ ] B: viết `docs/adr/README.md` (mẫu và mục lục) trước 9 giờ để ba người còn lại theo; hoàn thiện ADR 0004 và 0005.
- [ ] C: đo `duration_ms` và `EXPLAIN ANALYZE` truy vấn leaderboard trên máy demo; hoàn thiện ADR 0006, 0007, 0008.
- [ ] D: chạy lại benchmark 1, 2, 4 worker trên máy demo; tạo `docs/measurements.md` và gộp trước trưa; viết ADR 0001 bản để cả nhóm duyệt.

Chiều (khoảng 3,5 giờ):

- [ ] A: viết mục Realtime Flow và phần component của Market Data; điền dòng Load Balancer và CDN; viết câu 3 và 7.
- [ ] B: viết mục Strategy Flow và phần component của Strategy, Backtest, Evaluation; điền dòng Sharding và CQRS; viết câu 1 và 8.
- [ ] C: viết mục Search/Backtest Flow và phần component của Search, Ranking; điền dòng Cache, Queue và Worker, quyết định đã thay đổi; viết câu 2 và 4; viết bản đầu `docs/demo-script.md`.
- [ ] D: viết System Context, Container/Module decomposition, Data Flow, phần component của News và Sentiment; điền dòng Microservices và Kafka; viết câu 5 và 6; cập nhật README.

Tối, cả nhóm (khoảng 2 giờ):

- [ ] Duyệt ADR 0001 (20 phút).
- [ ] Diễn tập lần 1 trọn kịch bản, bấm giờ từng bước, có thể trên máy khác máy demo. Một người không thao tác ghi lại mọi lỗi và chỗ vượt giờ.
- [ ] Phân loại lỗi: chặn demo (sửa sáng ngày 2) hay không chặn (ghi vào mục hạn chế). Chỉ lỗi chặn demo được sửa.

### Ngày 2

Sáng (khoảng 3,5 giờ):

- [ ] Người sở hữu module sửa lỗi chặn demo của buổi tối hôm trước; mỗi lỗi một pull request.
- [ ] B: dẫn người ngoài nhóm (hoặc một máy sạch: tài khoản macOS mới hoặc bản WSL mới) làm theo README; B chỉ quan sát, ghi mọi chỗ người đó phải hỏi và tổng thời gian; D sửa README theo ghi chép.
- [ ] Rà chéo ADR theo cột "Rà"; người rà kiểm đủ sáu mục, có phương án đơn giản hơn, có số liệu và mọi đường dẫn file tồn tại.
- [ ] D: ghép tài liệu kiến trúc, thay số trong bảng V1–V4, kiểm mọi link giữa README, tài liệu kiến trúc, ADR, Architecture Fit, câu hỏi.
- [ ] B: chuẩn bị màn MACD (xem phần diễn tập). C: chuẩn bị màn đổi generator.

Chiều, cả nhóm (khoảng 3 giờ):

- [ ] Diễn tập lần 2 trên đúng máy demo, đúng mạng sẽ dùng nếu có thể, bấm giờ, gồm cả màn sửa code, màn lỗi, màn scale.
- [ ] Hỏi thử 8 câu (45 phút): một người đóng vai giảng viên, hỏi xoáy "vì sao không dùng phương án đơn giản hơn" và "số đó đo thế nào"; mỗi câu không quá 3 phút.
- [ ] D: sau diễn tập, xuất dữ liệu demo và quay video dự phòng.

Tối: mỗi người sửa tài liệu phần mình theo ghi chép diễn tập và hỏi thử; C cập nhật `docs/demo-script.md` với thời lượng thật.

### Ngày 3: dự phòng và nộp

- [ ] Sáng, D: chạy bảng kiểm tra cuối; CI xanh trên `main`; gắn tag `v1.0.0`; nộp theo danh sách file nộp.
- [ ] Sáng, cả nhóm: diễn tập nhanh lần 3 (30 phút) chỉ các bước từng lỗi hoặc vượt giờ.
- [ ] Chiều: không đổi code. Chỉ dùng để xử lý việc trễ của ngày 2.

## Diễn tập

Kịch bản 10 bước mục 46, ghi chi tiết trong `docs/demo-script.md`. Thời lượng là mục tiêu; diễn tập lần 1 sẽ chỉnh lại.

| Bước | Nội dung | Thao tác | Nói | Thời lượng | Dữ liệu phải có sẵn |
|---|---|---|---|---|---|
| 1 | BTCUSDT 4 chart `5m`, `15m`, `1h`, `4h` realtime | D | A | 1 phút | Nến bốn khung đã backfill; ingest chạy bốn stream |
| 2 | Chọn MA, RSI, Bollinger, Support/Resistance | A | B | 1 phút | Registry đủ bốn strategy |
| 3 | Bấm START SEARCH | A | C | 0,5 phút | Hai worker đang chạy; tham số search cho demo đã chốt sao cho leaderboard đổi trong 30 giây |
| 4 | Số candidate đã thử, candidate đang chạy | A | C | 1 phút | Như bước 3 |
| 5 | Leaderboard tự thay đổi | A | C | 1 phút | Bảng `experiments` trống của lần search này để thấy thứ hạng thay đổi |
| 6 | Bấm Top 1, chart hiện overlay và Buy/Sell | D | A | 1 phút | Như bước 5 |
| 7 | Metrics và bảng trade | D | B | 1 phút | Như bước 5 |
| 8 | Trang news với tỉ lệ tích cực, trung lập, tiêu cực | A | D | 1 phút | Tin BTC đã có sentiment |
| 9 | Đưa SentimentStrategy vào search space | A | D, B | 1 phút | Chuỗi sentiment phủ khoảng thời gian của dataset |
| 10 | Chạy lại vòng search có sentiment | A | C | 1,5 phút | Như bước 9 |

Các màn thêm sau 10 bước:

- [ ] Sửa code MACD (B thao tác và nói, 5 phút): từ `main` sạch, B tạo file `backend/app/strategy/strategies/macd.py` (gõ hoặc lấy từ nhánh `demo/macd` bằng `git checkout demo/macd -- <file>` nếu gõ trễ), thêm một dòng import trong `strategies/__init__.py`, khởi động lại `api` và `worker`, cho thấy `GET /api/strategies` có `macd` và chạy một backtest trên giao diện, rồi `git diff --stat` chỉ ra đúng hai file. Kết thúc bằng `git stash -u` (có `-u` vì file mới chưa được theo dõi) để trả `main` về trạng thái sạch. Các lệnh ghi sẵn trong `docs/demo-script.md`.
- [ ] Đổi generator (C thao tác và nói, 4 phút): chọn Domain-guided trên bảng điều khiển search và chạy; sau đó `git show --stat` trên commit đã thêm Domain-guided ở phase 3 để chứng minh chỉ có thư mục `search/generators/` và chỗ đăng ký đổi, `backend/app/backtest/` và phần ranking không đổi. Mã commit ghi sẵn trong `docs/demo-script.md`.
- [ ] Rút mạng (A nói, D thao tác, 3 phút): tắt Wi-Fi khoảng 60 giây, cho xem log ingest báo lỗi và thử kết nối lại, `GET /api/health` vẫn trả lời; bật lại, chart không thiếu nến. Đối chiếu bằng truy vấn đếm nến `1m` trong khoảng vừa mất.
- [ ] Tắt sentiment (D nói, A thao tác, 2 phút): `docker compose stop sentiment`; chart cập nhật, search chạy tiếp, trang news vẫn hiện tin đã phân tích; bật lại bằng `docker compose --profile sentiment up -d sentiment`.
- [ ] Dừng một worker (C nói, A thao tác, 2 phút): `docker kill` một container worker giữa lúc search chạy (giả lập worker chết đột ngột; `docker compose stop` thì worker chạy xong job rồi mới tắt); job đang dở được chạy lại, số job lỗi hiện trên màn hình trạng thái, search không dừng.
- [ ] Scale worker (C nói, D thao tác, 4 phút): `docker compose up -d --scale worker=1`, rồi 2, rồi 4; `GET /api/health` báo đúng số worker; chạy một đoạn ngắn và so với bảng trong `docs/measurements.md`, không chạy lại toàn bộ benchmark trước giảng viên.

Hai lần diễn tập trọn vẹn đều bấm giờ: lần 1 tối ngày 1, lần 2 chiều ngày 2 trên đúng máy demo. Tổng mục tiêu khoảng 30 phút cho 10 bước cộng sáu màn thêm. Người ghi chép đổi luân phiên để ai cũng được thao tác ít nhất một lần.

## Phương án dự phòng cho buổi demo

| Tình huống | Chuẩn bị trước | Cách xử lý tại chỗ |
|---|---|---|
| Mạng chậm hoặc Binance không truy cập được | Nến bốn khung đã nạp đến sát ngày demo; điện thoại phát mạng 4G làm mạng thứ hai | Chuyển sang mạng điện thoại; nếu vẫn không được, chart chạy trên dữ liệu đã có và nhóm nói thẳng realtime đang mất, dùng chính tình huống này làm màn câu hỏi 7; bước realtime chiếu bằng video |
| Model sentiment chưa tải | Model nằm trong volume trên máy demo; tin đã có sentiment trong database | Trang news vẫn hiện sentiment đã lưu; dùng tình huống này làm màn câu hỏi 5 |
| Máy demo hỏng | Máy dự phòng thứ hai đã `docker compose pull`/`build` và đã khôi phục bản xuất dữ liệu, đã chạy thử 10 bước sáng ngày 3 | Chuyển máy, khôi phục mất dưới 10 phút |
| Mọi thứ đều hỏng | Video quay màn hình toàn bộ diễn tập lần 2, lưu trên máy, USB và Google Drive | Chiếu video, trả lời câu hỏi bằng code trên GitHub |

Dữ liệu demo: D xuất database sau diễn tập lần 2 bằng `docker compose exec postgres pg_dump -U postgres -Fc cryptoinsight > demo-data.dump`, lưu ngoài repo (USB và Google Drive), thử khôi phục bằng `pg_restore` trên máy dự phòng. Không đưa file dump vào git.

## Bảng kiểm tra cuối

| Tiêu chí trong `plan.md` | Cách kiểm | Người kiểm |
|---|---|---|
| 1. `docker compose up` chạy trên macOS và Windows | Máy sạch theo README, cả một máy macOS và một máy Windows | B |
| 2. Trọn 10 bước không refresh trang | Diễn tập lần 2 | C |
| 3. Thêm MACD bằng một file và một lần đăng ký | `git diff --stat main...demo/macd` chỉ có file strategy, một dòng đăng ký và file test | B |
| 4. Đổi generator không sửa Backtester, Evaluator, Leaderboard | `git show --stat` commit Domain-guided | C |
| 5. Ngắt Binance rồi nối lại, không thiếu nến | Màn rút mạng, truy vấn đếm nến | A |
| 6. Tắt sentiment, chart và backtest vẫn chạy | Màn tắt sentiment | D |
| 7. Mỗi kết quả trên leaderboard truy ra spec, version, dataset | Thao tác câu hỏi 8 với ba dòng ngẫu nhiên của leaderboard | A |
| 8. Có số đo thông lượng 1, 2, 4 worker | `docs/measurements.md` có bảng đo trên máy demo | C |
| 9. Đủ sản phẩm nộp | Đối chiếu danh sách file nộp | D |

Danh sách file nộp (D đối chiếu với hình thức nộp của giảng viên): link repo GitHub tại tag `v1.0.0` hoặc file nén của tag đó; `README.md`; `docs/architecture-overview.md`; `docs/architecture-fit.md`; `docs/architecture-questions.md`; `docs/measurements.md`; `docs/adr/` gồm chín ADR; `docs/demo-script.md`; link video dự phòng.

## Verification

Chạy từ thư mục gốc của repo trên máy demo:

```bash
git status
docker compose up -d --build --scale worker=2
docker compose --profile sentiment up -d sentiment
curl http://localhost:8000/api/health
docker compose exec api pytest
docker compose exec api ruff check .
docker compose exec api pyright
cd frontend && npm run build && cd ..
gh run list --branch main --limit 1
ls docs/adr/0*.md | wc -l
grep -rn "ước lượng" docs/architecture-overview.md docs/architecture-fit.md
git diff --stat main...demo/macd
git tag --list 'v1.0.0'
```

Phase đạt khi:

- `git status` sạch; CI của commit cuối trên `main` xanh; tag `v1.0.0` trỏ vào commit đó.
- Có chín ADR, mỗi ADR đủ sáu mục, có phương án đơn giản hơn và điều kiện xem xét lại, có người rà khác người viết.
- Mọi chỗ còn chữ "ước lượng" đều kèm công thức; ba số đo bắt buộc lấy từ máy demo và có mã commit.
- Mọi đường dẫn file nhắc trong tài liệu tồn tại trong repo (người rà kiểm bằng `ls` hoặc `grep`).
- 8 câu hỏi đều có người chính, người dự bị, file cụ thể và thao tác demo; buổi hỏi thử không câu nào quá 3 phút.
- Hai lần diễn tập trọn vẹn đã bấm giờ, lần hai trên máy demo; video và bản xuất dữ liệu đã lưu ở hai nơi.
- Một người ngoài nhóm hoặc một máy sạch chạy được hệ thống chỉ bằng README.
- Chín tiêu chí trong bảng kiểm tra cuối đều đạt.

## Rủi ro

| Rủi ro | Cách xử lý |
|---|---|
| Khối lượng tài liệu vượt hai ngày, nhất là C (ba ADR, ba dòng Architecture Fit, hai câu hỏi, kịch bản demo) | ADR nháp 0007 và 0008 phải có từ phase 2–3; nếu C quá tải, B nhận viết `docs/demo-script.md`, C chỉ rà |
| Diễn tập lộ lỗi chặn demo vào tối ngày 2 | Sáng ngày 3 chỉ sửa lỗi chặn demo; nếu không sửa kịp thì bước đó chạy bằng video và ghi vào mục hạn chế |
| Số đo trên máy demo khác số phase 3 | Lấy số trên máy demo làm số chính thức, giữ số phase 3 kèm cấu hình máy để giải thích chênh lệch |
| Cách đo độ trễ đến chart của phase 3 chưa xong | A làm ngay sáng ngày 1 theo đúng cách đã ghi ở phase 3 (so lúc frontend nhận message với thời điểm đóng nến `1m`) và ghi rõ giới hạn |
| Máy demo thiếu RAM khi chạy FinBERT cùng 4 worker | Thử ở diễn tập lần 2; nếu thiếu, tắt sentiment trong màn scale và nói rõ lý do |
| Tài liệu nhắc tên file hoặc event không còn đúng | Người rà kiểm mọi đường dẫn bằng `grep`; tên event lấy từ `contracts/events.py` |
| Không tìm được người ngoài nhóm | Dùng máy sạch (tài khoản macOS mới hoặc bản WSL mới) |
| Một thành viên vắng buổi vấn đáp | Người dự bị trả lời câu của người vắng; buổi hỏi thử có vòng trả lời chéo |
| Lỡ gộp nhánh `demo/macd` vào `main` làm màn MACD mất ý nghĩa | Nhánh `demo/macd` chỉ dùng cho diễn tập; D kiểm `GET /api/strategies` trên `main` không có `macd` trước khi gắn tag |

## Câu hỏi còn mở

- Máy nào là máy demo, máy nào dự phòng, và phòng vấn đáp có mạng truy cập được Binance không.
- Hình thức vấn đáp (cả nhóm hay từng người) và hình thức nộp (link repo, file nén, có cần video không).
- Có được sửa code trực tiếp trên máy demo trước giảng viên không, hay chỉ chiếu nhánh đã chuẩn bị.
