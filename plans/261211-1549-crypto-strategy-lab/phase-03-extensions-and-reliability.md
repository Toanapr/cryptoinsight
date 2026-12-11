---
phase: 3
title: "Mở rộng và độ tin cậy"
status: pending
priority: P1
effort: "4d"
dependencies: [2]
---

# Phase 3: Mở rộng và độ tin cậy

Bản nháp: rà lại vào buổi demo nội bộ cuối phase 2 (24/12) theo những gì phase 2 thực sự làm ra.

Thời gian: 25–28/12 (thứ Sáu đến thứ Hai, gồm hai ngày cuối tuần). Chỉ bắt đầu khi mốc MVP của phase 2 đạt. Bốn người làm song song, mỗi người khoảng 10–12 giờ công, tổng khoảng 45 giờ; Genetic generator là mục tùy chọn nằm ngoài con số này.

Tài liệu nền: [phase 0](phase-00-contracts-and-skeleton.md) (hợp đồng, interface, event, API), [phase 1](phase-01-vertical-slices.md) (tên file, bảng, hàm đã có), [phase 2](phase-02-mvp-integration.md), [tổng quan kiến trúc](../../docs/architecture-overview.md), [phân công](team-ownership.md). Đề bài: mục 17, 18, 23, 24, 30, 32, 40–44, 45.3, 46.

## Goal

Biến các scenario vấn đáp của đề (thêm MACD, đổi generator, tăng số backtest, News lỗi, Binance mất kết nối) thành thứ chạy được trước giảng viên, có kịch bản diễn tập và số đo thật, đồng thời chạy được bước 9 và 10 của kịch bản demo.

## Ngoài phạm vi của phase này

- Tính năng mới ngoài danh sách dưới đây; chart, search, leaderboard, trang news giữ như phase 2.
- Prometheus, Grafana, Kafka hay bất kỳ công nghệ nào ngoài stack đã chốt. Số liệu quan sát chỉ qua endpoint và bảng điều khiển.
- Sàn thứ hai, phí giao dịch, lệnh short, Stop Loss.
- Bayesian Optimization, LLM-generated Strategy và các cách tìm kiếm khác ở mục 18 của đề, trừ Genetic (tùy chọn).
- Bản cuối tài liệu kiến trúc, README và ADR hoàn chỉnh (phase 4). Phase này chỉ viết bản đầu.

## Phụ thuộc và điểm giao nhau

| Người chờ | Người giao | Thứ được giao | Hạn |
|---|---|---|---|
| Cả nhóm | B, C, D | Đồng ý các mục ở "Đề xuất sửa hợp đồng"; gắn tag hợp đồng tiếp theo | Trưa 25/12 |
| B | D | Hàm đọc chuỗi sentiment theo giờ và dữ liệu đã dựng lại cho BTC | Trưa 26/12 |
| C | B | `SentimentStrategy` đã đăng ký, worker nạp được dữ liệu đầu vào cho strategy | Tối 26/12 |
| D | C | Retry và idempotency đã gộp vào `main` (benchmark chạy trên worker ổn định) | Tối 26/12 |
| A | B | Bảng trade của phase 2 phát được sự kiện chọn một dòng | Tối 26/12 |
| D | A, B, C | Mỗi người một đoạn mô tả luồng của mình cho tài liệu kiến trúc | Tối 27/12 |

Quy tắc chờ: không ai đứng chờ. B viết `SentimentStrategy` và test với bảng sentiment dựng trong test cho đến khi D giao; D chạy benchmark thử trên `main` hiện có rồi chạy lại khi C gộp; C chạy bước 9 và 10 bằng strategy information của B ngay khi nhánh của B gộp.

## Files to Create / Modify

Phần chung: `backend/app/contracts/strategy.py` (thêm trường theo đề xuất sửa hợp đồng, B sửa, cả nhóm duyệt), `backend/app/config.py` (mỗi người thêm biến của mình), `.env.example`, `frontend/src/api/schema.d.ts` (sinh lại sau khi thêm endpoint).

Danh sách file riêng nằm trong phần của từng người. Mọi migration nằm trong `backend/migrations/versions/`; phase này chỉ có một migration mới (`create_sentiment_hourly` của D).

## Tasks & Steps

### Vai A: Reconnect, bù nến, highlight trade (khoảng 12 giờ)

A không có bảng mới. Bảng `candles` và khóa chính ghép của phase 1 là thứ làm cho việc ghi lại nến trùng trở nên an toàn.

File tạo mới:

- `backend/app/market_data/backoff.py`: lớp backoff tăng dần có giới hạn: lần chờ đầu `MARKET_RECONNECT_BASE_SECONDS`, nhân đôi sau mỗi lần thất bại, không vượt `MARKET_RECONNECT_MAX_SECONDS`, cộng thêm jitter nhỏ; đặt lại về lần đầu khi nhận được message đầu tiên sau khi nối lại.
- `backend/app/market_data/gap_filler.py`: hàm bù khoảng nến thiếu cho một stream: nhận khoảng thời gian thiếu, gọi `fetch_candles` của `MarketDataProvider` với `DatasetRef` tương ứng, ghi bằng `upsert_many`, phát `CandleClosed` cho từng nến theo thứ tự `open_time` tăng dần. Hàm không import `binance.py`.
- `frontend/src/realtime/connection-status-badge.tsx`: nhãn trạng thái kết nối `/ws` (đang kết nối, đã kết nối, đang nối lại).

File sửa:

- `backend/app/market_data/ingest.py`: thay chờ cố định 5 giây bằng backoff; mỗi stream giữ `open_time` của nến đã đóng gần nhất; khi nến nhận được cách nến đã đóng gần nhất hơn một khung thời gian thì gọi bù khoảng thiếu trước rồi mới xử lý nến đó; nến đã đóng có `open_time` nhỏ hơn hoặc bằng nến đã đóng gần nhất vẫn được upsert nhưng không phát event (tránh chart nhận nến lùi thời gian); khi khởi động, lấy nến đã đóng gần nhất trong database và bù đến hiện tại, tối đa `MARKET_GAP_FILL_MAX_CANDLES` nến mỗi stream.
- `backend/app/market_data/repository.py`: thêm `latest_open_time(exchange, symbol, timeframe)`.
- `backend/app/api/health.py`: thêm mục `market` gồm trạng thái kết nối ingest, thời điểm nhận message gần nhất, số lần nối lại (D duyệt vì D sở hữu file).
- `backend/app/config.py`: `MARKET_RECONNECT_BASE_SECONDS` (mặc định 1), `MARKET_RECONNECT_MAX_SECONDS` (mặc định 60), `MARKET_GAP_FILL_MAX_CANDLES` (mặc định 1.000).
- `frontend/src/realtime/ws-client.ts`: tự nối lại với backoff tăng dần có giới hạn (việc gửi lại `subscribe` đã có từ phase 2, làm ở đây nếu phase 2 đã cắt) và báo sự kiện "đã nối lại" cho người dùng client.
- `frontend/src/features/chart/candle-chart.tsx`: khi `/ws` nối lại thì gọi `GET /api/candles` từ nến cuối đang hiển thị đến hiện tại và ghép vào dữ liệu chart; bỏ qua nến có thời điểm nhỏ hơn nến cuối.
- `frontend/src/features/chart/experiment-chart.tsx`: nhận trade được chọn để highlight.
- `frontend/src/features/experiment/trade-table.tsx` (B sở hữu, A sửa sau khi B đồng ý): bấm một dòng thì phát trade được chọn qua state chung của trang.

Các bước:

- [ ] 25/12: viết `backoff.py` và test; sửa `ingest.py` dùng backoff, ghi log mức warning mỗi lần nối lại kèm thời gian chờ.
- [ ] 25/12: viết `latest_open_time` và `gap_filler.py`; gọi bù khi khởi động `api`.
- [ ] 26/12: thêm phát hiện khoảng thiếu trong vòng nhận nến và quy tắc nến trùng, nến sai thứ tự; viết test ingest với stream giả lập trong test.
- [ ] 26/12: thêm mục `market` vào `GET /api/health`.
- [ ] 27/12: frontend: `ws-client.ts` tự nối lại, `connection-status-badge.tsx`, chart nạp lại đoạn thiếu khi nối lại.
- [ ] 27/12: thêm cách đo độ trễ đến chart: với mỗi nến `1m` vừa đóng, frontend ghi vào console hiệu giữa lúc nhận message và thời điểm đóng nến; lấy 100 mẫu, ghi p50 và p95 vào `docs/measurements.md` kèm giới hạn của cách đo (gồm cả độ trễ phía Binance và lệch đồng hồ máy).
- [ ] 27/12: chạy diễn tập lỗi số 1 trên máy demo, ghi kết quả vào `docs/scenario-evidence.md`.
- [ ] 28/12 (dễ cắt): highlight trade: bấm một dòng thì chart cuộn đến khoảng thời gian của trade, nhấn mạnh hai marker Entry và Exit của trade đó, làm mờ các marker khác, vẽ một vùng giữa giá vào và giá ra; bấm lần nữa thì bỏ highlight.
- [ ] 28/12: viết ADR nháp "kết nối lại có backoff và bù nến qua REST" tại `docs/adr/`.

Test phải viết:

- `backend/tests/market_data/test_backoff.py`: chuỗi thời gian chờ tăng gấp đôi và dừng ở giới hạn; đặt lại về lần đầu sau khi thành công; jitter không vượt biên độ đã định.
- `backend/tests/market_data/test_gap_filler.py`: database có nến đến thời điểm t, provider giả lập trả nến của khoảng thiếu; sau khi bù không còn khoảng hở; event phát theo thứ tự tăng dần; bù lại lần hai không thêm dòng.
- `backend/tests/market_data/test_ingest_recovery.py`: stream giả lập ném lỗi kết nối hai lần thì thời gian chờ tăng; nến nhảy cóc kích hoạt bù đúng khoảng; nến đã đóng đến hai lần chỉ phát một `CandleClosed`; nến cũ đến sau không được phát.

Mốc cuối phase của A: diễn tập lỗi số 1 đạt; truy vấn tìm khoảng hở trong `candles` (ở mục Verification) trả rỗng cho khoảng thời gian diễn tập; khởi động lại `api` thì chart tự nối lại và không thiếu nến.

### Vai B: SentimentStrategy, chống look-ahead, diễn tập MACD (khoảng 11 giờ)

Cách mở rộng `StrategyContext` mà strategy vẫn không truy cập database: strategy khai báo dữ liệu đầu vào mình cần trong `StrategyMeta` (ví dụ `sentiment`); nơi dựng context (backtester, endpoint overlay) nạp dữ liệu đó qua một hàm nạp đầu vào rồi đặt vào context dưới dạng bảng có cột thời điểm. Strategy chỉ đọc bảng trong context; nó không biết dữ liệu đến từ PostgreSQL hay từ đâu. Strategy không khai báo gì thì không có truy vấn thêm, nên MA, RSI, Bollinger, Support/Resistance và MACD không bị ảnh hưởng. Chi tiết trường mới nằm ở mục "Đề xuất sửa hợp đồng".

File tạo mới:

- `backend/app/backtest/inputs.py`: hàm nạp đầu vào theo tên cho một `DatasetRef`; hiện chỉ có `sentiment`, đổi `symbol` sang coin bằng hàm của D rồi gọi hàm đọc chuỗi sentiment theo giờ của D với `model_version` ghép từ `SENTIMENT_MODEL_NAME` và `SENTIMENT_MODEL_REVISION` đã có từ phase 2; hàm hợp danh sách đầu vào của một spec tổ hợp từ các nút con.
- `backend/app/strategy/strategies/sentiment.py`: id `news_sentiment`, version `1`, category `information`, đầu vào `sentiment`; tham số `window_hours` (1–24, mặc định 1), `buy_threshold` (0,1–0,9, mặc định 0,5), `sell_threshold` (từ -0,9 đến -0,1, mặc định -0,5), `min_news` (1–10, mặc định 1). Với mỗi nến, chỉ dùng các khung giờ đã kết thúc trước hoặc đúng thời điểm đóng của nến, lấy trung bình có trọng số theo số tin trong `window_hours` giờ gần nhất; trên ngưỡng mua thì `BUY`, dưới ngưỡng bán thì `SELL`; thiếu dữ liệu hoặc ít tin hơn `min_news` thì `HOLD`. Overlay là đường sentiment trung bình ở pane `separate`.
- `backend/tests/fixtures/btcusdt_1h_sample.json`: khoảng 500 nến BTCUSDT `1h` thật xuất từ bảng `candles`, dùng làm đầu vào cho test look-ahead.
- `backend/tests/strategy/test_no_lookahead.py`, `backend/tests/strategy/test_sentiment_strategy.py`, `backend/tests/backtest/test_inputs.py`.
- Nhánh diễn tập `demo/macd`: chỉ có `backend/app/strategy/strategies/macd.py`, một dòng import trong `backend/app/strategy/strategies/__init__.py` và `backend/tests/strategy/test_macd.py`.

File sửa: `backend/app/contracts/strategy.py`, `backend/app/strategy/base.py` (trường đầu vào của `StrategyContext`), `backend/app/backtest/backtester.py` (`run_backtest` nhận thêm đầu vào đã nạp), `backend/app/search/backtest_task.py` (gọi hàm nạp đầu vào trước khi backtest; C duyệt), `backend/app/strategy/overlay_builder.py` và `backend/app/api/experiments.py` (dựng context có đầu vào), `backend/app/strategy/strategies/__init__.py` (một dòng cho `news_sentiment`).

Các bước:

- [ ] 25/12 sáng: trình bày đề xuất sửa hợp đồng trong buổi họp ngắn; sửa `contracts/strategy.py` và `base.py`; giữ giá trị mặc định rỗng để mọi strategy cũ chạy không đổi.
- [ ] 25/12: viết `test_no_lookahead.py` chạy cho mọi strategy trong `registry.list_meta()` với tham số mặc định và cho một spec tổ hợp: chạy trên toàn bộ fixture và trên fixture bị cắt ở các vị trí k khác nhau; tín hiệu của các nến trước k phải giống nhau. Vì test lặp qua registry nên strategy thêm sau (kể cả MACD) tự được kiểm tra.
- [ ] 25/12–26/12: sửa strategy nào làm test thất bại. Phase 2 đã định nghĩa Support/Resistance chỉ từ các nến trước nến đang xét và có test riêng; test tổng quát này kiểm lại điều đó cùng mọi strategy khác và composite.
- [ ] 26/12: viết `sentiment.py` và `inputs.py`; sửa `run_backtest`, endpoint overlay và (cùng C) `backtest_task.py`; đăng ký `news_sentiment`.
- [ ] 26/12 chiều: nối với hàm của D, chạy CLI backtest `news_sentiment` trên BTCUSDT `1h` trong khoảng đã có tin; gộp và báo C.
- [ ] 27/12: diễn tập MACD trên nhánh `demo/macd` tách từ `main`: id `macd`, category `trend`, tham số `fast_period`, `slow_period`, `signal_period` (mặc định 12, 26, 9); EMA tính bằng pandas ngay trong `macd.py` để không phải sửa `indicators.py`; overlay đường MACD và đường signal ở pane `separate`. Không gộp nhánh vào `main`; giữ nguyên để demo.
- [ ] 27/12: chạy nhánh MACD với `docker compose up` và kiểm tra: MACD có trong `GET /api/strategies`, có trong bộ chọn strategy, backtest được, chart vẽ được overlay, Domain-guided chọn được MACD vào nhóm trend, test look-ahead tự chạy cho MACD.
- [ ] 27/12: lập bảng bằng chứng trong `docs/scenario-evidence.md`: kết quả `git diff --stat main...demo/macd` và bảng các component Controller, Backtester, Evaluator, Combiner, Ranking, Search, UI, Database, Contracts với cột "Có sửa không" và "Vì sao không cần sửa".
- [ ] 28/12: chạy bước 9 cùng C; viết ADR nháp "mở rộng StrategyContext bằng đầu vào khai báo trong StrategyMeta" tại `docs/adr/`.

Test phải viết:

- `backend/tests/strategy/test_no_lookahead.py`: như mô tả ở bước 25/12.
- `backend/tests/strategy/test_sentiment_strategy.py`: bảng sentiment dựng trong test cho `BUY`, `SELL`, `HOLD` đúng nến; thêm một khung giờ kết thúc sau thời điểm đóng của nến t thì tín hiệu của nến t không đổi; một tin xuất bản đúng trong khung giờ của nến t+1 không ảnh hưởng nến t; không có dữ liệu thì mọi tín hiệu là `HOLD`.
- `backend/tests/backtest/test_inputs.py`: spec không cần đầu vào thì không gọi hàm đọc sentiment; spec tổ hợp có một nút `news_sentiment` thì nạp đúng một lần; chuỗi trả về chỉ chứa khung giờ có thời điểm kết thúc không vượt `end_time` của dataset.
- `backend/tests/strategy/test_macd.py` (chỉ trên nhánh diễn tập): giá dựng sẵn cho đường MACD cắt đường signal đúng nến mong đợi.

Mốc cuối phase của B: `test_no_lookahead.py` qua cho mọi strategy; backtest `news_sentiment` trên dữ liệu thật cho ra trade; bảng MACD có trong `docs/scenario-evidence.md` và `git diff --stat` chỉ liệt kê ba file đã nêu.

### Vai C: Generator, retry, idempotency, số liệu quan sát (khoảng 12 giờ, Genetic thêm khoảng 5 giờ)

C không có bảng mới. Số liệu quan sát tính từ bảng `experiments` và các registry của RQ, không thêm nơi lưu thứ hai.

File tạo mới:

- `backend/app/search/generators/param_sampling.py`: hàm lấy tham số ngẫu nhiên trong schema của `StrategyMeta`, tách ra từ `random_generator.py` để hai generator dùng chung.
- `backend/app/search/generators/domain_guided_generator.py`: `DomainGuidedGenerator` cài `StrategyGenerator`. Cấu hình gồm `required_categories` (ví dụ `trend`, `momentum`, `structure`), `optional_categories`, `max_children`, `combiner` và `seed`. Mỗi lần `propose` lấy đúng một strategy cho mỗi nhóm bắt buộc, thêm tối đa một strategy cho mỗi nhóm tùy chọn khi còn chỗ, không bao giờ có hai strategy cùng nhóm, bỏ spec trùng `spec_hash`. Nhóm bắt buộc không có strategy nào trong search space thì báo lỗi ngay khi tạo. `feedback` chỉ ghi nhận số kết quả.
- `backend/app/search/stats.py`: hàm tính số liệu quan sát của một search run.
- `backend/app/search/recovery.py`: hàm tìm job của một run đã bị bỏ dở (worker chết) và đẩy lại khi còn lượt retry.
- `backend/app/api/search_observability.py`: `GET /api/search-runs/{id}/stats`, `GET /api/search-runs/{id}/failed-jobs`, `GET /api/generators`.
- `frontend/src/api/search-observability.ts`, `frontend/src/features/search/search-stats-panel.tsx`, `frontend/src/features/search/failed-jobs-table.tsx`.
- Tùy chọn: `backend/app/search/generators/genetic_generator.py`.

File sửa:

- `backend/app/search/generators/__init__.py`: bảng tên generator sang lớp và hàm dựng generator theo tên và cấu hình. Thêm generator mới là thêm một lớp và một dòng trong bảng này.
- `backend/app/search/generators/random_generator.py`: dùng `param_sampling.py`.
- `backend/app/search/rq_job_queue.py`: `enqueue` gắn retry có giới hạn (`BACKTEST_MAX_RETRIES`, khoảng chờ tăng dần) và `job_timeout` (`BACKTEST_JOB_TIMEOUT_SECONDS`); ghi số lần thử vào metadata của job.
- `backend/app/search/experiment_store.py`: phase 2 đã lưu experiment và trade trong cùng một transaction; phase này thêm quy tắc chỉ ghi trade khi dòng experiment vừa được tạo hoặc vừa chuyển từ `failed` sang `completed`.
- `backend/app/search/search_loop.py` và `backend/app/search/search_manager.py`: dựng generator qua hàm trong `generators/__init__.py` thay vì tạo thẳng `RandomGenerator`; đếm `candidates_tested` và `failed_jobs` theo số `experiment_id` khác nhau trong database thay vì đếm event; mỗi nhịp kiểm tra gọi `recovery.py`.
- `backend/app/api/search_runs.py`: `POST /api/search-runs` nhận `generator` và `generator_config`.
- `frontend/src/features/search/search-panel.tsx`: ô chọn generator lấy danh sách từ `GET /api/generators`, ô cấu hình dạng JSON điền sẵn mặc định; gắn `search-stats-panel.tsx` và `failed-jobs-table.tsx`.
- `backend/app/config.py`: `BACKTEST_MAX_RETRIES` (mặc định 2), `BACKTEST_JOB_TIMEOUT_SECONDS` (mặc định 60).

Các bước:

- [ ] 25/12 sáng: thử nghiệm ngắn (tối đa 1 giờ) với bản RQ trong lockfile: `docker kill` một worker đang chạy job rồi xem job đi đâu (registry đang chạy, registry lỗi, có tự retry không) và mất bao lâu. Ghi kết quả vào ADR; kết quả quyết định `recovery.py` chỉ cần gọi dọn registry hay phải tự đẩy lại job.
- [ ] 25/12: pull request chuẩn bị: `param_sampling.py`, bảng generator trong `__init__.py`, vòng search và `POST /api/search-runs` dựng generator theo tên, `GET /api/generators`. Hành vi với `random` không đổi.
- [ ] 26/12: pull request riêng chỉ gồm `domain_guided_generator.py`, một dòng đăng ký và test. Pull request này không được chạm `backtest/`, evaluator, ranking; kết quả `git diff --stat` của nó được dán vào `docs/scenario-evidence.md`.
- [ ] 26/12: retry trong `rq_job_queue.py`, `recovery.py`, transaction trong `experiment_store.py`, đếm theo database trong vòng search.
- [ ] 27/12: `stats.py` và ba endpoint; số liệu gồm trạng thái vòng lặp, generator, `candidates_tested`, số job đang chờ và đang chạy, số worker, thời gian backtest trung bình và p95 từ `duration_ms`, số job lỗi, số candidate mỗi phút, strategy đứng đầu kèm `spec_hash` và `code_version`.
- [ ] 27/12: frontend: bảng điều khiển nạp số liệu khi mở trang, nạp lại (tối đa mỗi giây một lần) khi có message trên kênh `search:{run_id}`; bảng job lỗi hiện `experiment_id`, strategy, số lần thử, lỗi.
- [ ] 28/12: chạy bước 10 với Domain-guided, diễn tập lỗi số 3; viết ADR nháp "generator theo kiểu `propose` và `feedback`, chọn theo tên" tại `docs/adr/`; bổ sung phần retry và idempotency vào ADR nháp về queue và worker đã viết ở phase 1.
- [ ] Tùy chọn, chỉ khi các mục trên đã xong: `GeneticGenerator`: thế hệ đầu lấy từ `param_sampling.py`, `feedback(results)` giữ điểm của thế hệ trước, thế hệ sau chọn cha mẹ bằng tournament, lai ghép danh sách nút con và tham số, đột biến tham số trong khoảng schema; đăng ký một dòng như Domain-guided.

Test phải viết:

- `backend/tests/search/test_domain_guided_generator.py`: mọi spec có đúng một strategy cho mỗi nhóm bắt buộc và không có hai strategy cùng nhóm; cùng `seed` cho cùng kết quả; `registry.build` dựng được mọi spec; thiếu strategy cho nhóm bắt buộc thì báo lỗi.
- `backend/tests/search/test_generator_factory.py`: dựng đúng lớp theo tên; tên lạ báo lỗi; `POST /api/search-runs` với generator lạ trả 422.
- `backend/tests/search/test_retry_idempotency.py`: dùng hàng đợi RQ chạy đồng bộ: job lỗi được thử lại không quá `BACKTEST_MAX_RETRIES` lần rồi dừng ở `failed`; chạy cùng một job hai lần thì bảng `experiments` có một dòng và số dòng `trades` bằng `num_trades`; `candidates_tested` không tăng ở lần thứ hai; job `failed` chạy lại thành công thì `failed_jobs` giảm.
- `backend/tests/search/test_search_stats.py`: với experiment ghi sẵn trong database test, số liệu trả về đúng số candidate, số lỗi, thời gian trung bình và strategy đứng đầu.
- `backend/tests/search/test_genetic_generator.py` (nếu làm): con sinh ra nằm trong khoảng schema; điểm cao được chọn làm cha mẹ nhiều hơn.

Mốc cuối phase của C: đổi từ `random` sang `domain_guided` chỉ bằng tham số khi tạo search run; pull request Domain-guided không chạm Backtester, Evaluator, Ranking; bảng điều khiển hiện đủ năm câu hỏi của mục 32.7; diễn tập lỗi số 3 đạt.

### Vai D: Chuỗi sentiment, benchmark, tài liệu kiến trúc (khoảng 11 giờ)

Bảng `sentiment_hourly` (migration `create_sentiment_hourly`):

| Cột | Kiểu | Ghi chú |
|---|---|---|
| `coin` | `text` | Khóa chính, ví dụ `BTC` |
| `bucket_start` | `bigint` | Khóa chính, đầu giờ UTC tính bằng mili giây; khung giờ là [bucket_start, bucket_start + 1 giờ) theo `published_at` |
| `model_version` | `text` | Khóa chính, lấy từ kết quả sentiment |
| `avg_score` | `double precision` | Trung bình điểm có dấu: tích cực là `score`, tiêu cực là `-score`, trung lập là 0 |
| `news_count`, `positive_count`, `neutral_count`, `negative_count` | `integer` | Số tin trong khung giờ |
| `updated_at` | `bigint` | Mili giây UTC |

Một tin có nhiều coin trong `related_coins` được tính cho từng coin. Mỗi dòng luôn được tính lại từ dữ liệu gốc (`news_items` nối với `news_sentiments`), không cộng dồn, nên tính lại nhiều lần vẫn cho cùng kết quả.

File tạo mới:

- `backend/app/news/sentiment_series.py`: hàm đổi `symbol` sang coin (`BTCUSDT` thành `BTC`); hàm tính lại một khung giờ; hàm đọc chuỗi theo coin, khoảng thời gian và `model_version`, trả bảng có thời điểm kết thúc khung giờ, `avg_score`, `news_count`; lệnh `python -m app.news.sentiment_series --rebuild --coin BTC`.
- `backend/app/search/benchmark.py`: lệnh `python -m app.search.benchmark` với `--generate` (sinh tập candidate cố định bằng `RandomGenerator` với seed cố định, ghi ra file), `--reset` (xóa experiment và trade của riêng dataset benchmark), `--run` (đẩy toàn bộ candidate qua `RQJobQueue`, chờ đủ số dòng `completed`, in thời gian, thông lượng và `duration_ms` trung bình). Sau lần đo cuối phải chạy `--reset`, vì leaderboard gộp theo cặp tiền và khung thời gian nên experiment của benchmark sẽ lẫn vào leaderboard `1h` của demo.
- `backend/benchmark/candidates.json`: tập candidate cố định của benchmark; đặt trong `backend/` để container `api` đọc được.
- `docs/measurements.md`: nơi duy nhất ghi số đo thật (benchmark worker, độ trễ đến chart), kèm cách đo, điều kiện máy, nhận xét. Phase 4 đo lại trên máy demo và ghi tiếp vào file này.
- `docs/scenario-evidence.md`: khung chung để A, B, C điền bằng chứng scenario và kết quả diễn tập lỗi.

File sửa: `backend/app/news/sentiment_worker.py` (sau khi lưu một `SentimentResult` thì tính lại khung giờ của tin đó cho từng coin), `backend/app/api/news.py` (`GET /api/news/sentiment-series` để kiểm tra bằng `curl`), `backend/migrations/env.py`, `docs/architecture-overview.md` (bỏ câu "chưa có code"; thêm bản đầu của bảy phần theo mục 45.3 ngay trong file này, không tạo file kiến trúc thứ hai).

Các bước:

- [ ] 25/12: migration, bảng `sentiment_hourly` trong `backend/app/news/models.py`, hàm tính lại khung giờ; báo nhóm trước khi gộp migration.
- [ ] 25/12: hàm đọc chuỗi, lệnh `--rebuild`; dựng lại toàn bộ chuỗi BTC trên máy demo từ tin đã thu thập từ 16/12.
- [ ] 26/12 sáng: nối vào worker sentiment; `GET /api/news/sentiment-series`; giao hàm đọc cho B.
- [ ] 26/12: backfill dataset benchmark BTCUSDT `1h` từ 01/06/2026 đến 01/09/2026 (khác dataset search để không đụng experiment của demo); viết `benchmark.py`; `--generate` 200 candidate.
- [ ] 27/12: chạy benchmark với 1, 2, 4 worker, mỗi cấu hình 3 lần, lấy trung vị. Điều kiện: service `sentiment` tắt, không có search run nào đang chạy, máy cắm sạc, ghi model CPU, số nhân, RAM, giới hạn CPU và RAM của Docker Desktop, hệ điều hành, `code_version`. Thông lượng là số candidate chia cho thời gian từ lúc đẩy job đầu tiên đến khi dòng `completed` cuối cùng xuất hiện.
- [ ] 27/12: ghi `docs/measurements.md`; so sánh với ước lượng 2 giây mỗi backtest trong tài liệu tổng quan và giải thích nếu 4 worker không nhanh gấp 4 lần (số nhân Docker được dùng, PostgreSQL, Redis).
- [ ] 27/12–28/12: bổ sung vào `docs/architecture-overview.md` các phần System Context, phân rã container và module, trách nhiệm component, Data Flow, Realtime Flow, Strategy Flow, Search và Backtest Flow, mỗi luồng một sơ đồ mermaid; phần công nghệ và lộ trình scale đã có trong file thì giữ nguyên. Phase 4 hoàn thiện và ghép phần của từng người.
- [ ] 28/12: viết ADR nháp "lưu chuỗi sentiment theo giờ tách khỏi model" tại `docs/adr/`; chạy diễn tập lỗi số 2.

Test phải viết:

- `backend/tests/news/test_sentiment_series.py`: tin tích cực, tiêu cực, trung lập cho đúng `avg_score` và số đếm; tin có hai coin được tính cho cả hai; tính lại hai lần không đổi kết quả; tin thuộc `model_version` khác không lẫn vào; hàm đọc chỉ trả khung giờ trong khoảng yêu cầu.
- `backend/tests/api/test_news_api.py` (thêm): `GET /api/news/sentiment-series` lọc đúng coin và khoảng.
- `backend/tests/search/test_benchmark.py`: `--generate` hai lần với cùng seed cho cùng file; `--reset` chỉ xóa experiment của dataset benchmark.

Mốc cuối phase của D: `sentiment_hourly` có dữ liệu BTC từ 16/12; `docs/measurements.md` có bảng 1, 2, 4 worker kèm cách đo; `docs/architecture-overview.md` có bản đầu của bảy phần theo mục 45.3.

### Bước 9 và 10 của kịch bản demo (B và C, 28/12, khoảng 1 giờ)

Search run của phase 2 dùng dữ liệu từ 01/09 đến 01/12, khi đó chưa có tin, nên SentimentStrategy sẽ chỉ trả `HOLD`. Bước 9 và 10 chạy trên dataset nằm trong khoảng đã có tin: BTCUSDT `15m` từ 17/12 đến 27/12 (A backfill trước 27/12).

- [ ] Bước 9: trên bảng điều khiển, thêm `news_sentiment` vào danh sách strategy của search space.
- [ ] Bước 10: tạo search run mới với `domain_guided`, nhóm bắt buộc `information`, nhóm tùy chọn `trend`, `momentum`, `structure`, `max_children` là 3; leaderboard hiện các tổ hợp kiểu MA với RSI với Sentiment, MA với Support/Resistance với Sentiment; bấm một dòng thì chart hiện overlay sentiment ở pane riêng.

## Diễn tập lỗi

Chạy trên máy demo, sau `docker compose up -d --build --scale worker=2` và `docker compose --profile sentiment up -d sentiment`. Kết quả từng lần ghi vào `docs/scenario-evidence.md`.

### 1. Rút mạng rồi cắm lại (A)

1. Mở trang Chart với 4 khung `5m`, `15m`, `1h`, `4h`; ghi lại thời điểm nến cuối của khung `1m` trong database.
2. Tắt Wi-Fi hoặc rút cáp mạng của máy trong 3 phút.
3. Trong lúc mất mạng: log `api` có các lần nối lại với thời gian chờ tăng dần đến tối đa 60 giây; `GET /api/health` vẫn trả lời và mục `market` báo mất kết nối; chart vẫn hiện dữ liệu cũ.
4. Bật mạng lại.
5. Kết quả mong đợi: trong vòng một chu kỳ backoff, log ghi bù khoảng thiếu kèm số nến; truy vấn tìm khoảng hở trả rỗng; chart các khung cập nhật tiếp và không có khoảng trống; làm thêm `docker compose restart api` thì nhãn trạng thái chuyển sang "đang nối lại" rồi "đã kết nối" mà không refresh trang.

### 2. Tắt service sentiment (D, B, C)

Cách chọn: SentimentStrategy trả `HOLD` khi không có dữ liệu sentiment, không loại nó khỏi search space. Lý do: backtest đọc chuỗi đã lưu trong PostgreSQL, không gọi service `sentiment`, nên tắt service chỉ làm các giờ mới không có dữ liệu; kết quả các khoảng đã có tin không đổi. Nếu loại khỏi search space, vòng search phải biết sức khỏe của một service khác, tạo phụ thuộc mà kiến trúc đang tránh, và kết quả của cùng một search run lại phụ thuộc thời điểm service sống hay chết.

1. Đang chạy search run của bước 10; mở trang Chart và trang News ở hai tab.
2. `docker compose stop sentiment`.
3. Kết quả mong đợi: chart vẫn cập nhật; search vẫn tăng `candidates_tested`; log `api` và `worker` không có lỗi mới; trang News vẫn hiện tin và tỉ lệ đã có, không có tin mới.
4. Chạy backtest `news_sentiment` trên khoảng từ lúc tắt service đến hiện tại: mọi tín hiệu của các nến trong khoảng không có dữ liệu là `HOLD`.
5. `docker compose --profile sentiment up -d sentiment`: tin mới được phân tích và `sentiment_hourly` có dòng mới.

### 3. Dừng một worker giữa lúc search (C)

1. Tạo search run có ít nhất 50 candidate; chờ `GET /api/search-runs/{id}/stats` báo có job đang chạy.
2. `docker ps` để lấy tên container worker, rồi `docker kill` một container đang chạy job (giả lập worker chết đột ngột).
3. Kết quả mong đợi: trong khoảng `BACKTEST_JOB_TIMEOUT_SECONDS` cộng một nhịp kiểm tra, job bị bỏ dở được chạy lại trên worker còn lại; bảng điều khiển hiện số worker giảm.
4. `docker compose up -d --scale worker=2` để đưa worker trở lại; chờ search run kết thúc.
5. Kết quả mong đợi: `candidates_tested` bằng số `experiment_id` khác nhau của run; không có `experiment_id` trùng; với mọi experiment, số dòng `trades` bằng `num_trades`; leaderboard không có dòng lặp; job lỗi (nếu có) hiện trong bảng job lỗi kèm số lần thử.
6. Làm lại với `docker compose stop` một worker: worker chạy xong job đang dở rồi mới tắt, không có job nào phải chạy lại.

## Ước lượng giờ và thứ tự cắt nếu trễ

| Hạng mục | Vai | Giờ | Cắt được |
|---|---|---|---|
| Backoff, bù nến, nến trùng và sai thứ tự, health | A | 6 | Không |
| Frontend tự nối lại `/ws` và nạp đoạn thiếu | A | 2 | Không |
| Đo độ trễ đến chart | A | 1 | Không |
| Highlight trade trên chart | A | 2,5 | Có, mục 2 |
| Mở rộng `StrategyContext`, `inputs.py`, SentimentStrategy | B | 4 | Không |
| Test chống look-ahead và sửa strategy lỗi | B | 4 | Không |
| Diễn tập MACD và bảng bằng chứng | B | 2 | Không |
| Bảng generator, Domain-guided | C | 4 | Không |
| Retry, recovery, idempotency | C | 4 | Không |
| Số liệu quan sát và bảng điều khiển | C | 4 | Không |
| Genetic generator | C | 5 | Có, mục 1 |
| Bảng `sentiment_hourly` lưu sẵn và cập nhật theo worker | D | 3 | Có, mục 3 |
| Benchmark 1, 2, 4 worker | D | 4 | Không |
| Tài liệu kiến trúc bản đầu | D | 3,5 | Không |
| ADR nháp, diễn tập lỗi, bước 9 và 10 | Cả nhóm | 4 | Không |

Cắt từ trên xuống, dừng khi đủ thời gian:

1. Genetic generator (tiết kiệm khoảng 5 giờ của C).
2. Highlight trade trên chart (tiết kiệm khoảng 2,5 giờ của A).
3. Chuỗi sentiment chi tiết: bỏ bảng `sentiment_hourly` và việc cập nhật theo worker; hàm đọc chuỗi tính trung bình đơn giản theo giờ bằng một truy vấn gom nhóm trực tiếp trên `news_items` và `news_sentiments`. Hàm đọc giữ nguyên chữ ký nên B không phải sửa gì (tiết kiệm khoảng 2 giờ của D).

Không cắt: Domain-guided generator, reconnect và bù nến, diễn tập MACD, benchmark worker. Các mục này trả lời trực tiếp câu hỏi vấn đáp.

## Buổi ghép cuối phase (28/12, khoảng 2 giờ)

- [ ] Chạy ba diễn tập lỗi và bước 1 đến 10 của kịch bản demo liền một mạch trên máy demo, không refresh trang.
- [ ] Đối chiếu sáu mốc kiểm tra của bản tổng quát: MACD, đổi generator, rút mạng, tắt sentiment, bước 9 và 10, bảng benchmark.
- [ ] Gắn tag git `phase-3` trên `main`; xác nhận nhánh `demo/macd` đã được đẩy lên GitHub.

## Verification

Chạy từ thư mục gốc của repo, sau `docker compose up -d --build --scale worker=2` và `docker compose --profile sentiment up -d sentiment`:

```bash
docker compose exec api alembic heads
docker compose exec api pytest
docker compose exec api pytest tests/strategy/test_no_lookahead.py tests/strategy/test_sentiment_strategy.py tests/search/test_retry_idempotency.py -v
docker compose exec api ruff check .
docker compose exec api pyright
cd frontend && npm run build && cd ..
docker compose exec api python -m app.news.sentiment_series --rebuild --coin BTC
curl "http://localhost:8000/api/news/sentiment-series?coin=BTC&start_time=1797465600000&end_time=1798329600000"
curl http://localhost:8000/api/strategies
curl http://localhost:8000/api/generators
curl http://localhost:8000/api/health
curl "http://localhost:8000/api/search-runs/<run_id>/stats"
curl "http://localhost:8000/api/search-runs/<run_id>/failed-jobs"
docker compose exec postgres psql -U postgres -d cryptoinsight -c "select open_time, next_open from (select open_time, lead(open_time) over (order by open_time) as next_open from candles where symbol='BTCUSDT' and timeframe='1m') t where next_open - open_time <> 60000"
docker compose exec postgres psql -U postgres -d cryptoinsight -c "select e.experiment_id, (e.metrics->>'num_trades')::int as expected, count(t.*) as stored from experiments e left join trades t on t.experiment_id = e.experiment_id where e.status='completed' group by e.experiment_id, expected having count(t.*) <> (e.metrics->>'num_trades')::int"
docker compose exec api python -m app.search.benchmark --run --candidates benchmark/candidates.json
git diff --stat main...demo/macd
```

Truy vấn tìm khoảng hở chạy được cho từng khung bằng cách đổi `timeframe` và độ dài khung tính bằng mili giây; truy vấn so số trade giả định bảng `trades` của phase 2 có cột `experiment_id` và `metrics` có `num_trades`, sửa lại theo tên thật nếu khác.

Phase đạt khi:

- `alembic heads` in đúng một head; `pytest`, `ruff`, `pyright`, build frontend qua trên máy và trên CI.
- `test_no_lookahead.py` chạy cho mọi strategy trong registry và qua.
- Truy vấn tìm khoảng hở trả rỗng cho khoảng thời gian của diễn tập lỗi số 1.
- `git diff --stat main...demo/macd` chỉ liệt kê `macd.py`, `strategies/__init__.py` (một dòng thêm) và `test_macd.py`.
- Pull request Domain-guided không có file nào trong `backend/app/backtest/`, evaluator hay ranking; search run tạo với `domain_guided` chạy hết và có leaderboard.
- Truy vấn so số trade trả rỗng sau diễn tập lỗi số 3.
- `GET /api/search-runs/{id}/stats` trả đủ trạng thái vòng lặp, số candidate, thời gian backtest, số job lỗi, strategy đứng đầu.
- `docs/measurements.md` có bảng 1, 2, 4 worker, mỗi ô là trung vị của 3 lần đo, kèm điều kiện máy.
- Bước 9 và 10 chạy được và leaderboard có tổ hợp chứa `news_sentiment`.
- Ba diễn tập lỗi đạt kết quả mong đợi và được ghi vào `docs/scenario-evidence.md`.

## Rủi ro

| Rủi ro | Cách xử lý |
|---|---|
| Phase 2 trễ, phase 3 bắt đầu muộn | Cắt theo thứ tự ở trên; bốn mục "Không cắt" làm trước mọi thứ khác |
| Hai ngày cuối tuần (26, 27/12) khó gặp nhau | Điểm giao nhau đặt vào tối 26/12 và tối 27/12; ghép qua pull request, không cần ngồi cùng nhau |
| Tin lịch sử quá ít để SentimentStrategy có tín hiệu | Dùng dataset `15m` từ 17/12; nếu ngưỡng 0,5 không cho trade nào, hạ khoảng ngưỡng trong `StrategyMeta`; nói rõ với giảng viên đây là bài toán kiến trúc, không phải lãi lỗ |
| Support/Resistance hoặc strategy khác thất bại test look-ahead | Sửa ngay 25–26/12 vì kết quả leaderboard của phase 2 có thể sai; chạy lại search sau khi sửa |
| RQ không tự xử lý job của worker bị `kill` như mong đợi | Thử nghiệm 25/12 sáng quyết định cách làm; `recovery.py` là phương án tự đẩy lại khi RQ không làm |
| Thời gian chờ phát hiện worker chết dài, diễn tập bị chậm | `BACKTEST_JOB_TIMEOUT_SECONDS` đặt 60 giây trên máy demo |
| Job id không đổi khi tin mới được thu thập cho cùng khoảng, kết quả cũ của `news_sentiment` bị giữ lại | Chạy bước 10 trên dataset có `end_time` đã qua và đã đủ tin; ghi vào đề xuất sửa hợp đồng |
| Benchmark bị nhiễu do máy đang làm việc khác | Đo 3 lần lấy trung vị, tắt service `sentiment`, ghi rõ điều kiện; không so sánh số giữa hai máy khác nhau |
| Bù nến gửi hàng trăm `CandleClosed` sau khi mất mạng lâu | Giới hạn `MARKET_GAP_FILL_MAX_CANDLES`; frontend vẫn nạp lại bằng REST khi nối lại |
| Highlight trade cần sửa bảng trade của B | A sửa sau khi B đồng ý, trong cùng pull request có B xem |

## Đề xuất sửa hợp đồng

Phase 3 không tự sửa phase 0; các mục dưới đây cần cả nhóm duyệt trưa 25/12 rồi gắn tag hợp đồng tiếp theo:

- `StrategyMeta` thêm `required_inputs` (danh sách tên đầu vào, mặc định rỗng). `StrategyContext` thêm `inputs` (bảng theo tên đầu vào, mặc định rỗng). Đầu vào `sentiment` có cột thời điểm kết thúc khung giờ, `avg_score`, `news_count`.
- Thêm hàm đổi `timeframe` sang mili giây vào `contracts/market.py` nếu phase 1 và 2 chưa có, vì cả ingest, gap filler và SentimentStrategy cần thời điểm đóng của nến.
- `SearchRun` thêm `generator_config`; `generator` là tên đăng ký trong bảng generator.
- `ExperimentResult` thêm `inputs_version` có thể null (ví dụ `model_version` của sentiment và số tin trong khoảng) để truy được kết quả của `news_sentiment` dùng dữ liệu tin nào, trả lời câu 6 và 8 của mục 40.
- API thêm `GET /api/search-runs/{id}/stats`, `GET /api/search-runs/{id}/failed-jobs`, `GET /api/generators`, `GET /api/news/sentiment-series`; `POST /api/search-runs` nhận `generator`, `generator_config`; `GET /api/health` có mục `market`.

## Câu hỏi còn mở

- Đã chốt: không đưa `inputs_version` vào cách tính `job_id`, chỉ lưu để truy vết. `news_sentiment` chỉ chạy trên dataset có `end_time` đã qua, khi tin của khoảng đó đã thu thập xong. Đây là hạn chế đã biết, ghi vào tài liệu kiến trúc.
- Kịch bản demo của phase 4 nên chạy bước 3 trên cùng dataset `15m` từ 17/12 với bước 10 để hai lần search so sánh được với nhau, hay giữ dataset `1h` từ 01/09?
