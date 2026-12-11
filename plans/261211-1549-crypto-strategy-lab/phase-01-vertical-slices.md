---
phase: 1
title: "Từng lát cắt chạy riêng"
status: pending
priority: P1
effort: "5d"
dependencies: [0]
---

# Phase 1: Từng lát cắt chạy riêng

Thời gian: 14–18/12 (thứ Hai đến thứ Sáu). Bốn người làm song song, mỗi người khoảng 12–15 giờ công, tổng khoảng 55 giờ.

Tài liệu nền: [phase 0](phase-00-contracts-and-skeleton.md) (hợp đồng dữ liệu, interface, event, API, cấu trúc thư mục), [tổng quan kiến trúc](../../docs/architecture-overview.md), [phân công](team-ownership.md). Đề bài: module 1, 3, 4, 6, 7, 10 và mục 32, 37, 44.

## Goal

Mỗi lát cắt chạy được độc lập trên dữ liệu thật theo đúng hợp đồng `contracts-v0`: chart BTCUSDT realtime qua backend, backtest MA và RSI bằng dòng lệnh, một backtest đi từ API qua queue đến worker và được lưu, tin BTC được thu thập định kỳ và lưu không trùng.

## Ngoài phạm vi của phase này

- Backoff tăng dần và bù nến thiếu khi Binance mất kết nối (phase 3). Phase 1 chỉ kết nối lại sau một khoảng chờ cố định và không bù nến.
- Bốn chart, đổi timeframe, vẽ overlay và điểm Buy/Sell trên chart (phase 2). Phase 1 chỉ có một chart nến.
- Bollinger, Support/Resistance, composite và combiner, evaluator tính metrics, bảng `trades`, `GET /api/strategies`, `GET /api/experiments/{id}` (phase 2).
- Vòng search có stop condition, pause và resume, ranking, leaderboard (phase 2). Phase 1 chỉ có Random generator đứng riêng.
- Chạy model sentiment, `GET /api/news/sentiment-summary`, trang news (phase 2).
- Phí giao dịch, lệnh short, nhiều vị thế cùng lúc, Stop Loss.

## Phụ thuộc và điểm giao nhau

| Người chờ | Người giao | Thứ được giao | Hạn |
|---|---|---|---|
| A, B, C, D | D | `backend/tests/conftest.py` có database test và Redis test; `backend/app/db.py` đã có từ phase 0 | Trưa 14/12 |
| A, D | C | `RedisEventBus` và `AsyncRedisEventBus` trong `backend/app/events/redis_bus.py` | Tối 14/12 |
| B, C | A | `CandleRepository.get_range(dataset)` và dữ liệu BTCUSDT khung `1h` từ 01/09 đến 01/12 đã nạp bằng backfill | Tối 15/12 |
| C | B | `registry.build(spec)`, `registry.list_meta()`, `run_backtest(spec, candles)` bản tối giản | Tối 15/12 |
| Cả nhóm | D | Thứ tự migration trên `main`: `candles`, `news_items`, `experiments` | Theo từng pull request |

Quy tắc chờ: không ai đứng chờ. C dùng `stub_backtest` cho đến khi B giao; B viết test với nến dựng tay trong test cho đến khi A giao repository; A dùng log của ingest để kiểm tra cho đến khi gateway nghe được event.

## Files to Create / Modify

Phần chung (D):

- Create: `backend/tests/conftest.py`
- Modify: `backend/migrations/env.py` (nạp metadata của mọi `models.py`), `.github/workflows/ci.yml` (thêm PostgreSQL, Redis, bước kiểm tra một head migration), `docker-compose.yml`, `.env.example`, `backend/pyproject.toml`

Danh sách file riêng của từng người nằm trong phần của người đó bên dưới. Mọi migration nằm trong `backend/migrations/versions/`.

## Tasks & Steps

### Vai A: Market Data và Chart

Bảng `candles` (migration `create_candles`):

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `exchange` | `text` | Khóa chính, giá trị `binance` |
| `symbol` | `text` | Khóa chính, ví dụ `BTCUSDT` |
| `timeframe` | `text` | Khóa chính, một trong tám giá trị đã chốt |
| `open_time` | `bigint` | Khóa chính, mili giây UTC |
| `open`, `high`, `low`, `close`, `volume` | `double precision` | Không null |

Khóa chính ghép (`exchange`, `symbol`, `timeframe`, `open_time`) cũng là index cho truy vấn theo khoảng thời gian. Chỉ nến đã đóng được ghi vào bảng; nến đang hình thành chỉ đi qua pub/sub.

File tạo mới:

- `backend/app/market_data/binance.py`: `BinanceProvider` cài `MarketDataProvider`; hàm chuyển một dòng kline REST và một message kline WebSocket thành `Candle`.
- `backend/app/market_data/models.py`: bảng `candles` bằng SQLAlchemy.
- `backend/app/market_data/repository.py`: `CandleRepository` với `upsert_many`, `get_range(dataset, limit)`.
- `backend/app/market_data/backfill.py`: lệnh `python -m app.market_data.backfill` nạp lịch sử theo cặp tiền, khung thời gian, ngày bắt đầu và kết thúc.
- `backend/app/market_data/ingest.py`: tác vụ nền đọc `stream_candles`, phát `CandleUpdated` hoặc `CandleClosed`, ghi nến đã đóng.
- `backend/app/market_data/gateway.py`: tác vụ nền nghe hai event trên, chuyển thành message của kênh `candles:{exchange}:{symbol}:{timeframe}`.
- `backend/app/api/candles.py`: `GET /api/candles`.
- `frontend/src/api/candles.ts`, `frontend/src/realtime/ws-client.ts`, `frontend/src/features/chart/candle-chart.tsx`, `frontend/src/pages/chart-page.tsx`.
- `backend/tests/fixtures/binance_klines_rest.json`, `backend/tests/fixtures/binance_kline_ws.json`: phản hồi thật của Binance ghi lại một lần, dùng làm đầu vào test.

File sửa: `backend/app/main.py` (lifespan khởi động ingest và gateway, gắn router), `backend/app/config.py` (`BINANCE_REST_URL`, `BINANCE_WS_URL`, `MARKET_STREAMS` mặc định `BTCUSDT:1m`, `MARKET_INGEST_ENABLED`), `frontend/src/App.tsx`, `frontend/package.json` (thêm `lightweight-charts`), `frontend/src/api/schema.d.ts` (sinh lại).

Các bước:

- [ ] 14/12: viết migration và `models.py` cho `candles`; báo nhóm trước khi gộp migration.
- [ ] 14/12: viết `BinanceProvider.fetch_candles`: gọi `/api/v3/klines`, lặp trang 1.000 nến cho đến hết khoảng của `DatasetRef`, chỉ trả nến đã đóng.
- [ ] 15/12: viết `CandleRepository.upsert_many` bằng `INSERT ... ON CONFLICT` theo khóa chính, cập nhật giá trị khi trùng; viết `get_range` trả nến tăng dần theo `open_time`.
- [ ] 15/12: viết `backfill.py`, nạp BTCUSDT `1h` từ 01/09/2026 đến 01/12/2026 và BTCUSDT `1m` cho 2 ngày gần nhất; báo B và C khi xong.
- [ ] 15/12: viết `stream_candles` dùng `websockets` với stream `<symbol>@kline_<timeframe>`, trả từng `Candle` có `is_closed` lấy từ trường đóng nến của Binance.
- [ ] 16/12: viết `ingest.py`: mỗi `Candle` nhận được phát `CandleUpdated`, nếu đã đóng thì phát thêm `CandleClosed` và ghi qua repository bằng `asyncio.to_thread`. Mọi ngoại lệ từ kết nối được bắt và ghi log mức error; ingest chờ 5 giây rồi kết nối lại, lặp cho đến khi được. Tiến trình `api` không bị ảnh hưởng. Nến bị lỡ trong lúc mất kết nối chưa được bù ở phase này.
- [ ] 16/12: viết `gateway.py` subscribe hai event qua `AsyncRedisEventBus`; gateway không import gì từ `binance.py`.
- [ ] 16/12: viết `GET /api/candles` nhận `symbol`, `timeframe`, `start_time`, `end_time`, `limit` (mặc định 500, tối đa 1.000), `exchange` mặc định `binance`; trả danh sách `Candle`.
- [ ] 17/12: frontend: `ws-client.ts` giữ một kết nối `/ws`, gửi `subscribe` và gọi callback theo kênh; `candle-chart.tsx` nạp lịch sử từ `GET /api/candles` rồi cập nhật nến cuối từ kênh `candles:binance:BTCUSDT:1m`. Đổi mili giây sang giây chỉ ở frontend.
- [ ] 17/12: sinh lại `schema.d.ts`; `npm run build` qua.
- [ ] 18/12: viết ADR nháp cho quyết định "một kết nối Binance, gateway phát lại qua pub/sub" tại `docs/adr/`.

Test phải viết:

- `backend/tests/market_data/test_binance_mapping.py`: dữ liệu mẫu REST và WebSocket chuyển đúng thành `Candle`, đúng `is_closed`, đúng mili giây UTC.
- `backend/tests/market_data/test_candle_repository.py`: ghi cùng một nến hai lần còn một dòng và giá trị là bản sau; `get_range` trả đúng khoảng và thứ tự.
- `backend/tests/market_data/test_gateway.py`: một `CandleUpdated` phát lên Redis đến được người subscribe kênh `candles:binance:BTCUSDT:1m` và không đến kênh khác.
- `backend/tests/api/test_candles_api.py`: sai `timeframe` trả 422; khoảng không có dữ liệu trả danh sách rỗng.

Mốc cuối phase của A: chart BTCUSDT `1m` trên frontend cập nhật mỗi giây mà không refresh, tab Network của trình duyệt không có kết nối nào tới Binance; ngắt mạng máy trong 30 giây thì `GET /api/health` vẫn trả lời, và khi có mạng lại chart tự cập nhật tiếp mà không phải khởi động lại `api`.

### Vai B: Strategy và Backtest

B không có bảng trong phase 1. `StrategySpec` được lưu bên trong bảng `experiments` của C; bảng `trades` thuộc phase 2.

File tạo mới:

- `backend/app/strategy/registry.py`: `register`, `get(strategy_id, version)`, `list_meta()`, `build(spec)` kiểm tra tham số theo schema trong `StrategyMeta`, báo lỗi khi trùng (`id`, `version`) hoặc tham số sai.
- `backend/app/strategy/indicators.py`: SMA và RSI (làm mượt kiểu Wilder) trên chuỗi pandas.
- `backend/app/strategy/strategies/__init__.py`: nơi duy nhất đăng ký strategy, mỗi strategy một dòng import.
- `backend/app/strategy/strategies/ma_crossover.py`: id `ma_crossover`, version `1`, category `trend`, tham số `fast_period` và `slow_period` có khoảng và mặc định 20, 50; `BUY` khi đường nhanh cắt lên, `SELL` khi cắt xuống; overlay hai đường `line` ở pane `price`.
- `backend/app/strategy/strategies/rsi.py`: id `rsi`, version `1`, category `momentum`, tham số `period`, `buy_threshold`, `sell_threshold` mặc định 14, 30, 70; overlay đường RSI ở pane `separate`.
- `backend/app/backtest/backtester.py`: `run_backtest(spec, candles)` trả danh sách `Trade`.
- `backend/app/backtest/cli.py`: lệnh `python -m app.backtest.cli` in bảng trade.

File sửa: `backend/app/strategy/base.py` thêm `StrategyContext` (nến dạng DataFrame theo `open_time`, `timeframe`, `params`).

Các bước:

- [ ] 14/12: viết `StrategyContext`, `indicators.py`, `registry.py`.
- [ ] 14/12: viết `ma_crossover.py` và `rsi.py`; `analyze` trả chuỗi `Signal` cùng độ dài và index với nến; `overlays` trả danh sách `Overlay`. Strategy không import database, Redis hay Binance.
- [ ] 15/12: viết `run_backtest` theo luật: bỏ nến có `is_closed` sai; tín hiệu tính ở giá đóng của nến t được khớp ở giá mở của nến t+1; chỉ long, mỗi lúc một vị thế; `BUY` khi đang trống thì mở, `SELL` khi đang giữ thì đóng, các tín hiệu khác bỏ qua; vị thế còn mở ở cuối dữ liệu được đóng ở giá đóng của nến cuối; `pnl_pct` là tỉ lệ `exit_price / entry_price - 1`. Spec tổ hợp báo `NotImplementedError` (phase 2).
- [ ] 15/12 tối: gộp registry và backtester vào `main`, báo C chữ ký hàm. Đây là mốc nút thắt của phase.
- [ ] 16/12: viết `cli.py` nhận `--strategy`, `--params` (JSON), `--symbol`, `--timeframe`, `--start`, `--end` (ngày ISO, UTC), đọc nến qua `CandleRepository.get_range` của A, in bảng gồm thời điểm vào, giá vào, thời điểm ra, giá ra, `pnl_pct` và tổng số trade.
- [ ] 17/12: chạy CLI với MA và RSI trên dữ liệu `1h` thật, đối chiếu tay 2 trade đầu với chart Binance.
- [ ] 18/12: viết ADR nháp cho "strategy tự mô tả và đăng ký qua registry" tại `docs/adr/`.

Test phải viết:

- `backend/tests/strategy/test_indicators.py`: SMA và RSI khớp giá trị tính tay trên chuỗi 20 giá dựng trong test.
- `backend/tests/strategy/test_registry.py`: đăng ký trùng báo lỗi; `build` với tham số ngoài khoảng báo lỗi; `list_meta` có đủ `ma_crossover` và `rsi`.
- `backend/tests/strategy/test_ma_crossover.py`, `backend/tests/strategy/test_rsi.py`: chuỗi giá dựng sẵn cho tín hiệu `BUY` và `SELL` đúng nến mong đợi; overlay đúng `kind` và `pane`.
- `backend/tests/backtest/test_backtester.py`: khớp ở giá mở nến kế tiếp; không có hai vị thế chồng nhau; `SELL` khi đang trống bị bỏ qua; nến chưa đóng ở cuối không tạo tín hiệu; vị thế mở được đóng ở nến cuối; mọi `Trade` có `side` long và `entry_time` nhỏ hơn `exit_time`.

Mốc cuối phase của B: lệnh CLI chạy MA và RSI trên BTCUSDT `1h` (01/09–01/12) in ra danh sách trade; chạy hai lần cho cùng kết quả.

### Vai C: Queue, Worker, Event và Generator

Bảng `experiments` (migration `create_experiments`):

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `experiment_id` | `text` | Khóa chính, bằng `job_id` |
| `search_run_id` | `text` | Có thể null khi backtest gọi từ API |
| `spec` | `jsonb` | `StrategySpec` đầy đủ |
| `spec_hash` | `text` | Index |
| `exchange`, `symbol`, `timeframe` | `text` | Thuộc `DatasetRef` |
| `start_time`, `end_time` | `bigint` | Mili giây UTC |
| `status` | `text` | `completed` hoặc `failed`; dòng `failed` được ghi đè khi job chạy lại |
| `error` | `text` | Có thể null |
| `metrics` | `jsonb` | Null trong phase 1, evaluator của B điền từ phase 2 |
| `score` | `double precision` | Null trong phase 1 |
| `code_version` | `text` | Mã commit lấy từ biến môi trường `CODE_VERSION` |
| `duration_ms` | `integer` | Thời gian chạy backtest |
| `created_at` | `bigint` | Mili giây UTC |

`job_id` là SHA-256 của `spec_hash` nối với JSON đã sắp xếp khóa của `DatasetRef`. Cùng spec và cùng dataset luôn cho cùng `job_id`, nên chạy lại không ghi thêm dòng. Chỉ experiment `completed` mới chặn việc chạy lại; experiment `failed` được phép chạy lại và kết quả mới ghi đè dòng cũ.

File tạo mới:

- `backend/app/events/redis_bus.py`: `RedisEventBus` (đồng bộ, cho worker và sentiment) và `AsyncRedisEventBus` (cho `api`); kênh Redis đặt tên `events:{type}`; vỏ event là kiểu đã có trong `contracts/events.py`.
- `backend/app/search/rq_job_queue.py`: `RQJobQueue` cài `JobQueue` trên hàng đợi `backtest`; hàm `make_job_id(spec_hash, dataset)`.
- `backend/app/search/backtest_task.py`: hàm mà worker chạy cho một `BacktestJob`.
- `backend/app/search/stub_backtest.py`: hàm thay thế tạm, trả hai `Trade` cố định đúng kiểu. File này bị xóa trong phase.
- `backend/app/search/models.py`, `backend/app/search/experiment_store.py`: bảng `experiments`, hàm `save` (bỏ qua khi đã có dòng `completed`, ghi đè khi dòng cũ là `failed`) và `get`.
- `backend/app/search/generators/__init__.py`, `backend/app/search/generators/random_generator.py`: `RandomGenerator` cài `StrategyGenerator`.
- `backend/app/api/backtests.py`: `POST /api/backtests`.

File sửa: `backend/app/worker.py` (nạp registry strategy khi khởi động), `backend/app/main.py` (gắn router), `backend/app/config.py` (`CODE_VERSION`).

Các bước:

- [ ] 14/12: viết `redis_bus.py` và test; gộp trong ngày vì A và D cần.
- [ ] 14/12: viết `make_job_id` và `RQJobQueue`: `enqueue` trả `job_id` cũ mà không đẩy job mới nếu experiment đã `completed` trong database hoặc job đang chờ hoặc đang chạy; experiment `failed` thì được đẩy lại; `status` trả `queued`, `started`, `finished`, `failed`, và trả `finished` khi RQ đã xóa job nhưng experiment `completed` còn trong database.
- [ ] 15/12: viết migration, `models.py`, `experiment_store.py` cho `experiments`.
- [ ] 15/12: viết `backtest_task.py` theo thứ tự: phát `BacktestStarted`; đọc nến qua `CandleRepository.get_range`; gọi hàm backtest (lúc này là `stub_backtest`); đo `duration_ms`; lưu `ExperimentResult` với `metrics` và `score` null; phát `BacktestCompleted` kèm `experiment_id` và số trade. Khi lỗi thì lưu dòng `failed` có `error`, phát `BacktestCompleted` kèm lỗi, rồi để RQ đánh dấu job lỗi.
- [ ] 16/12: viết `POST /api/backtests` nhận `spec` và `dataset`, kiểm tra strategy có trong registry, tính `spec_hash`, gọi `enqueue`, trả 202 kèm `job_id` và `status`. Endpoint không chạy backtest trong tiến trình `api`.
- [ ] 16/12 (sau khi B giao): thay `stub_backtest` bằng `run_backtest` của B trong `backtest_task.py`, xóa `stub_backtest.py`, xóa các test chỉ dùng cho stub, chạy lại toàn bộ test của `search/`.
- [ ] 17/12: viết `RandomGenerator(metas, seed)`: `propose(n)` chọn ngẫu nhiên strategy trong `list_meta()`, lấy tham số ngẫu nhiên trong khoảng của schema, bỏ spec trùng `spec_hash` trong cùng generator, lấy lại khi `registry.build` báo tham số không hợp lệ (tối đa 10 lần mỗi spec); `feedback(results)` chỉ ghi nhận số kết quả. Generator không import gì từ `backtest/`.
- [ ] 18/12: viết ADR nháp cho "queue và worker cho backtest, job id suy ra từ spec và dataset" tại `docs/adr/`.

Test phải viết:

- `backend/tests/events/test_redis_bus.py`: event phát bằng bản đồng bộ đến được handler của bản bất đồng bộ; handler chỉ nhận đúng `type` đã subscribe.
- `backend/tests/search/test_rq_job_queue.py`: `make_job_id` ổn định và khác nhau khi đổi dataset; `enqueue` hai lần cùng job chỉ tạo một job.
- `backend/tests/search/test_backtest_task.py`: dùng hàng đợi RQ chế độ chạy đồng bộ (`is_async=False`) và nến ghi vào database test: sau khi chạy có một dòng `completed`, `code_version` và `duration_ms` có giá trị; chạy lại không thêm dòng; spec sai tạo dòng `failed`; chạy lại một job `failed` sau khi sửa nguyên nhân thì dòng đó chuyển thành `completed`.
- `backend/tests/search/test_random_generator.py`: cùng `seed` cho cùng kết quả; mọi spec nằm trong khoảng tham số và `registry.build` được; không có spec trùng.
- `backend/tests/api/test_backtests_api.py`: strategy không tồn tại trả 422; gọi hai lần cùng thân trả cùng `job_id`.

Mốc cuối phase của C: với hai worker (`--scale worker=2`), gửi `POST /api/backtests` thì có một dòng trong `experiments` do backtester thật của B tạo; gửi lại cùng thân vẫn chỉ có một dòng; `redis-cli psubscribe 'events:*'` thấy `BacktestStarted` và `BacktestCompleted`; số trade trong event bằng số trade CLI của B in ra cho cùng spec và dataset.

### Vai D: News và nền tảng

Bảng `news_items` (migration `create_news_items`):

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | `text` | Khóa chính, SHA-256 của URL đã chuẩn hóa |
| `title` | `text` | Không null |
| `content` | `text` | Tóm tắt đã bỏ thẻ HTML |
| `source` | `text` | Tên nguồn RSS |
| `url` | `text` | URL đã chuẩn hóa (bỏ tham số `utm_*` và phần `#`) |
| `published_at` | `bigint` | Mili giây UTC, index giảm dần |
| `crawled_at` | `bigint` | Mili giây UTC |
| `related_coins` | `text[]` | Index GIN, ví dụ `{BTC}` |
| `provider` | `text` | Giá trị `rss` |
| `raw_payload` | `jsonb` | Entry gốc từ `feedparser` |

File tạo mới:

- `backend/tests/conftest.py`: tạo database `cryptoinsight_test` nếu chưa có, chạy `alembic upgrade head`, xóa dữ liệu bảng giữa các test; Redis test dùng database số 15 và xóa sau mỗi test.
- `backend/app/news/rss_provider.py`: `RSSNewsProvider` cài `NewsProvider`, danh sách feed lấy từ cấu hình.
- `backend/app/news/normalize.py`: chuyển entry `feedparser` thành `NewsItem`, chuẩn hóa URL, gắn `related_coins` theo từ khóa (BTC: "bitcoin", "btc").
- `backend/app/news/models.py`, `backend/app/news/repository.py`: bảng `news_items`, `insert_new` trả danh sách id mới, `list_by_coin`.
- `backend/app/news/collector.py`: `collect_once(provider, repository, bus)`.
- `backend/app/news/scheduler.py`: lệnh `python -m app.news.scheduler`, có cờ `--once`.
- `backend/app/api/news.py`: `GET /api/news`.

File sửa: `backend/app/config.py` (`NEWS_RSS_FEEDS`, `NEWS_POLL_INTERVAL_SECONDS` mặc định 300), `backend/pyproject.toml` (thêm `feedparser` vào nhóm dependency chính vì nhẹ), `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml`, `backend/migrations/env.py`.

Các bước:

- [ ] 14/12 sáng: viết `conftest.py`, sửa `env.py` để Alembic thấy metadata; gộp trước trưa và báo nhóm.
- [ ] 14/12: viết migration `news_items`, `normalize.py`, `rss_provider.py` với ba feed CoinDesk, Cointelegraph, Bitcoin Magazine (feed của Decrypt không truy cập được khi thử ngày 11/12). Dùng lại cách chuẩn hóa URL và tính `id` của `tools/news-collector/collector.py` để tin trên Heroku và tin trong database chính có cùng `id`. Một feed lỗi chỉ ghi log và bỏ qua feed đó.
- [ ] 15/12: viết `repository.py` dùng `INSERT ... ON CONFLICT (id) DO NOTHING`; viết `collector.py`: lấy tin, lưu, phát `NewsCollected` cho từng tin mới qua `RedisEventBus` (chưa có bên nhận cho đến phase 2).
- [ ] 15/12: viết `scheduler.py`: vòng lặp gọi `collect_once` theo chu kỳ, ghi log số tin lấy được và số tin mới, mọi lỗi trong một lần chạy được bắt để vòng sau vẫn chạy. Đổi lệnh của service `sentiment` trong `docker-compose.yml` sang lệnh này.
- [ ] 16/12: viết `GET /api/news` nhận `coin` (mặc định `BTC`), `limit` (mặc định 50, tối đa 200), `before` (mili giây); trả `NewsItem` mới nhất trước, chưa có sentiment.
- [ ] 16/12: hạ tầng: thêm PostgreSQL và Redis vào CI; thêm bước báo lỗi khi `alembic heads` có hơn một head; cho `api` chạy `alembic upgrade head` trước khi khởi động Uvicorn; thêm `CODE_VERSION` và biến của A, D vào `.env.example`.
- [ ] Suốt phase: xử lý xung đột migration. Khi hai pull request cùng thêm migration, pull request gộp sau sửa `down_revision` trỏ vào head mới; D xem mọi pull request có thư mục `migrations/`.
- [ ] Lịch sử tin được gom trên Heroku từ 11/12 bằng `tools/news-collector/` (một worker Eco và Heroku Postgres, bảng `news_items` cùng cấu trúc, lấy tin mỗi 15 phút). RSS chỉ trả các tin gần nhất, nên tin không được thu thập trong ngày nào thì mất hẳn ngày đó, trong khi phase 3 cần lịch sử tin để backtest SentimentStrategy.
- [ ] 16/12: viết lệnh nạp tin từ Heroku về database trên máy (xuất bảng `news_items` bằng `pg_dump --data-only` qua `DATABASE_URL` của app rồi nạp vào PostgreSQL trong Docker; tin trùng `id` được bỏ qua) và ghi vào README. Chuỗi `DATABASE_URL` chứa mật khẩu, không commit.
- [ ] 18/12: viết ADR nháp cho "news provider tách khỏi sentiment, loại trùng theo hash URL" tại `docs/adr/`.

Test phải viết:

- `backend/tests/news/test_normalize.py`: entry mẫu ghi lại từ RSS thật cho đúng `NewsItem`; hai URL chỉ khác `utm_source` cho cùng `id`; tiêu đề có "Bitcoin" được gắn `BTC`.
- `backend/tests/news/test_news_repository.py`: lưu cùng tin hai lần còn một dòng; `insert_new` lần hai trả danh sách rỗng; `raw_payload` được lưu.
- `backend/tests/news/test_collector.py`: provider giả lập trong test trả hai tin, một tin đã có; chỉ một `NewsCollected` được phát.
- `backend/tests/api/test_news_api.py`: lọc đúng theo `coin`, đúng thứ tự, `limit` quá 200 trả 422.

Mốc cuối phase của D: `docker compose --profile sentiment up -d` chạy scheduler, log cho thấy ít nhất hai lần thu thập; số dòng `news_items` không tăng khi feed không có tin mới; `GET /api/news?coin=BTC` trả tin thật; tắt service `sentiment` thì chart và backtest vẫn chạy.

### Buổi ghép thử giữa phase (16/12, khoảng 1,5 giờ)

- [ ] Gộp mọi nhánh vào `main`; `alembic heads` còn một head; `alembic upgrade head` chạy được trên database trống.
- [ ] Xác nhận C đã thay stub bằng backtester thật, hoặc chốt giờ thay trong ngày 17/12.
- [ ] A cho thấy `CandleUpdated` đi qua `RedisEventBus` của C.
- [ ] Mỗi người nêu chỗ mình thấy hợp đồng `contracts-v0` thiếu hoặc lệch; cả nhóm quyết định sửa hay không.

### Buổi ghép cuối phase (18/12, khoảng 2 giờ)

- [ ] Chạy toàn bộ mục Verification trên một máy macOS và một máy Windows.
- [ ] Nếu phase này có sửa `contracts/` thì gắn tag `contracts-v1`.
- [ ] Rà lại file kế hoạch của phase 2 theo những gì phase 1 thực sự làm ra.
- [ ] Gắn tag git `phase-1` trên `main`.

## Verification

Chạy từ thư mục gốc của repo, sau `docker compose up -d --build --scale worker=2`:

```bash
docker compose exec api alembic heads
docker compose exec api python -m app.market_data.backfill --symbol BTCUSDT --timeframe 1h --start 2026-09-01 --end 2026-12-01
docker compose exec api python -m app.market_data.backfill --symbol BTCUSDT --timeframe 1h --start 2026-09-01 --end 2026-12-01
curl "http://localhost:8000/api/candles?symbol=BTCUSDT&timeframe=1h&start_time=1788220800000&end_time=1796083200000&limit=5"
docker compose exec api python -m app.backtest.cli --strategy ma_crossover --params '{"fast_period":20,"slow_period":50}' --symbol BTCUSDT --timeframe 1h --start 2026-09-01 --end 2026-12-01
docker compose exec api python -m app.backtest.cli --strategy rsi --params '{"period":14,"buy_threshold":30,"sell_threshold":70}' --symbol BTCUSDT --timeframe 1h --start 2026-09-01 --end 2026-12-01
docker compose exec redis redis-cli psubscribe 'events:*'
curl -X POST http://localhost:8000/api/backtests -H 'Content-Type: application/json' -d '{"spec":{"strategy_id":"ma_crossover","strategy_version":"1","params":{"fast_period":20,"slow_period":50}},"dataset":{"exchange":"binance","symbol":"BTCUSDT","timeframe":"1h","start_time":1788220800000,"end_time":1796083200000}}'
docker compose exec postgres psql -U postgres -d cryptoinsight -c "select experiment_id, status, code_version, duration_ms from experiments"
docker compose --profile sentiment up -d sentiment
docker compose logs sentiment
curl "http://localhost:8000/api/news?coin=BTC&limit=5"
docker compose exec api pytest
docker compose exec api ruff check .
docker compose exec api pyright
cd frontend && npm run build
```

Phase đạt khi:

- `alembic heads` in đúng một head; ba bảng `candles`, `news_items`, `experiments` có trên database trống sau khi `api` khởi động.
- Chạy backfill hai lần thì số dòng `candles` không đổi.
- Chart BTCUSDT `1m` cập nhật realtime qua `/ws` của backend; frontend không gọi Binance.
- Ngắt mạng 30 giây: log `api` có lỗi kết nối ingest, `GET /api/health` và `GET /api/candles` vẫn trả lời, và chart tự cập nhật tiếp khi có mạng lại.
- Hai lệnh CLI in danh sách trade; mọi trade là long và không chồng nhau.
- Gửi `POST /api/backtests` hai lần với cùng thân: cùng `job_id`, bảng `experiments` có một dòng `completed`; kênh `events:*` hiện `BacktestStarted` và `BacktestCompleted`.
- `grep -r stub_backtest backend/` không còn kết quả.
- Log `sentiment` có ít nhất hai lần thu thập; `GET /api/news` trả tin thật có `related_coins` chứa `BTC`; số dòng không tăng khi không có tin mới.
- `pytest`, `ruff`, `pyright`, build frontend qua cả trên máy lẫn CI.

## Rủi ro

| Rủi ro | Cách xử lý |
|---|---|
| B trễ backtester, C phải chờ | C làm với `stub_backtest` đúng hợp đồng; mốc tối 15/12 được nhắc lại trong buổi ghép 16/12; nếu trễ quá 17/12, C ghép cùng B |
| Bốn migration tạo nhiều head | D gộp phần sửa `migrations/env.py` trước; báo nhóm trước khi tạo migration; CI chặn khi có hơn một head |
| Binance chặn hoặc giới hạn truy cập từ mạng của nhóm | Đặt `BINANCE_REST_URL`, `BINANCE_WS_URL` qua cấu hình để đổi sang endpoint dữ liệu công khai khác của Binance mà không sửa code |
| Ghi database làm nghẽn vòng lặp sự kiện của `api` | Chỉ ghi nến đã đóng, ghi qua `asyncio.to_thread`; tính toán nặng chỉ chạy trong worker |
| Hai bản `EventBus` đồng bộ và bất đồng bộ lệch nhau | Cùng dùng một hàm đọc và ghi vỏ event; test phát từ bản này nhận ở bản kia |
| `uvicorn --reload` hoặc nhiều tiến trình Uvicorn mở nhiều kết nối Binance | `api` chạy một tiến trình; tắt ingest trong test bằng `MARKET_INGEST_ENABLED` |
| Experiment phase 1 có `metrics` null, chạy lại sau khi có evaluator bị bỏ qua vì trùng `job_id` | Đầu phase 2 xóa dữ liệu `experiments` trên máy phát triển; ghi rõ trong README |
| Mỗi máy có database riêng nên lịch sử tin trên từng máy không đầy đủ | Lịch sử tin gom trên Heroku; ai cần thì nạp về bằng lệnh của D. D kiểm tra log worker trên Heroku vài ngày một lần |
| Feed RSS đổi địa chỉ hoặc lỗi | Danh sách feed nằm trong cấu hình; lỗi một feed không chặn feed khác |
| Image `sentiment` build lâu khi D chỉ cần thu thập tin | Khi phát triển, D chạy `python -m app.news.scheduler --once` trong container `api` |

## Thay đổi hợp đồng đã đưa vào phase 0

Khi viết chi tiết phase này, các chỗ thiếu sau đã được bổ sung thẳng vào [phase 0](phase-00-contracts-and-skeleton.md), nên `contracts-v0` đã bao gồm chúng:

- `POST /api/backtests` thuộc C, vì endpoint chỉ đẩy job vào queue.
- `BacktestJob.search_run_id` cho phép null.
- `ExperimentResult` có `status`, `error`; `metrics` và `score` cho phép null.
- `DatasetRef` có hàm `key()` dùng chung cho `job_id` và truy vấn.
- `EventBus` có hai bản đồng bộ và bất đồng bộ; kênh Redis là `events:{type}`.
- Message server gửi qua `/ws` có `channel`, `type`, `data`; hàm `broadcast` có từ phase 0.
- Kiểu `StrategyContext`; `StrategyMeta` khai báo overlay.
- `Trade.pnl_pct` là tỉ lệ.
- `NewsItem.id` là SHA-256 của URL đã chuẩn hóa.
- `BacktestCompleted` có `num_trades`.
- `backend/app/db.py` được tạo ở phase 0.

Một giới hạn được giữ nguyên: schema tham số chưa diễn tả được ràng buộc giữa hai tham số, ví dụ `fast_period` nhỏ hơn `slow_period`. Registry kiểm tra ràng buộc này khi dựng strategy và generator lấy lại tham số khác khi bị từ chối.

## Câu hỏi còn mở

- Lấy `CODE_VERSION` bằng cách truyền mã commit khi chạy `docker compose` có đủ, hay cần đưa vào lúc build image?
- Đã chốt khi viết phase 2: scheduler tách sang service `news` dùng image backend nhẹ, service `sentiment` chỉ chạy FinBERT. Ở phase 1 scheduler tạm chạy trong service `sentiment`.
