---
phase: 2
title: "Ghép thành MVP"
status: pending
priority: P1
effort: "6d"
dependencies: [1]
---

# Phase 2: Ghép thành MVP

Bản nháp: rà lại vào buổi ghép cuối phase 1 (18/12) theo những gì phase 1 thực sự làm ra.

Thời gian: 19–24/12 (thứ Bảy đến thứ Năm, gồm cả cuối tuần). Bốn người làm song song, mỗi người khoảng 13–17 giờ công, trong đó khoảng 4 giờ là các buổi họp chung; tổng khoảng 60 giờ. Phase kết thúc bằng buổi demo nội bộ bắt buộc chiều 24/12.

Tài liệu nền: [phase 0](phase-00-contracts-and-skeleton.md) (hợp đồng dữ liệu, interface, event, API), [phase 1](phase-01-vertical-slices.md) (file, bảng, hàm đã có), [tổng quan kiến trúc](../../docs/architecture-overview.md), [phân công](team-ownership.md). Đề bài: mục 5, 9, 10, 13, 14, 19–26, 29, 33, 35, 36, 37 và kịch bản demo mục 46.

## Goal

Nối bốn lát cắt thành một hệ thống đạt đủ mức MVP ở mục 37 của đề, chạy trọn bước 1 đến 8 của kịch bản demo mục 46 trên máy demo mà không phải refresh trang.

## Ngoài phạm vi của phase này

- Backoff tăng dần và bù nến thiếu khi Binance mất kết nối (phase 3). Ingest vẫn chỉ kết nối lại sau 5 giây như phase 1.
- Domain-guided và Genetic generator (phase 3). Search chỉ dùng `RandomGenerator`.
- Retry có giới hạn, danh sách job lỗi (DLQ), idempotency nâng cao và số liệu quan sát (phase 3). Phase 2 chỉ đếm `failed_jobs`.
- `SentimentStrategy` và chuỗi sentiment theo thời gian (phase 3).
- Highlight một trade trên chart khi bấm vào bảng trade (phase 3).
- Đo thông lượng backtest với 1, 2, 4 worker (phase 3).
- Test chống look-ahead tổng quát cho mọi strategy (phase 3). Phase 2 chỉ test riêng cho Support/Resistance.
- Volume, Stop Loss, Take Profit trên chart; phí giao dịch, lệnh short; cache cho leaderboard.

## Phụ thuộc và điểm giao nhau

| Người chờ | Người giao | Thứ được giao | Hạn |
|---|---|---|---|
| Cả nhóm | B | Đối chiếu `contracts/` với mục "Thay đổi hợp đồng đã đưa vào phase 0" bên dưới; chỗ nào phase 0 và 1 làm khác thì sửa và báo nhóm | Trưa 19/12 |
| Cả nhóm | D | Bảng `experiments` trên mọi máy phát triển đã được xóa dữ liệu; thứ tự migration `create_trades`, `create_search_runs`, `create_news_sentiments` | Trưa 19/12 |
| C | B | `evaluate(trades)` trong `backend/app/backtest/evaluator.py` và `TradeStore` cho bảng `trades` | Tối 19/12 |
| C | B | `registry.build` dựng được spec tổ hợp; `combiners.list_combiner_types()` để generator sinh composite | Trưa 21/12 |
| A | B | `GET /api/experiments/{id}`, `/trades`, `/overlays` trả dữ liệu thật | Trưa 22/12 |
| A, B | C | `GET /api/leaderboard` và `POST /api/search-runs`; quy ước bấm một dòng leaderboard mở `/experiments/{id}` | Tối 21/12 |
| C | B | Component `strategy-selector.tsx` để gắn vào trang search | Tối 22/12 |
| C | A | `MARKET_STREAMS` đủ sáu khung thời gian, backfill `1h` 01/09–01/12 vẫn còn nguyên | Tối 20/12 |

Quy tắc chờ giữ như phase 1: không ai đứng chờ. C viết test ranking với `Metrics` dựng tay cho đến khi B giao evaluator. A phát triển phần vẽ overlay với JSON xuất từ `registry.build(spec).overlays(context)` chạy thật trong container (một lệnh Python một dòng, không commit file) cho đến khi B giao endpoint. C dựng trang search với danh sách checkbox tạm từ `GET /api/strategies` cho đến khi nhận component của B.

## Luồng dữ liệu: từ START SEARCH đến leaderboard cập nhật

Luồng này là xương sống của buổi demo; mỗi bước dùng đúng event đã định ở phase 0.

1. Người dùng chọn strategy và bấm START SEARCH. Frontend gửi `POST /api/search-runs` với `strategy_ids`, `dataset` và `stop_conditions`, rồi subscribe kênh `search:{run_id}` và `leaderboard:binance:BTCUSDT:1h` trên `/ws`.
2. `api` ghi một dòng `search_runs` trạng thái `idle`, tạo `SearchLoop` với `RandomGenerator` chỉ gồm các strategy đã chọn, chuyển sang `running` và phát `SearchStatusChanged`.
3. `SearchLoop` gọi `propose(n)` để giữ số job đang chạy bằng `SEARCH_MAX_IN_FLIGHT`. Với mỗi spec, nó phát `StrategyGenerated` và gọi `JobQueue.enqueue` với một `BacktestJob` có `search_run_id`. Search không gọi backtester.
4. Một RQ worker lấy job. `backtest_task` phát `BacktestStarted`, đọc nến, chạy `run_backtest`, gọi `evaluate(trades)`, ghi experiment `completed` kèm `metrics` và các dòng `trades` trong cùng một transaction, rồi phát `StrategyEvaluated` và `BacktestCompleted`.
5. `RankingService` trong `api` nhận `StrategyEvaluated`, tính `score`, ghi vào cột `experiments.score`, truy vấn Top-K của cặp tiền và khung thời gian. Nếu experiment mới lọt vào Top-K, nó phát `LeaderboardUpdated`.
6. Phần chuyển tiếp realtime của C nhận `LeaderboardUpdated` và gọi `broadcast` xuống kênh `leaderboard:binance:BTCUSDT:1h`; bảng leaderboard trên trình duyệt thay dữ liệu mà không refresh.
7. Song song, `SearchManager` nhận `BacktestStarted`, `StrategyEvaluated` và `BacktestCompleted` có lỗi của các job thuộc run mình. Nó cập nhật số candidate đã thử, candidate đang chạy, điểm tốt nhất, gọi `feedback`, kiểm tra stop condition, đẩy thêm job nếu còn chạy, rồi phát `SearchStatusChanged`. Kênh `search:{run_id}` đưa trạng thái này đến bảng điều khiển search.
8. Khi một stop condition thỏa, loop ngừng đẩy job, chờ các job đang chạy xong rồi chuyển sang `completed` và phát `SearchStatusChanged` lần cuối.

## Files to Create / Modify

Phần chung (D): Modify `docker-compose.yml` (thêm service `news`, đổi lệnh `sentiment`), `.env.example`, `backend/pyproject.toml` (đăng ký marker `finbert`), `.github/workflows/ci.yml` (chạy `pytest -m "not finbert"`), `README.md`, `backend/migrations/env.py` nếu có `models.py` mới.

Danh sách file riêng của từng người nằm trong phần của người đó. Mọi migration nằm trong `backend/migrations/versions/`.

## Tasks & Steps

### Buổi khởi động (19/12 sáng, cả nhóm, khoảng 45 phút)

- [ ] B đối chiếu `contracts/` với mục "Thay đổi hợp đồng đã đưa vào phase 0"; nếu có sửa thì sinh lại `frontend/src/api/schema.d.ts` và báo nhóm.
- [ ] Mỗi người xóa dữ liệu experiment cũ trên máy mình bằng lệnh `docker compose exec postgres psql -U postgres -d cryptoinsight -c "truncate experiments cascade"`. Lệnh này chỉ chạy một lần trong buổi khởi động, khi bảng mới chỉ có dữ liệu thử của phase 1; không chạy lại sau đó vì nó xóa cả kết quả search. Experiment phase 1 có `metrics` null và trùng `job_id` với experiment sẽ chạy lại, nên nếu giữ thì chúng bị bỏ qua mãi.
- [ ] Chốt thứ tự migration và máy demo (máy đã chạy scheduler tin từ 16/12).

### Vai A: Market Data và Chart

A không có bảng mới trong phase 2.

File tạo mới:

- `frontend/src/features/chart/chart-grid.tsx`: lưới 2x2 gồm bốn `CandleChart`, mặc định `5m`, `15m`, `1h`, `4h` theo kịch bản demo.
- `frontend/src/features/chart/timeframe-selector.tsx`: các nút `1m`, `5m`, `15m`, `1h`, `4h`, `1d`; mỗi chart giữ timeframe trong state riêng.
- `frontend/src/features/chart/overlay-layer.ts`: hàm nhận một chart, series nến và danh sách `Overlay`, vẽ theo `kind` và `pane`; trả hàm dọn để gỡ toàn bộ series đã thêm.
- `frontend/src/features/chart/trade-markers.ts`: chuyển danh sách `Trade` thành marker Entry (mũi tên lên dưới nến) và Exit (mũi tên xuống trên nến, kèm `pnl_pct`).
- `frontend/src/features/chart/experiment-chart.tsx`: chart lịch sử theo `DatasetRef` của experiment, vẽ overlay và marker.
- `frontend/src/pages/experiment-page.tsx`: trang `/experiments/{id}` ghép `ExperimentChart`, `MetricsPanel` và `TradeTable` của B.
- `frontend/src/api/leaderboard.ts`, `frontend/src/features/leaderboard/leaderboard-table.tsx` (cột Rank, Strategy, Return, Win Rate, MDD, Trades, Score; bấm tiêu đề cột để sắp xếp; bấm dòng mở trang experiment), `frontend/src/pages/leaderboard-page.tsx`. Phần giao diện leaderboard giao cho A ngay từ đầu để giảm tải cho C; C vẫn sở hữu API và event.
- `backend/tests/market_data/test_ingest_streams.py`, `backend/tests/api/test_ws_subscriptions.py`.

File sửa: `backend/app/config.py` (mặc định `MARKET_STREAMS` là `BTCUSDT:1m,BTCUSDT:5m,BTCUSDT:15m,BTCUSDT:1h,BTCUSDT:4h,BTCUSDT:1d`), `backend/app/market_data/ingest.py`, `frontend/src/realtime/ws-client.ts`, `frontend/src/features/chart/candle-chart.tsx`, `frontend/src/api/candles.ts`, `frontend/src/pages/chart-page.tsx`, `frontend/src/App.tsx` (route trang experiment theo cách điều hướng đã có từ phase 0).

Các bước:

- [ ] 19/12: sửa `ws-client.ts`: `subscribe(channel, callback)` trả hàm hủy; client đếm số callback theo kênh, chỉ gửi `subscribe` khi kênh có callback đầu tiên và chỉ gửi `unsubscribe` khi callback cuối cùng bị hủy. Khi kết nối `/ws` mở lại, client gửi lại `subscribe` cho mọi kênh đang có callback.
- [ ] 19/12: tách `candle-chart.tsx` thành component nhận `symbol` và `timeframe`; khi timeframe đổi, component hủy kênh cũ, hủy request lịch sử đang chờ bằng `AbortController`, nạp lại 500 nến gần nhất (tính `start_time` bằng thời điểm hiện tại trừ 500 lần độ dài khung) rồi subscribe kênh mới. Ba chart còn lại không bị render lại.
- [ ] 20/12: sửa `ingest.py` chạy một tác vụ `stream_candles` cho mỗi mục của `MARKET_STREAMS`; một luồng lỗi chỉ ghi log và tự kết nối lại, không dừng luồng khác. Gateway giữ nguyên vì đã định tuyến theo `candles:{exchange}:{symbol}:{timeframe}`.
- [ ] 20/12: viết `chart-grid.tsx`, `timeframe-selector.tsx`; trang Chart hiển thị lưới bốn chart.
- [ ] 20/12: chạy `backfill.py` cho `1m`, `5m`, `15m`, `1h`, `4h`, `1d` đủ 500 nến gần nhất trên máy demo; báo C khi xong.
- [ ] 21/12: viết `overlay-layer.ts`: `line` thành một line series; `band` thành ba line series `upper`, `value`, `lower` cùng màu, đường giữa nét đứt; `zone` thành hai line series `upper`, `lower` nét mảnh, màu theo nhãn; `marker` thành marker trên series nến, `BUY` mũi tên lên màu xanh, `SELL` mũi tên xuống màu đỏ. `pane` `separate` vẽ ở pane thứ hai của `lightweight-charts`; nếu bản đã cài chưa có pane thì dùng price scale riêng đặt ở phần dưới. Màu lấy theo thứ tự overlay, không theo tên strategy, để strategy mới không phải sửa frontend.
- [ ] 21/12: sửa `candles.ts` thêm hàm nạp một khoảng dài bằng cách gọi `GET /api/candles` nhiều trang 1.000 nến cho đến `end_time` (dataset `1h` 01/09–01/12 có khoảng 2.184 nến).
- [ ] 22/12: viết `trade-markers.ts`, `experiment-chart.tsx`, `experiment-page.tsx` dùng ba endpoint của B; trang hiện spec, `spec_hash`, `code_version` và dataset để truy vết.
- [ ] 22–23/12: viết `leaderboard-table.tsx`, `leaderboard-page.tsx` trên `GET /api/leaderboard` của C. Khi nhận `LeaderboardUpdated` và đang sắp xếp theo `score` thì thay bảng bằng dữ liệu event; đang sắp xếp theo tiêu chí khác thì gọi lại `GET /api/leaderboard`. Giao component cho C gắn vào trang search.
- [ ] 23/12: ghép bấm một dòng leaderboard mở trang experiment; kiểm tra bằng experiment thật của composite có Bollinger và Support/Resistance.

Test phải viết:

- `backend/tests/market_data/test_ingest_streams.py`: `MARKET_STREAMS` sáu mục tạo sáu tác vụ; provider kiểm thử làm luồng `5m` ném lỗi thì luồng `1h` vẫn phát `CandleUpdated`.
- `backend/tests/api/test_ws_subscriptions.py`: subscribe `candles:binance:BTCUSDT:5m` và `candles:binance:BTCUSDT:1h`, unsubscribe kênh `5m`, rồi `broadcast` cả hai kênh: chỉ nhận message `1h`; đóng kết nối thì kênh không còn giữ client đó.
- Frontend chưa có framework test; kiểm tra thủ công theo mục Verification và `npm run build` phải qua.

Mốc cuối phase của A: bốn chart BTCUSDT realtime trên một màn hình; đổi chart 1 từ `5m` sang `1h` thì tab WS của trình duyệt chỉ có một `unsubscribe` và một `subscribe`, tab Network chỉ có request `GET /api/candles` cho chart 1; trang experiment vẽ đúng overlay, Buy/Sell, Entry/Exit.

### Vai B: Strategy, Composite, Backtest và Evaluation

Bảng `trades` (migration `create_trades`):

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `experiment_id` | `text` | Khóa chính, khóa ngoại tới `experiments`, xóa theo (`ON DELETE CASCADE`) |
| `seq` | `integer` | Khóa chính, thứ tự trade bắt đầu từ 1 |
| `entry_time`, `exit_time` | `bigint` | Mili giây UTC |
| `entry_price`, `exit_price` | `double precision` | Không null |
| `side` | `text` | `long` |
| `pnl_pct` | `double precision` | Tỉ lệ |

File tạo mới:

- `backend/app/backtest/evaluator.py`: `evaluate(trades)` trả `Metrics`. `total_return` là tích của (1 + `pnl_pct`) trừ 1; `win_rate` là số trade có `pnl_pct` dương chia tổng số trade; `max_drawdown` là mức sụt sâu nhất của đường vốn sau từng trade so với đỉnh trước đó, số âm hoặc 0; `num_trades`; `profit_factor` là tổng lãi chia trị tuyệt đối tổng lỗ, null khi không có trade lỗ; `sharpe` để null. Không có trade thì mọi chỉ số bằng 0. File không import `backtester.py`.
- `backend/app/backtest/trade_store.py`: `TradeStore.replace(session, experiment_id, trades)` xóa trade cũ rồi ghi mới, `list(experiment_id)` theo `seq`; `backend/app/backtest/models.py` cho bảng `trades`.
- `backend/app/strategy/strategies/bollinger.py`: id `bollinger`, version `1`, category `volatility`, tham số `period` (10–50, mặc định 20), `std_dev` (1,5–3,0, mặc định 2,0); `BUY` khi giá đóng dưới dải dưới, `SELL` khi trên dải trên; một overlay `band` ở pane `price`.
- `backend/app/strategy/strategies/support_resistance.py`: id `support_resistance`, version `1`, category `structure`, tham số `lookback` (20–200, mặc định 50), `tolerance_pct` (0,002–0,02, mặc định 0,005). Support tại nến t là đáy thấp nhất của `lookback` nến trước t, Resistance là đỉnh cao nhất, đều không tính nến t. `BUY` khi giá đóng nằm trong vùng Support, `SELL` khi nằm trong vùng Resistance. Hai overlay `zone` ở pane `price` nhãn Support và Resistance.
- `backend/app/strategy/combiners.py`: `MajorityVoteCombiner` (tín hiệu nhiều phiếu nhất trong `BUY`, `SELL`, `HOLD`, hòa thì `HOLD`), `WeightedCombiner(weights, threshold)` (mã hóa `BUY` +1, `HOLD` 0, `SELL` −1, chuẩn hóa trọng số về tổng 1; điểm lớn hơn ngưỡng là `BUY`, nhỏ hơn âm ngưỡng là `SELL`, còn lại `HOLD`); bảng tra theo kiểu `majority`, `weighted` và `list_combiner_types()` mô tả tham số. Thêm combiner mới chỉ cần thêm một lớp và một dòng vào bảng tra.
- `backend/app/strategy/composite.py`: `CompositeStrategy` cài đúng interface `Strategy`: `analyze` gọi `analyze` của từng con rồi đưa cho combiner; `overlays` nối overlay của các con, thêm tên con vào `label`; con có thể là composite khác.
- `backend/app/strategy/spec_label.py`: `spec_label(spec)` trả nhãn đọc được như `MA(20,50) + RSI(14) + SR(50) [majority]`.
- `backend/app/strategy/overlay_builder.py`: `build_experiment_overlays(spec, candles)` trả overlay của strategy cộng một overlay `marker` nhãn "Tín hiệu" chứa các nến `BUY` và `SELL`.
- `backend/app/api/strategies.py`: `GET /api/strategies` trả `list_meta()` và `list_combiner_types()`.
- `backend/app/api/experiments.py`: `GET /api/experiments/{id}` (kèm `label`), `/trades`, `/overlays`. `/overlays` đọc nến của dataset, dựng lại strategy đúng `strategy_version` trong spec và tính trong `asyncio.to_thread`. Experiment không có trả 404; experiment `failed` trả 409 kèm `error`.
- `frontend/src/api/strategies.ts`, `frontend/src/api/experiments.ts`, `frontend/src/features/strategy/strategy-selector.tsx` (checkbox theo category, mặc định chọn cả bốn), `frontend/src/features/experiment/trade-table.tsx` (cột #, Entry Time, Entry, Exit Time, Exit, Result), `frontend/src/features/experiment/metrics-panel.tsx` (Trades, Win Rate, Return, MDD, Score).

File sửa: `backend/app/strategy/registry.py` (`build` dựng đệ quy nút có `combiner`, kiểm tra số trọng số bằng số con, trọng số không âm, ngưỡng trong khoảng (0, 1]), `backend/app/strategy/indicators.py` (Bollinger, đáy và đỉnh trượt), `backend/app/strategy/strategies/__init__.py` (hai dòng import), `backend/app/backtest/backtester.py` (bỏ `NotImplementedError` cho spec tổ hợp), `backend/app/main.py` (gắn router).

Các bước:

- [ ] 19/12: viết `evaluator.py` và test; viết migration, `models.py`, `trade_store.py`; báo C chữ ký hàm trước tối 19/12. Đây là mốc nút thắt của phase.
- [ ] 20/12: viết Bollinger, Support/Resistance và chỉ báo trong `indicators.py`; xác nhận thêm hai strategy này chỉ cần hai file mới và hai dòng trong `strategies/__init__.py`, không sửa `registry.py`, `backtester.py` hay frontend.
- [ ] 20–21/12: viết `combiners.py`, `composite.py`, sửa `registry.build` và `backtester.py`; gộp trước trưa 21/12 và báo C.
- [ ] 21/12: viết `spec_label.py`, `overlay_builder.py`, `GET /api/strategies`.
- [ ] 22/12: viết `GET /api/experiments/{id}`, `/trades`, `/overlays`; sinh lại `schema.d.ts`; báo A.
- [ ] 22/12: viết `strategy-selector.tsx` và giao C.
- [ ] 23/12: viết `trade-table.tsx`, `metrics-panel.tsx`; đối chiếu tay hai trade đầu và Return của một experiment với CLI phase 1.
- [ ] 23/12: viết ADR nháp "composite strategy và combiner thay được" tại `docs/adr/`.

Test phải viết:

- `backend/tests/backtest/test_evaluator.py`: ba trade +10%, −5%, +2% cho `total_return` 0,0659, `win_rate` 2/3, `max_drawdown` −0,05, `num_trades` 3; danh sách rỗng cho toàn 0; toàn trade lỗ cho `win_rate` 0.
- `backend/tests/backtest/test_trade_store.py`: ghi rồi đọc đúng thứ tự `seq`; ghi lại cho cùng experiment thay toàn bộ trade cũ.
- `backend/tests/strategy/test_bollinger.py`, `backend/tests/strategy/test_support_resistance.py`: chuỗi giá dựng sẵn cho tín hiệu đúng nến mong đợi; overlay đúng `kind`, `pane`; đổi giá các nến sau t không làm đổi Support và tín hiệu tại t.
- `backend/tests/strategy/test_combiners.py`: hai ví dụ majority và ví dụ weighted 0,2/0,3/0,5 ở mục 13–14 của đề (điểm 0,4 lớn hơn ngưỡng 0,3 nên `BUY`); điểm đúng bằng ngưỡng cho `HOLD`; hòa phiếu cho `HOLD`.
- `backend/tests/strategy/test_composite.py`: `registry.build` spec tổ hợp hai tầng trả đối tượng thỏa `Strategy`; chuỗi tín hiệu cùng độ dài với nến; sai số trọng số báo lỗi; `list_meta()` không có mục composite.
- `backend/tests/api/test_strategies_api.py`, `backend/tests/api/test_experiments_api.py`: đủ bốn strategy; id lạ trả 404; experiment `failed` trả 409; overlay của spec có Bollinger chứa `band` và một `marker`.

Mốc cuối phase của B: bốn strategy đơn và composite hai kiểu combiner chạy qua worker; mỗi experiment `completed` có `metrics` và số dòng `trades` bằng `num_trades`; ba endpoint experiment trả dữ liệu thật.

### Vai C: Search loop, Ranking và Leaderboard

Bảng `search_runs` (migration `create_search_runs`):

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | `text` | Khóa chính, UUID |
| `status` | `text` | `idle`, `running`, `paused`, `stopped`, `completed` |
| `generator` | `text` | `random` |
| `seed` | `integer` | Sinh ngẫu nhiên mỗi run, lưu để tái lập |
| `strategy_ids` | `text[]` | Strategy người dùng đã chọn |
| `exchange`, `symbol`, `timeframe` | `text` | Thuộc `DatasetRef` |
| `start_time`, `end_time` | `bigint` | Mili giây UTC |
| `stop_conditions` | `jsonb` | Ví dụ `max_candidates`, `time_limit_seconds`, `no_improvement` |
| `candidates_tested`, `failed_jobs`, `no_improve_count` | `integer` | Mặc định 0 |
| `best_score` | `double precision` | Có thể null |
| `best_experiment_id` | `text` | Có thể null |
| `elapsed_ms` | `bigint` | Thời gian ở trạng thái `running`, không tính lúc `paused` |
| `stop_reason` | `text` | Có thể null |
| `created_at`, `finished_at` | `bigint` | Mili giây UTC; `finished_at` có thể null |

Công thức điểm (ghi lại nguyên văn trong ADR và README):

- `R` = `total_return` cộng 0,5, giới hạn trong [0, 1]: lỗ 50% trở xuống được 0, lãi 50% trở lên được 1.
- `W` = `win_rate`.
- `D` = 1 trừ (trị tuyệt đối `max_drawdown` chia 0,5), giới hạn trong [0, 1]: không sụt được 1, sụt từ 50% trở lên được 0.
- `score` = 100 × (0,5 × `R` + 0,2 × `W` + 0,3 × `D`), theo dạng ví dụ ở mục 21 của đề.

Chuẩn hóa theo mốc cố định nên điểm của một experiment không đổi khi có experiment khác, và leaderboard chỉ cần sắp xếp theo cột `score`. Leaderboard bỏ qua experiment có ít hơn `LEADERBOARD_MIN_TRADES` (mặc định 5) trade để strategy gần như không giao dịch không lên đầu.

File tạo mới:

- `backend/app/search/stop_conditions.py`: `StopCondition` với `check(progress)` trả lý do dừng hoặc null; `MaxCandidates`, `TimeLimit`, `NoImprovement`, `AnyOf` (ghép nhiều điều kiện, dừng khi một điều kiện thỏa); `build_stop_condition(config)` báo lỗi khi không có điều kiện nào.
- `backend/app/search/search_loop.py`: `SearchLoop` là máy trạng thái của một run, chỉ phụ thuộc `StrategyGenerator`, `JobQueue`, store và hàm phát event, nhận đồng hồ qua tham số để test. Chuyển trạng thái hợp lệ: `idle` sang `running`; `running` sang `paused`, `stopped`, `completed`; `paused` sang `running`, `stopped`. Mọi chuyển khác báo lỗi.
- `backend/app/search/search_manager.py`: `SearchManager` giữ các `SearchLoop` đang hoạt động theo `run_id` và bảng `job_id` sang `run_id`; subscribe `BacktestStarted`, `StrategyEvaluated`, `BacktestCompleted` qua `AsyncRedisEventBus`; một tác vụ kiểm tra giới hạn thời gian mỗi 2 giây. Khi `api` khởi động, run còn `running` hoặc `paused` được chuyển sang `stopped` với lý do `api_restarted`.
- `backend/app/search/search_run_store.py` và bảng mới trong `backend/app/search/models.py`.
- `backend/app/search/scoring.py`: `compute_score(metrics)` và các hằng số của công thức; dùng chung cho ranking và search loop.
- `backend/app/search/ranking.py`: `RankingService` nhận `StrategyEvaluated`, ghi `score`, phát `LeaderboardUpdated` khi experiment vào Top-K; khi khởi động chấm điểm bù mọi experiment `completed` còn `score` null.
- `backend/app/search/leaderboard.py`: `top_k(exchange, symbol, timeframe, sort_by, k)` truy vấn thẳng bảng `experiments` (chỉ `completed`, `score` khác null, đủ số trade tối thiểu); `sort_by` là `score`, `total_return`, `win_rate`, `max_drawdown` (gần 0 đứng đầu), `num_trades`. Không cache.
- `backend/app/search/realtime.py`: chuyển `SearchStatusChanged` xuống `search:{run_id}` (type `search_status`) và `LeaderboardUpdated` xuống `leaderboard:{exchange}:{symbol}:{timeframe}` (type `leaderboard`).
- `backend/app/api/search_runs.py`: `POST /api/search-runs` (201, trả `SearchRun`), `POST /api/search-runs/{id}/pause`, `/resume`, `/stop` (409 khi chuyển trạng thái không hợp lệ), `GET /api/search-runs/{id}`.
- `backend/app/api/leaderboard.py`: `GET /api/leaderboard` nhận `symbol`, `timeframe`, `sort_by` (mặc định `score`), `k` (mặc định 10, tối đa 50), `exchange` mặc định `binance`.
- `frontend/src/api/search.ts`, `frontend/src/features/search/search-panel.tsx` (nút START SEARCH, PAUSE, RESUME, STOP; trạng thái, số candidate đã thử, số job lỗi, điểm tốt nhất, danh sách candidate đang chạy), `frontend/src/pages/search-page.tsx` (bộ chọn strategy, bảng điều khiển và bảng leaderboard của A trên cùng màn hình).

File sửa: `backend/app/search/backtest_task.py` (gọi `evaluate`, ghi trades cùng transaction, phát `StrategyEvaluated` trước `BacktestCompleted`), `backend/app/search/experiment_store.py` (nhận session để chung transaction, có hàm cập nhật `score`), `backend/app/search/generators/random_generator.py` (chọn 1 đến 3 strategy trong danh sách đã lọc; từ 2 strategy trở lên thì tạo spec tổ hợp với combiner chọn ngẫu nhiên từ `list_combiner_types()`), `backend/app/config.py` (`SEARCH_MAX_IN_FLIGHT` mặc định 4, `LEADERBOARD_MIN_TRADES`), `backend/app/main.py` (lifespan khởi động `SearchManager`, `RankingService`, phần chuyển tiếp; gắn router).

Các bước:

- [ ] 19/12: viết migration và store cho `search_runs`; viết `stop_conditions.py`, `scoring.py` và test.
- [ ] 19/12 tối (sau khi B giao): sửa `backtest_task.py`, `experiment_store.py`; cập nhật `test_backtest_task.py`.
- [ ] 20/12: viết `search_loop.py`. Khi `enqueue` trả job đã `completed` từ trước (trùng spec ở run khác), loop đọc metrics từ `experiment_store` và tính ngay là một candidate đã thử. Pause và stop không hủy job đã vào hàng đợi; tối đa `SEARCH_MAX_IN_FLIGHT` job này vẫn chạy xong và được đếm. `feedback` nhận kết quả có điểm từ `compute_score`.
- [ ] 21/12: viết `search_manager.py`, `ranking.py`, `leaderboard.py`, `realtime.py`; sửa `random_generator.py` sau khi B gộp composite.
- [ ] 21/12: viết hai router search và leaderboard; báo A và B địa chỉ endpoint.
- [ ] 22/12: viết `search-panel.tsx`, `search-page.tsx`; gắn `strategy-selector.tsx` của B khi nhận.
- [ ] 23/12: gắn bảng leaderboard của A vào `search-page.tsx`.
- [ ] 23/12: viết ADR nháp "search loop là máy trạng thái, leaderboard tính từ bảng experiments" tại `docs/adr/`.

Test phải viết:

- `backend/tests/search/test_stop_conditions.py`: từng điều kiện dừng đúng lúc; `AnyOf` trả lý do của điều kiện thỏa đầu tiên; cấu hình rỗng báo lỗi.
- `backend/tests/search/test_search_loop.py`: dùng `RandomGenerator` có `seed`, một `JobQueue` kiểm thử ghi lại job và đồng hồ giả: số job đang chạy không vượt giới hạn; `paused` không đẩy job mới, `resume` đẩy lại; đủ `max_candidates` thì chờ job còn lại rồi `completed`; `no_improvement` dừng đúng; `TimeLimit` không tính thời gian `paused`; job lỗi tăng cả `failed_jobs` và `candidates_tested`; chuyển trạng thái sai báo lỗi.
- `backend/tests/search/test_search_imports.py`: đọc AST của `search_loop.py`, `search_manager.py`, `stop_conditions.py` và `generators/`, không có import nào từ `app.backtest`.
- `backend/tests/search/test_scoring.py`: ba bộ metrics tính tay ra đúng điểm, kể cả trường hợp bị giới hạn ở 0 và 1.
- `backend/tests/search/test_ranking.py`, `backend/tests/search/test_leaderboard.py`: experiment vào Top-K thì có `LeaderboardUpdated` kèm `symbol` và `timeframe`, ngoài Top-K thì không; chấm điểm bù khi khởi động; mỗi `sort_by` đúng thứ tự; experiment `failed` và experiment ít trade bị loại.
- `backend/tests/search/test_random_generator.py` (sửa): chỉ sinh từ strategy đã chọn; spec tổ hợp `registry.build` được.
- `backend/tests/api/test_search_runs_api.py`, `backend/tests/api/test_leaderboard_api.py`: thiếu stop condition hoặc strategy lạ trả 422; `pause` một run `completed` trả 409; `sort_by` sai trả 422.

Mốc cuối phase của C: bấm START SEARCH với `max_candidates` 100 và hai worker, bảng điều khiển tăng số candidate đến 100 rồi hiện `completed`; leaderboard tự đổi trong lúc chạy; pause giữ nguyên số candidate sau khi các job đang chạy xong, resume chạy tiếp.

### Vai D: Sentiment, News và nền tảng

Bảng `news_sentiments` (migration `create_news_sentiments`):

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `news_id` | `text` | Khóa chính, khóa ngoại tới `news_items` |
| `model_version` | `text` | Khóa chính, ví dụ `ProsusAI/finbert@<revision>` |
| `label` | `text` | `positive`, `neutral`, `negative` |
| `score` | `double precision` | Xác suất của nhãn đã chọn |
| `analyzed_at` | `bigint` | Mili giây UTC |

Tách bảng thay vì thêm cột vào `news_items` để đổi model không ghi đè kết quả cũ; API lấy kết quả có `analyzed_at` mới nhất của mỗi tin.

File tạo mới:

- `backend/app/news/finbert_analyzer.py`: `FinBertAnalyzer` cài `SentimentAnalyzer`; nạp `ProsusAI/finbert` một lần với revision cố định từ cấu hình; phân tích tiêu đề nối nội dung, cắt ở 512 token. Chỉ file này import `transformers`.
- `backend/app/news/sentiment_repository.py`: `save` dùng `INSERT ... ON CONFLICT DO NOTHING`, `exists(news_id, model_version)`, `list_unanalyzed(model_version, limit)`, `summary(coin, since)`.
- `backend/app/news/sentiment_worker.py`: lệnh `python -m app.news.sentiment_worker`. Khi khởi động, phân tích bù các tin chưa có kết quả cho `model_version` hiện tại (bù cho event bị mất lúc worker tắt); sau đó subscribe `NewsCollected` qua `RedisEventBus`, bỏ qua tin đã phân tích, lưu kết quả và phát `SentimentAnalyzed`. Lỗi một tin chỉ ghi log.
- `backend/app/news/realtime.py`: nhận `SentimentAnalyzed`, đọc `related_coins` của tin, gọi `broadcast` xuống `news:{coin}` (type `news_sentiment`).
- `frontend/src/api/news.ts`, `frontend/src/features/news/news-list.tsx` (nhãn sentiment có màu và điểm), `frontend/src/features/news/sentiment-summary.tsx` (tỉ lệ Positive, Neutral, Negative), `frontend/src/pages/news-page.tsx`.

File sửa: `backend/app/api/news.py` (mỗi tin kèm `sentiment` hoặc null; thêm `GET /api/news/sentiment-summary` nhận `coin`, `since` mặc định 7 ngày trước, trả số tin, số đã phân tích và tỉ lệ ba nhãn trên số đã phân tích), `backend/app/main.py`, `backend/app/config.py` (`SENTIMENT_MODEL_NAME`, `SENTIMENT_MODEL_REVISION`), `docker-compose.yml` (service `news` dùng image backend chạy `python -m app.news.scheduler`, không cần `torch`; service `sentiment` giữ profile riêng, chạy `sentiment_worker`), cùng các file phần chung ở trên.

Các bước:

- [ ] 19/12 sáng: hướng dẫn cả nhóm xóa dữ liệu `experiments`; ghi bước này vào README; gộp migration `create_news_sentiments` sau `create_trades` và `create_search_runs`.
- [ ] 19/12: viết `sentiment_repository.py`, `finbert_analyzer.py`; chạy thử trong container `sentiment` trên ba tiêu đề thật.
- [ ] 20/12: viết `sentiment_worker.py`; tách service `news` và `sentiment` trong `docker-compose.yml`; xác nhận tắt `sentiment` thì `news` vẫn thu thập.
- [ ] 21/12: sửa `api/news.py`, viết `realtime.py`; sinh lại `schema.d.ts`.
- [ ] 22/12: viết trang news; nạp danh sách tin và tóm tắt khi mở trang, cập nhật khi có message trên `news:BTC`.
- [ ] 23/12: viết README bản đầu: yêu cầu cài đặt, chạy bằng `docker compose`, bật profile `sentiment`, lệnh backfill, xóa `experiments` khi nâng cấp từ phase 1, tóm tắt kiến trúc (ba loại tiến trình, các event chính, công thức điểm), các bước demo 1 đến 8.
- [ ] Suốt phase: xem mọi pull request có thư mục `migrations/`; giữ scheduler chạy trên máy demo.

Test phải viết:

- `backend/tests/news/test_sentiment_repository.py`: lưu trùng (`news_id`, `model_version`) còn một dòng; hai model version là hai dòng; `summary` đếm đúng theo kết quả mới nhất.
- `backend/tests/news/test_sentiment_worker.py`: dùng một analyzer kiểm thử cài `SentimentAnalyzer`: `NewsCollected` tạo một dòng và một `SentimentAnalyzed`; event lặp lại không gọi analyzer lần hai; khởi động phân tích bù tin chưa có kết quả.
- `backend/tests/news/test_news_imports.py`: `collector.py`, `scheduler.py`, `rss_provider.py`, `api/news.py` không import `transformers`, `torch` hay `finbert_analyzer`.
- `backend/tests/news/test_finbert_analyzer.py` (marker `finbert`, chỉ chạy trong container `sentiment`): ba tiêu đề "surges after institutional adoption", "exchange suffers security breach", "network upgrade scheduled" cho nhãn lần lượt `positive`, `negative`, `neutral`; `model_version` có revision.
- `backend/tests/api/test_news_api.py` (sửa): tin chưa phân tích có `sentiment` null; tỉ lệ trong tóm tắt cộng lại bằng 1.

Mốc cuối phase của D: trên máy demo, trang news hiện tin BTC thật có nhãn sentiment và tỉ lệ ba nhãn; tắt `sentiment` thì chart, search và trang news vẫn chạy (tin mới có `sentiment` null), bật lại thì tin bị lỡ được phân tích bù.

### Buổi ghép giữa phase (21/12 tối, khoảng 1 giờ)

- [ ] Gộp mọi nhánh vào `main`; `alembic heads` còn một head; `alembic upgrade head` chạy được trên database trống.
- [ ] Chạy thử `POST /api/search-runs` bằng curl với composite: `experiments` có `metrics`, `score`; `trades` có dòng; `redis-cli psubscribe 'events:*'` thấy đủ chuỗi event ở mục luồng dữ liệu.
- [ ] Mỗi người báo số giờ còn lại; áp dụng thứ tự cắt ở mục Rủi ro nếu có vai vượt quá.

### Buổi ghép cuối phase (23/12 tối, khoảng 1,5 giờ)

- [ ] Chạy toàn bộ mục Verification trên máy demo và một máy Windows.
- [ ] Diễn tập kịch bản demo bước 1 đến 8 hai lần, bấm giờ; ghi lỗi và người sửa trước trưa 24/12.

### Buổi demo nội bộ (24/12 chiều, khoảng 1 giờ, bắt buộc)

- [ ] Trước demo: `docker compose --profile sentiment up -d --build --scale worker=2`, chạy backfill sáu khung thời gian đến hiện tại sau khi `api` đã chạy, kiểm tra `GET /api/health`.
- [ ] Bước 1 (A): mở trang Chart, bốn chart `5m`, `15m`, `1h`, `4h` cập nhật realtime; đổi một chart sang `1d` để chứng minh chỉ chart đó nạp lại.
- [ ] Bước 2 đến 5 (C): trang Search, chọn đủ bốn strategy, bấm START SEARCH; số candidate và candidate đang chạy thay đổi; leaderboard tự đổi; pause rồi resume một lần.
- [ ] Bước 6 và 7 (A, B): bấm Top 1, chart hiện overlay, Buy/Sell, Entry/Exit; metrics và bảng trade khớp nhau; chỉ ra `spec_hash` và `code_version`.
- [ ] Bước 8 (D): trang News với tỉ lệ Positive, Neutral, Negative của BTC.
- [ ] Sau demo: ghi mọi lỗi vào phase 3, cập nhật `status` các phase, gắn tag `phase-2` trên `main`. Phase 3 chỉ bắt đầu khi tám bước trên chạy được.

## Verification

Chạy từ thư mục gốc của repo, sau `docker compose --profile sentiment up -d --build --scale worker=2`:

```bash
docker compose exec api alembic heads
docker compose exec api python -m app.market_data.backfill --symbol BTCUSDT --timeframe 5m --start 2026-12-20 --end 2026-12-25
docker compose exec api python -m app.market_data.backfill --symbol BTCUSDT --timeframe 4h --start 2026-09-01 --end 2026-12-25
curl http://localhost:8000/api/strategies
curl -X POST http://localhost:8000/api/search-runs -H 'Content-Type: application/json' -d '{"strategy_ids":["ma_crossover","rsi","bollinger","support_resistance"],"dataset":{"exchange":"binance","symbol":"BTCUSDT","timeframe":"1h","start_time":1788220800000,"end_time":1796083200000},"stop_conditions":{"max_candidates":100,"time_limit_seconds":600,"no_improvement":40}}'
curl -X POST http://localhost:8000/api/search-runs/<run_id>/pause
curl http://localhost:8000/api/search-runs/<run_id>
curl -X POST http://localhost:8000/api/search-runs/<run_id>/resume
curl "http://localhost:8000/api/leaderboard?symbol=BTCUSDT&timeframe=1h&sort_by=score&k=10"
curl "http://localhost:8000/api/leaderboard?symbol=BTCUSDT&timeframe=1h&sort_by=max_drawdown&k=10"
curl http://localhost:8000/api/experiments/<experiment_id>
curl http://localhost:8000/api/experiments/<experiment_id>/trades
curl http://localhost:8000/api/experiments/<experiment_id>/overlays
docker compose exec postgres psql -U postgres -d cryptoinsight -c "select e.experiment_id, (e.metrics->>'num_trades')::int as n, count(t.seq) from experiments e left join trades t using (experiment_id) group by 1, 2 having (e.metrics->>'num_trades')::int <> count(t.seq)"
curl "http://localhost:8000/api/news?coin=BTC&limit=5"
curl "http://localhost:8000/api/news/sentiment-summary?coin=BTC"
docker compose stop sentiment && curl http://localhost:8000/api/health && docker compose start sentiment
docker compose exec sentiment pytest -m finbert
docker compose exec api pytest -m "not finbert"
docker compose exec api ruff check .
docker compose exec api pyright
cd frontend && npm run build
```

Phase đạt khi:

- `alembic heads` in đúng một head; ba bảng mới `trades`, `search_runs`, `news_sentiments` có trên database trống.
- Bốn chart realtime trên một màn hình; đổi timeframe một chart thì khung WS chỉ có `unsubscribe` kênh cũ và `subscribe` kênh mới, ba chart kia không gửi request.
- `GET /api/strategies` có bốn strategy và hai kiểu combiner; thêm Bollinger và Support/Resistance không sửa `backtester.py` ngoài dòng bỏ `NotImplementedError` và không sửa frontend.
- Search run đi qua `running`, `paused`, `running`, `completed`; `candidates_tested` dừng đúng điều kiện; gọi `pause` khi đã `completed` trả 409.
- Leaderboard thay đổi trên trình duyệt trong lúc search chạy mà không refresh; đổi `sort_by` cho thứ tự khác; câu truy vấn đối chiếu `num_trades` với bảng `trades` không trả dòng nào.
- Trang experiment của Top 1 vẽ overlay của mọi strategy con, marker Buy/Sell, Entry/Exit; metrics trên trang khớp `GET /api/experiments/{id}`.
- `grep -rE "app\.backtest" backend/app/search/search_loop.py backend/app/search/search_manager.py backend/app/search/stop_conditions.py backend/app/search/generators` không có kết quả.
- Tin BTC có nhãn sentiment và `model_version`; tóm tắt có tỉ lệ ba nhãn; tắt `sentiment` thì `GET /api/health`, chart và search vẫn chạy.
- `pytest`, `ruff`, `pyright`, build frontend qua cả trên máy lẫn CI; `pytest -m finbert` qua trong container `sentiment`.
- Buổi demo 24/12 chạy trọn bước 1 đến 8.

## Rủi ro

| Rủi ro | Cách xử lý |
|---|---|
| C vẫn là vai nặng nhất (khoảng 16 giờ sau khi giao giao diện leaderboard cho A), B sát giới hạn (khoảng 15 giờ) | Buổi ghép 21/12 kiểm tra giờ còn lại. Nếu B trễ, D nhận `metrics-panel.tsx`. Không âm thầm bỏ việc |
| Cả phase trễ, không kịp mốc 24/12 | Cắt theo thứ tự: (1) đẩy tin realtime qua `news:{coin}`, trang news nạp khi mở là đủ cho bước 8; (2) tự gửi lại `subscribe` khi `/ws` mở lại; (3) sắp xếp leaderboard theo tiêu chí khác `score` trên giao diện, API vẫn giữ; (4) generator chỉ sinh combiner `majority`, `weighted` vẫn có và có test; (5) chấm điểm bù khi `api` khởi động. Không cắt bất kỳ phần nào của bước 1 đến 8 hay danh sách MVP |
| B trễ evaluator, C không ghép được `backtest_task` | Mốc tối 19/12; evaluator chỉ là hàm thuần trên danh sách `Trade`, B làm trước mọi việc khác |
| Majority vote của các tín hiệu dạng sự kiện (cắt MA) hiếm khi trùng nhau, nhiều composite có 0 trade | Chấp nhận vì đề không chấm lãi lỗ; `LEADERBOARD_MIN_TRADES` loại các experiment này khỏi bảng; ghi nhận xét này vào ADR |
| Mất event pub/sub khi `api` hoặc `sentiment` khởi động lại | Ranking chấm điểm bù và sentiment worker phân tích bù khi khởi động; run đang chạy chuyển `stopped`. Retry và DLQ để phase 3 |
| Sáu luồng WebSocket tới Binance bị giới hạn | Binance cho phép nhiều luồng mỗi IP; nếu bị chặn, đổi sang combined stream trong `BinanceProvider` mà không đổi interface |
| Khoảng trống nến giữa lúc backfill và lúc ingest bắt đầu | Chạy backfill sau khi `api` đã chạy; bù nến tự động thuộc phase 3 |
| `/overlays` tính lại trong `api` làm chậm request | Dataset khoảng 2.000 nến, tính dưới một giây trong `asyncio.to_thread`; nếu chậm thì giới hạn số nến trả về chứ không lưu overlay |
| Model FinBERT tải lâu hoặc mạng chặn Hugging Face trên máy demo | D tải model vào volume trước 22/12; cố định revision; tắt `sentiment` không ảnh hưởng phần khác |
| Ba migration mới cùng ngày tạo nhiều head | Thứ tự chốt sáng 19/12; CI chặn khi có hơn một head; D xem mọi pull request có `migrations/` |

## Thay đổi hợp đồng đã đưa vào phase 0

Khi viết chi tiết phase này, các chỗ thiếu hoặc chưa rõ sau đã được bổ sung thẳng vào [phase 0](phase-00-contracts-and-skeleton.md), nên `contracts-v0` đã bao gồm chúng. Nếu phase 1 thực tế làm khác một mục thì giữ dạng đang chạy và sửa plan này.

- `Overlay.points`: chốt một kiểu `OverlayPoint` gồm `time`, `value`, `upper`, `lower`, `text` (các trường ngoài `time` cho phép null). `line` dùng `value`; `band` dùng `upper`, `lower` và `value` cho đường giữa; `zone` dùng `upper`, `lower`; `marker` dùng `value` là giá và `text` là `BUY` hoặc `SELL`.
- `LeaderboardUpdated`: payload thêm `exchange`, `symbol`, `timeframe` bên cạnh danh sách `LeaderboardEntry`, vì gateway cần biết kênh `leaderboard:{exchange}:{symbol}:{timeframe}`.
- Tên kênh `candles` và `leaderboard` có thêm `exchange`, để thêm sàn thứ hai không phải đổi tên kênh.
- `SearchRun`: thêm `dataset`, `strategy_ids`, `in_flight` (nhãn các candidate đang chạy), `best_experiment_id`, `elapsed_ms`, `stop_reason`, vì bảng điều khiển search cần hiện candidate đang chạy và lý do dừng.
- `SentimentResult.label`: chốt là enum `positive`, `neutral`, `negative` theo nhãn của FinBERT.
- `StrategySpec.combiner`: chốt `type` là `majority` hoặc `weighted`; `weights` theo đúng thứ tự `children`, bỏ qua khi `majority`; `threshold` trong khoảng (0, 1].
- `Metrics`: ghi rõ `total_return` và `max_drawdown` là tỉ lệ, `max_drawdown` là số âm hoặc 0.

## Quyết định đã chốt

- Công thức điểm giữ như mục của C: mốc chuẩn hóa lãi lỗ 50%, sụt 50%, và `LEADERBOARD_MIN_TRADES` bằng 5.
- Leaderboard gộp theo cặp tiền và khung thời gian, không lọc theo khoảng ngày. Khi demo, mỗi khung thời gian chỉ dùng một khoảng ngày. Đây là hạn chế đã biết, ghi vào mục hạn chế của tài liệu kiến trúc kèm cách sửa (lọc thêm theo `start_time` và `end_time`).

## Câu hỏi còn mở

- Run đang chạy bị chuyển `stopped` khi `api` khởi động lại; chấp nhận cho MVP hay phase 3 cần chạy tiếp từ `seed` đã lưu?
- `backtest_task.py` đang nằm trong `search/` và import backtester; có nên chuyển sang `backtest/` ở phase 3 để ranh giới module rõ hơn khi vấn đáp không?
