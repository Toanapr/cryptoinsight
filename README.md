# Crypto Strategy Lab

Đồ án cuối kỳ: hệ thống chạy backtest, tự tìm kiếm strategy giao dịch crypto và theo dõi sentiment tin tức. Kiến trúc và lý do chọn công nghệ xem ở [docs/architecture-overview.md](docs/architecture-overview.md).

Toàn bộ backend chạy bằng Docker Compose với năm service:

| Service | Vai trò | Cổng trên máy |
|---|---|---|
| `postgres` | PostgreSQL 17, nguồn dữ liệu chính | 5432 |
| `redis` | Hàng đợi job (RQ) và pub/sub | 6379 |
| `api` | FastAPI: REST, WebSocket `/ws`, tự nạp lại khi sửa code | 8000 |
| `worker` | RQ worker nghe hàng đợi `backtest`, tăng số bản được | không mở |
| `sentiment` | Thu thập tin và chạy model sentiment; nằm trong profile riêng nên mặc định không khởi động | không mở |

Frontend (Vite, cổng 5173) chạy trực tiếp trên máy, không nằm trong Compose.

## Cài đặt

Cần có:

- Git
- Docker Desktop (hoặc một Docker engine tương đương có `docker compose`)
- Node.js bản LTS (từ 22.22 trở lên)
- [`uv`](https://docs.astral.sh/uv/getting-started/installation/) để chạy test, lint, type check ngoài container. `uv` tự tải Python 3.12 nếu máy chưa có.

### Lưu ý cho máy Windows

1. Bật WSL2 và cài một bản Ubuntu: `wsl --install` trong PowerShell quyền Administrator, rồi khởi động lại máy.
2. Trong Docker Desktop, bật **Settings > Resources > WSL integration** cho bản Ubuntu đó.
3. Mở terminal Ubuntu và **clone repo vào trong WSL** (ví dụ `~/projects`), không đặt ở `C:\` hay `/mnt/c/...`. Nếu đặt trên ổ Windows, Docker đọc file rất chậm và `api` không tự nạp lại khi sửa code.
4. Cài Node và `uv` bên trong WSL, chạy mọi lệnh dưới đây trong terminal WSL. VS Code mở repo bằng extension **WSL** (`code .` từ terminal WSL).

### Clone và cấu hình

```bash
git clone <url-của-repo> cryptoinsight
cd cryptoinsight
cp .env.example .env   # không bắt buộc: thiếu .env thì Compose dùng giá trị mặc định
```

Mọi biến môi trường được mô tả trong [.env.example](.env.example).

## Chạy hệ thống

```bash
docker compose up -d --build
curl http://localhost:8000/api/health
# {"status":"ok","postgres":true,"redis":true,"workers":1}
```

`status` là `ok` khi PostgreSQL, Redis đều kết nối được và có ít nhất một worker; ngược lại là `degraded`. Tài liệu API tự sinh ở http://localhost:8000/docs.

Các lệnh hay dùng:

```bash
docker compose up -d --scale worker=3          # chạy 3 worker; /api/health báo "workers": 3
docker compose logs -f api worker              # xem log
docker compose --profile sentiment up -d --build   # thêm service sentiment (image nặng, build lâu)
docker compose down                            # dừng tất cả; thêm -v để xóa luôn dữ liệu PostgreSQL
```

Thư mục `backend/` được mount vào container, nên sửa code thì `api` tự nạp lại. Worker không theo dõi thay đổi file: sau khi sửa code mà worker dùng, chạy `docker compose restart worker` để chắc chắn worker chạy code mới.

Image `sentiment` cài `torch` bản CPU. Model tải về lần đầu được lưu trong volume `sentiment-models`, nên build lại image không phải tải lại model.

### Frontend

```bash
cd frontend
npm install
npm run dev     # http://localhost:5173, proxy /api và /ws sang cổng 8000
```

## Phát triển backend

Chạy trong container (không cần cài gì thêm):

```bash
docker compose exec api pytest
docker compose exec api ruff check .
docker compose exec api pyright
```

Hoặc chạy trên máy bằng `uv`, trong khi `postgres` và `redis` của Compose vẫn đang chạy (app mặc định kết nối `localhost:5432` và `localhost:6379`):

```bash
cd backend
uv sync                  # tạo .venv với Python 3.12, gồm cả nhóm dev (pytest, ruff, pyright)
uv run pytest
uv run ruff check .
uv run pyright
```

Test của `/api/health` dùng PostgreSQL và Redis thật, nên phải có hai service này đang chạy.

Thêm dependency: `uv add <gói>` (hoặc `uv add --group sentiment <gói>` cho service sentiment), rồi commit cả `pyproject.toml` lẫn `uv.lock`. Chỉ sửa `pyproject.toml` qua pull request nhỏ để tránh xung đột.

### Migration database

Engine, session và `Base` của SQLAlchemy nằm trong `backend/app/db.py`; Alembic đọc URL database từ cùng cấu hình (`DATABASE_URL`).

```bash
docker compose exec api alembic revision --autogenerate -m "create candles table"
docker compose exec api alembic upgrade head
```

Chuỗi migration là tuyến tính: báo nhóm và cập nhật `main` trước khi tạo migration mới. Model mới phải được import trong `backend/migrations/env.py` thì `--autogenerate` mới thấy bảng.

## CI

GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) chạy trên mỗi pull request và mỗi lần push vào `main`:

- Backend: `ruff`, `pyright`, `pytest`, với PostgreSQL và Redis chạy dưới dạng service container.
- Frontend: `npm ci` và `npm run build` trong `frontend/`.

## Cấu trúc thư mục

```text
backend/
  app/
    api/            REST và WebSocket
    contracts/      Kiểu dữ liệu chung (Pydantic)
    market_data/    Nến từ sàn
    strategy/       Strategy, combiner
    backtest/       Mô phỏng giao dịch
    search/         Sinh candidate, job queue
    events/         Event bus trên Redis
    news/           Thu thập tin và sentiment
    config.py       Cấu hình từ biến môi trường
    db.py           SQLAlchemy engine, session, Base
    main.py         Ứng dụng FastAPI
    worker.py       RQ worker
  migrations/       Alembic
  tests/
frontend/           React + TypeScript + Vite
docs/               Tài liệu kiến trúc
plans/              Kế hoạch theo phase
```
