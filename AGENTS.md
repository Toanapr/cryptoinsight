# AGENTS.md

Hướng dẫn cho AI agent (và người mới) làm việc trong repo này. Cách cài đặt và chạy chi tiết nằm ở [README.md](README.md); file này chỉ ghi những gì cần biết trước khi sửa code.

## Dự án

Crypto Strategy Lab là đồ án của nhóm 4 người: xem chart crypto realtime, chạy backtest, tự tìm strategy tốt và xếp hạng, kèm tin tức có sentiment. Kiến trúc là modular monolith chạy thành ba loại tiến trình (`api`, `worker`, `sentiment`), giao tiếp qua Redis (job queue và pub/sub), lưu ở PostgreSQL.

- Kiến trúc và lý do chọn công nghệ: [docs/architecture-overview.md](docs/architecture-overview.md)
- Kế hoạch theo phase: [plans/261211-1549-crypto-strategy-lab/plan.md](plans/261211-1549-crypto-strategy-lab/plan.md)
- Ai sở hữu phần nào: [plans/261211-1549-crypto-strategy-lab/team-ownership.md](plans/261211-1549-crypto-strategy-lab/team-ownership.md)

## Cấu trúc

```text
backend/
  app/
    contracts/     kiểu dữ liệu và event dùng chung (Pydantic)
    market_data/   MarketDataProvider (vai A)
    strategy/      Strategy, Combiner (vai B)
    backtest/      backtester, evaluator (vai B)
    search/        StrategyGenerator, JobQueue (vai C)
    events/        EventBus (vai C)
    news/          NewsProvider, SentimentAnalyzer (vai D)
    api/           REST và WebSocket: health.py (D), ws.py (C)
    main.py, config.py, db.py, worker.py
  migrations/      Alembic
  tests/
frontend/          Vite + React + TypeScript
tools/             công cụ độc lập, không thuộc backend
docker-compose.yml
```

## Lệnh

Chạy từ thư mục gốc của repo.

| Việc | Lệnh |
|---|---|
| Khởi động stack | `docker compose up -d --build` |
| Kiểm tra trạng thái | `curl http://localhost:8000/api/health` |
| Tăng số worker | `docker compose up -d --scale worker=3` |
| Bật service `sentiment` | `docker compose --profile sentiment up -d --build` |
| Test backend | `docker compose exec api pytest` |
| Lint và định dạng | `docker compose exec api ruff check .` và `ruff format --check .` |
| Kiểm tra kiểu | `docker compose exec api pyright` |
| Áp dụng migration | `docker compose exec api alembic upgrade head` |
| Tạo migration mới | `docker compose exec api alembic revision --autogenerate -m "<mô tả>"` |
| Build frontend (có kiểm tra kiểu) | `cd frontend && npm ci && npm run build` |
| Lint frontend | `cd frontend && npm run lint` |
| Sinh lại kiểu TypeScript từ API | `cd frontend && npm run gen:api` (backend phải đang chạy) |

Có thể chạy `pytest`, `ruff`, `pyright` trên máy bằng `cd backend && uv run <lệnh>`.

`pytest` cần PostgreSQL và Redis thật: nếu `postgres` và `redis` của Compose chưa chạy thì các test của `/api/health` sẽ lỗi. Đó là lỗi môi trường, không phải lỗi code; bật stack rồi chạy lại.

Trước khi báo xong việc, cả `pytest`, `ruff check`, `pyright` và build frontend phải qua. CI chạy đúng bốn bước này.

## Quy ước dữ liệu

Các quy ước này áp dụng cho mọi module; đừng tự đặt kiểu riêng khi đã có sẵn trong `app.contracts`.

- Thời gian là UTC, số nguyên mili giây (`TimestampMs`). Chỉ frontend đổi sang giờ địa phương.
- Cặp tiền viết liền, chữ hoa (`BTCUSDT`). Khung thời gian là một trong `1m`, `5m`, `15m`, `30m`, `1h`, `2h`, `4h`, `1d`. Tên sàn viết thường (`binance`).
- Tín hiệu là `BUY`, `SELL`, `HOLD`. Giá và khối lượng là `float`. `pnl_pct` và các metric là tỉ lệ (0,05 nghĩa là 5%).
- Tên trường JSON là `snake_case` ở backend, API và cả frontend; không đổi sang camelCase.
- Kiểu hợp đồng mới kế thừa `ContractModel` (từ chối trường lạ). Event mới kế thừa `Event` trong `app/contracts/events.py`.
- `spec_hash(spec)` là định danh của strategy. Hàm này không tự điền tham số mặc định: bên tạo spec phải điền đủ tham số trước khi hash. Luôn dùng `spec_hash`, không tự hash JSON.
- `Strategy.analyze` trả về `pandas.Series` các `Signal` có cùng index `open_time` với bảng nến.
- Kiểu TypeScript của API sinh từ OpenAPI vào `frontend/src/api/schema.d.ts`; không sửa tay file này. Chỉ message WebSocket được viết tay ở `frontend/src/api/ws-messages.ts`.

## Event và WebSocket

- Event dùng chung một vỏ `type`, `occurred_at`, `payload`, khai báo ở `app/contracts/events.py`. Kênh Redis lấy từ `event_channel(type)`, không ghi cứng chuỗi `events:...`.
- Chỉ tiến trình `api` gọi được `broadcast(channel, message_type, data)` trong `app/api/ws.py`. Worker và `sentiment` muốn đẩy dữ liệu xuống trình duyệt thì phát event qua `EventBus`; `api` nhận rồi `broadcast`.
- Client gửi `{"action": "subscribe" | "unsubscribe", "channel": "..."}`. Server luôn trả `{"channel", "type", "data"}`; `channel` có thể là `null` trong message lỗi.
- Tên kênh: `candles:{exchange}:{symbol}:{timeframe}`, `search:{run_id}`, `leaderboard:{exchange}:{symbol}:{timeframe}`, `news:{coin}`.

## Ranh giới giữa các module

- Strategy chỉ đọc `StrategyContext`; không gọi Binance, database, Redis hay giao diện.
- Search không gọi backtester; nó đẩy `BacktestJob` vào queue và nhận kết quả qua event.
- Frontend không chứa logic giao dịch.
- Tiến trình `api` chỉ làm I/O; việc tốn CPU đẩy sang worker.
- Interface giữa các module là `typing.Protocol` nằm trong module của người sở hữu.

## Quy tắc khi sửa

- Sửa bất cứ thứ gì trong `backend/app/contracts/` là đổi hợp đồng chung: phải báo cả nhóm trước, vì cả bốn lát cắt phụ thuộc vào nó.
- Chuỗi migration Alembic là tuyến tính. Trước khi tạo migration mới phải báo nhóm và cập nhật `main`.
- Thêm endpoint hoặc đổi kiểu trả về thì chạy lại `npm run gen:api` và commit `schema.d.ts`.
- Thêm dependency Python qua một pull request nhỏ sửa `backend/pyproject.toml` và `backend/uv.lock`; dependency nặng về ML chỉ vào nhóm `sentiment`.
- Màn hình frontend mới cắm vào `frontend/src/sections.tsx`.
- Viết hành vi thật, không mock hay dữ liệu giả để qua test. Test của `/api/health` dùng PostgreSQL và Redis thật.
- Không ghi mã plan, số phase hay mã review vào comment, tên test, tên migration hay commit.
- Không commit `.env`, token hay mật khẩu thật. Biến môi trường mới phải được ghi vào `.env.example`.
- Code, comment và chữ trên giao diện viết bằng tiếng Anh; tài liệu (`README.md`, `docs/`, `plans/`) viết bằng tiếng Việt.

## Git

- Nhánh `feat/<module>-<mô-tả>`, gộp vào `main` qua pull request có một người xem.
- Commit theo conventional commits, không nhắc đến AI.
- Không push thẳng vào `main`.

## Lưu ý môi trường

- Phiên bản: Python 3.12, Node từ 22.22 trở lên. TypeScript ghim ở 5.9 vì `openapi-typescript` chưa hỗ trợ bản mới hơn; không tự nâng.
- Cổng cố định: `api` 8000, frontend 5173, PostgreSQL 5432, Redis 6379. Vite dùng `strictPort` nên báo lỗi khi 5173 bận. Chỉ dừng tiến trình do chính mình khởi động; nếu cổng do tiến trình của người dùng hay project khác giữ thì không được tắt, hãy hỏi người dùng hoặc chạy tạm bằng `npx vite --port 5174`.
- Database mặc định: user `postgres`, database `cryptoinsight`; đổi qua `.env`.
- `GET /api/health` luôn trả HTTP 200; xem trường `status` (`ok` hoặc `degraded`) để biết tình trạng. `status` là `degraded` khi không có worker nào.
- Đặt repo ở đường dẫn không có dấu tiếng Việt. Trên macOS, đường dẫn có dấu làm `docker compose build` báo lỗi "additional privileges requested"; cách chữa tạm là chạy với `BUILDX_BAKE_ENTITLEMENTS_FS=0`.
- Trên Windows, clone repo trong WSL2, không đặt ở ổ `C:\`.
- Image `sentiment` nặng (có `torch`); chỉ bật khi làm phần sentiment.
