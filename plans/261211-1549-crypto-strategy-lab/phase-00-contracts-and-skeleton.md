---
phase: 0
title: "Hợp đồng chung và khung repo"
status: in-progress
priority: P1
effort: "2d"
dependencies: []
---

# Phase 0: Hợp đồng chung và khung repo

Thời gian: 12–13/12. Cả nhóm làm cùng nhau, tổng khoảng 18 giờ công.

Tài liệu nền: [tổng quan kiến trúc](../../docs/architecture-overview.md), [phân công](team-ownership.md), [kế hoạch tổng quát](plan.md).

## Goal

Chốt mọi thứ mà bốn lát cắt cùng dùng và dựng một repo chạy được bằng một lệnh, để từ phase 1 mỗi người làm độc lập mà khi ghép vẫn khớp.

## Ngoài phạm vi của phase này

- Logic nghiệp vụ: chưa kết nối Binance, chưa có strategy, backtest, search hay thu thập tin.
- Bảng trong database: mỗi người tự thêm migration cho phần mình ở phase 1.
- Giao diện thật: frontend chỉ có khung và một trang kiểm tra kết nối.

## Việc cần chuẩn bị trước ngày 12/12

- Mỗi người cài Git, Docker Desktop, Node bản LTS và `uv`.
- Máy Windows bật WSL2 và clone repo vào trong WSL, không đặt ở ổ `C:\`.
- Chủ repo mời ba người còn lại làm collaborator trên GitHub.
- Nhóm chốt ai nhận vai A, B, C, D.

## Quyết định cần chốt trong buổi họp đầu

Mỗi dòng đã có đề xuất sẵn; buổi họp chỉ cần đồng ý hoặc sửa.

| Chủ đề | Đề xuất |
|---|---|
| Thời gian | Mọi mốc thời gian là UTC, kiểu số nguyên mili giây; chỉ đổi sang giờ địa phương ở frontend |
| Cặp tiền và khung thời gian | Cặp tiền viết liền kiểu `BTCUSDT`; khung thời gian là một trong `1m`, `5m`, `15m`, `30m`, `1h`, `2h`, `4h`, `1d` |
| Tín hiệu | `BUY`, `SELL`, `HOLD` |
| Giá và khối lượng | Kiểu `float` |
| Lãi lỗ của một trade | `pnl_pct` là tỉ lệ, ví dụ 0,05 nghĩa là 5% |
| Tên trường JSON | `snake_case` ở cả backend lẫn API; kiểu TypeScript của frontend sinh tự động từ OpenAPI |
| Định danh strategy | `spec_hash` là SHA-256 của JSON đã sắp xếp khóa của `StrategySpec`. Hàm hash không tự điền tham số mặc định: bên tạo spec (API, generator) điền đủ tham số trước khi hash; `20` và `20.0` cho cùng hash |
| Định danh dữ liệu | `DatasetRef` gồm sàn, cặp tiền, khung thời gian, thời điểm bắt đầu và kết thúc |
| Version code | Mỗi kết quả experiment lưu mã commit git của bản code đã chạy |
| Quy trình git | Nhánh `feat/<module>-<mô-tả>`, gộp vào `main` qua pull request có một người xem, commit theo conventional commits |
| Migration | Trước khi tạo migration mới phải báo nhóm và cập nhật `main`, vì chuỗi migration là tuyến tính |
| Cổng | `api` 8000, frontend 5173, PostgreSQL 5432, Redis 6379 |
| Database | User mặc định `postgres`, database `cryptoinsight`; đổi được qua `.env` |

Trường `exchange` có mặt trong `Candle` và `DatasetRef` ngay từ đầu, dù hiện chỉ có Binance. Nhờ vậy thêm sàn thứ hai sau này không phải đổi hợp đồng.

## Hợp đồng dữ liệu

Viết bằng Pydantic trong `backend/app/contracts/`. Danh sách trường dưới đây là bản nháp để buổi họp duyệt.

| Kiểu | Trường chính | File |
|---|---|---|
| `Candle` | `exchange`, `symbol`, `timeframe`, `open_time`, `open`, `high`, `low`, `close`, `volume`, `is_closed` | `market.py` |
| `DatasetRef` | `exchange`, `symbol`, `timeframe`, `start_time`, `end_time`; có hàm `key()` trả chuỗi định danh chuẩn để mọi module dùng chung | `market.py` |
| `Signal` | Enum `BUY`, `SELL`, `HOLD` | `strategy.py` |
| `StrategyMeta` | `id`, `version`, `name`, `category`, `params` (mỗi tham số có tên, kiểu, khoảng giá trị, mặc định), `overlays` (mỗi overlay khai báo `kind`, `pane`, `label` để giao diện biết trước cần vẽ gì) | `strategy.py` |
| `StrategyContext` | `candles` (bảng nến theo `open_time`), `timeframe`, `params` | `strategy.py` |
| `StrategySpec` | Nút đơn: `strategy_id`, `strategy_version`, `params`. Nút tổ hợp: `combiner` (`type` là `majority` hoặc `weighted`; `weights` theo đúng thứ tự `children`, bỏ qua khi `majority`; `threshold` trong khoảng (0, 1]) và `children` | `strategy.py` |
| `Overlay` | `kind` (`line`, `band`, `zone`, `marker`), `pane` (`price` hoặc `separate`), `label`, `points` (danh sách `OverlayPoint` gồm `time`, `value`, `upper`, `lower`, `text`; các trường ngoài `time` cho phép null. `line` dùng `value`; `band` dùng `upper`, `lower` và `value` cho đường giữa; `zone` dùng `upper`, `lower`; `marker` dùng `value` là giá và `text` là `BUY` hoặc `SELL`) | `overlay.py` |
| `Trade` | `entry_time`, `entry_price`, `exit_time`, `exit_price`, `side`, `pnl_pct` | `backtest.py` |
| `Metrics` | `total_return` và `max_drawdown` là tỉ lệ (`max_drawdown` âm hoặc bằng 0), `win_rate`, `num_trades`; tùy chọn `profit_factor`, `sharpe` | `backtest.py` |
| `BacktestJob` | `job_id`, `search_run_id` (null khi backtest gọi từ API), `spec`, `spec_hash`, `dataset` | `backtest.py` |
| `ExperimentResult` | `experiment_id`, `spec`, `spec_hash`, `dataset`, `status` (`completed` hoặc `failed`), `error`, `metrics` và `score` (null cho đến khi có evaluator và ranking), `code_version`, `duration_ms`, `created_at` | `backtest.py` |
| `SearchRun` | `id`, `generator`, `dataset`, `strategy_ids`, `stop_conditions`, `status`, `candidates_tested`, `failed_jobs`, `in_flight` (nhãn các candidate đang chạy), `best_score`, `best_experiment_id`, `elapsed_ms`, `stop_reason` | `search.py` |
| `LeaderboardEntry` | `rank`, `experiment_id`, `label`, `metrics`, `score` | `search.py` |
| `NewsItem` | `id` (SHA-256 của URL đã chuẩn hóa), `title`, `content`, `source`, `url`, `published_at`, `crawled_at`, `related_coins` | `news.py` |
| `SentimentResult` | `news_id`, `label` (`positive`, `neutral` hoặc `negative`), `score`, `model_version`, `analyzed_at` | `news.py` |

`category` của strategy là một trong `trend`, `momentum`, `volatility`, `structure`, `information`. `status` của `SearchRun` là một trong `idle`, `running`, `paused`, `stopped`, `completed`.

## Interface giữa các module

Khai báo bằng `Protocol`, chỉ có chữ ký hàm, chưa có phần cài đặt. Mỗi interface nằm trong module của người sở hữu.

| Interface | Hàm | Người sở hữu |
|---|---|---|
| `MarketDataProvider` | `fetch_candles(dataset)`, `stream_candles(symbol, timeframe)` | A |
| `Strategy` | `meta()`, `analyze(context)` nhận `StrategyContext` và trả về `pandas.Series` các `Signal` có cùng index `open_time` (cùng độ dài và thứ tự) với bảng nến, `overlays(context)` | B |
| `Combiner` | `combine(signals)` | B |
| `StrategyGenerator` | `propose(n)` trả về danh sách `StrategySpec`, `feedback(results)` | C |
| `JobQueue` | `enqueue(job)`, `status(job_id)` | C |
| `EventBus` | `publish(event)`, `subscribe(event_type, handler)`; có hai bản cài đặt trên Redis, bản đồng bộ cho worker và bản bất đồng bộ cho `api`; kênh Redis đặt tên `events:{type}` | C |
| `NewsProvider` | `fetch()` trả về danh sách `NewsItem` | D |
| `SentimentAnalyzer` | `analyze(item)` trả về `SentimentResult` | D |

## Event

Mọi event dùng chung một vỏ: `type`, `occurred_at`, `payload`. Khai báo trong `backend/app/contracts/events.py`, truyền qua Redis pub/sub.

| Event | Bên phát | Bên nhận | Nội dung |
|---|---|---|---|
| `CandleUpdated` | Market ingest | Gateway | `Candle` đang hình thành |
| `CandleClosed` | Market ingest | Gateway | `Candle` đã đóng |
| `StrategyGenerated` | Search | Số liệu quan sát | `search_run_id`, `spec_hash` |
| `BacktestStarted` | Worker | Search, gateway | `job_id`, `spec_hash` |
| `BacktestCompleted` | Worker | Search | `job_id`, `experiment_id`, `num_trades`, kết quả hoặc lỗi |
| `StrategyEvaluated` | Worker | Ranking | `experiment_id`, `metrics` |
| `LeaderboardUpdated` | Ranking | Gateway | `exchange`, `symbol`, `timeframe` và danh sách `LeaderboardEntry` mới |
| `SearchStatusChanged` | Search | Gateway | `SearchRun` |
| `NewsCollected` | News | Sentiment | `news_id` |
| `SentimentAnalyzed` | Sentiment | Gateway | `SentimentResult` |

## API

Bản nháp để frontend và backend cùng dựa vào. Phase 0 chỉ cài `GET /api/health` và `/ws`; các endpoint còn lại do từng người cài ở phase 1 và 2.

| Endpoint | Mục đích | Người sở hữu |
|---|---|---|
| `GET /api/health` | Trạng thái PostgreSQL, Redis, số worker đang chạy. Luôn trả HTTP 200; `status` là `ok` khi cả hai kết nối được và có ít nhất một worker, ngược lại là `degraded` | D |
| `GET /api/candles` | Nến lịch sử theo cặp tiền, khung thời gian, khoảng thời gian | A |
| `GET /api/strategies` | Danh sách `StrategyMeta` từ registry | B |
| `POST /api/backtests` | Đẩy một backtest cho một spec và dataset vào queue | C |
| `GET /api/experiments/{id}` | Kết quả, kèm `/trades` và `/overlays` | B |
| `POST /api/search-runs` | Bắt đầu một lần search | C |
| `POST /api/search-runs/{id}/pause`, `/resume`, `/stop` | Điều khiển vòng search | C |
| `GET /api/search-runs/{id}` | Trạng thái và tiến trình | C |
| `GET /api/leaderboard` | Top-K theo cặp tiền, khung thời gian, tiêu chí sắp xếp | C |
| `GET /api/news` | Tin đã có sentiment theo coin | D |
| `GET /api/news/sentiment-summary` | Tỉ lệ tích cực, trung lập, tiêu cực | D |

WebSocket dùng một kết nối `/ws`. Frontend gửi `subscribe` hoặc `unsubscribe` kèm tên kênh:

- `candles:{exchange}:{symbol}:{timeframe}`
- `search:{run_id}`
- `leaderboard:{exchange}:{symbol}:{timeframe}`
- `news:{coin}`

Tên kênh nến và leaderboard có `exchange` để hai sàn cùng một cặp tiền không trùng kênh; frontend lấy tên sàn từ dữ liệu, không ghi cứng trong code. Mỗi message server gửi xuống có ba trường: `channel` (tên kênh), `type` (loại dữ liệu) và `data`.

## Files to Create / Modify

- Create: `docker-compose.yml`, `.env.example`, `README.md`
- Create: `.github/workflows/ci.yml`
- Create: `backend/pyproject.toml`, `backend/uv.lock`, `backend/Dockerfile`, `backend/sentiment.Dockerfile`
- Create: `backend/alembic.ini`, `backend/migrations/env.py`
- Create: `backend/app/main.py`, `backend/app/config.py`, `backend/app/db.py`, `backend/app/worker.py`
- Create: `backend/app/contracts/` gồm `market.py`, `strategy.py`, `overlay.py`, `backtest.py`, `search.py`, `news.py`, `events.py`
- Create: `backend/app/market_data/provider.py`, `backend/app/strategy/base.py`, `backend/app/search/generator.py`, `backend/app/search/job_queue.py`, `backend/app/events/bus.py`, `backend/app/news/provider.py`, `backend/app/news/sentiment.py`
- Create: `backend/app/api/health.py`, `backend/app/api/ws.py`
- Create: `backend/tests/test_contracts.py`, `backend/tests/test_health.py`
- Create: `frontend/` bằng Vite với React và TypeScript, kèm `frontend/src/api/schema.d.ts` sinh từ OpenAPI

So với cấu trúc thư mục dự kiến trong tài liệu kiến trúc, bản này thêm thư mục `events/` cho `EventBus`.

## Tasks & Steps

### Ngày 1 (12/12)

Buổi họp đầu, cả nhóm, khoảng 2 giờ:

- [ ] Phân vai A, B, C, D và ghi vào `team-ownership.md`.
- [ ] Duyệt bảng quyết định chung.
- [ ] Đi qua bảng hợp đồng dữ liệu, event và API; ghi lại chỗ cần sửa.

Sau buổi họp, mỗi người một nhánh:

- [x] D: tạo `docker-compose.yml` với năm service `postgres`, `redis`, `api`, `worker`, `sentiment`. Service `sentiment` đặt trong profile riêng để mặc định không khởi động.
- [x] D: tạo `backend/pyproject.toml` với `uv`, cố định version Python, nhóm dependency riêng cho sentiment; tạo `backend/Dockerfile` và `.env.example`.
- [x] D: viết `backend/app/db.py` (engine SQLAlchemy đồng bộ, session, `Base`) và cấu hình Alembic kết nối PostgreSQL, chưa có migration nào.
- [x] B: viết các kiểu trong `contracts/` (trừ `events.py`) và hàm tính `spec_hash`.
- [x] B: khai báo `Strategy` và `Combiner` trong `strategy/base.py`.
- [x] C: viết `contracts/events.py`; khai báo `EventBus`, `JobQueue`, `StrategyGenerator`.
- [x] C: viết `worker.py` khởi động một RQ worker nghe hàng đợi `backtest`.
- [x] A: dựng `frontend/` bằng Vite; cấu hình proxy `/api` và `/ws` sang cổng 8000; khung giao diện có thanh điều hướng với bốn mục Chart, Search, Leaderboard, News.
- [x] A: khai báo `MarketDataProvider`.

### Ngày 2 (13/12)

- [x] D: viết `GET /api/health` kiểm tra PostgreSQL, Redis và đếm số RQ worker đang chạy; viết `test_health.py`.
- [x] D: viết `backend/sentiment.Dockerfile` cài `torch` bản CPU và lưu model vào volume; build thử một lần.
- [x] D: viết `.github/workflows/ci.yml` chạy `ruff`, `pyright`, `pytest` và build frontend.
- [x] D: viết `README.md` với các bước cài đặt và chạy; khai báo `NewsProvider`, `SentimentAnalyzer`.
- [x] C: viết `/ws` nhận `subscribe` và `unsubscribe`, trả lời xác nhận; viết hàm `broadcast(channel, message_type, data)` để các module phát dữ liệu xuống đúng kênh; `message_type` là trường `type` của message. Chưa có module nào phát dữ liệu ở phase này.
- [x] B: viết `test_contracts.py`: mỗi kiểu chuyển sang JSON rồi đọc lại phải giữ nguyên; hai spec giống nhau nhưng khác thứ tự khóa phải cho cùng `spec_hash`; hai spec khác tham số phải cho `spec_hash` khác nhau.
- [x] A: sinh `schema.d.ts` từ OpenAPI; trang kiểm tra hiển thị kết quả `GET /api/health` và trạng thái kết nối `/ws`.
- [ ] Cả nhóm: xem và gộp các pull request vào `main`.
- [ ] Cả nhóm: mỗi người chạy `docker compose up` trên máy mình, ít nhất một máy macOS và một máy Windows.

Buổi họp chốt, cả nhóm, khoảng 1 giờ:

- [ ] Mỗi người nói dữ liệu vào và ra của phần mình bằng các kiểu đã chốt.
- [ ] Gắn tag git `contracts-v0`. Từ đây, sửa `contracts/` phải báo cả nhóm.
- [ ] Cập nhật cấu trúc thư mục trong `docs/architecture-overview.md` nếu có thay đổi.

## Verification

Chạy từ thư mục gốc của repo:

```bash
docker compose up -d --build
curl http://localhost:8000/api/health
docker compose exec api pytest
docker compose exec api ruff check .
docker compose exec api pyright
cd frontend && npm install && npm run build
```

Phase đạt khi:

- `GET /api/health` báo PostgreSQL và Redis kết nối được và có ít nhất một worker.
- Tăng worker bằng `docker compose up -d --scale worker=3` thì `GET /api/health` báo ba worker.
- `pytest`, `ruff`, `pyright` và build frontend đều qua, cả trên máy lẫn trên CI.
- Trang kiểm tra của frontend hiện trạng thái từ backend và kết nối `/ws` thành công.
- Các bước trên chạy được trên ít nhất một máy macOS và một máy Windows.
- Image `sentiment` build được trên máy của D.
- Tag `contracts-v0` đã có trên `main`.

## Rủi ro

| Rủi ro | Cách xử lý |
|---|---|
| Bàn hợp đồng quá lâu, ăn vào thời gian phase 1 | Giới hạn buổi họp 2 giờ; chỗ nào chưa chắc thì chốt theo đề xuất và ghi lại để xem lại cuối phase 1 |
| Docker trên Windows chậm hoặc không tự nạp lại code | Clone repo trong WSL; kiểm tra ngay ngày 12/12, không để đến ngày 13 |
| Image sentiment nặng, build lâu | Chỉ D build ở phase này; ba người còn lại không khởi động service `sentiment` |
| Hợp đồng thiếu trường, đến phase 1 mới phát hiện | Chấp nhận sửa trong phase 1 theo quy trình báo nhóm; tag `contracts-v0` là mốc để so sánh |
| Bốn người cùng sửa `pyproject.toml` gây xung đột | D tạo file này trước và gộp sớm trong ngày 1; người khác thêm dependency qua pull request nhỏ |

## Câu hỏi còn mở

- Ai nhận vai A, B, C, D.
- Username GitHub của ba thành viên còn lại để mời vào repo.
