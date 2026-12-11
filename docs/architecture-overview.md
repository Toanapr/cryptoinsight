# Tổng quan kiến trúc – Crypto Strategy Lab

Tài liệu này mô tả kiến trúc và công nghệ dự kiến ở mức tổng quát. Hệ thống chưa có code; nội dung sẽ được cập nhật khi triển khai. Version cụ thể của từng công nghệ được chốt khi dựng repo và ghi vào lockfile.

## Hướng tiếp cận

Modular monolith chạy thành ba loại tiến trình, giao tiếp qua queue và event. Hệ thống được xây cho quy mô hiện tại (khoảng 100 người dùng, 1 cặp BTCUSDT, 1 server và 1 database); các phiên bản lớn hơn chỉ nằm trong bảng tiến hóa.

## Sơ đồ tổng thể

```mermaid
flowchart TB
    subgraph Client
        FE["Frontend<br/>React + TypeScript + Vite<br/>lightweight-charts"]
    end

    subgraph Server["Docker Compose"]
        ING["api: market ingest<br/>một kết nối Binance,<br/>chuẩn hóa và lưu nến"]
        API["api: gateway<br/>FastAPI + Uvicorn<br/>REST và WebSocket"]
        W["worker x N<br/>RQ + pandas/numpy<br/>backtest và evaluate"]
        S["sentiment<br/>RQ + transformers (FinBERT)<br/>thu thập tin và gắn sentiment"]
        R[("redis<br/>job queue và pub/sub")]
        P[("postgres<br/>candles, experiments,<br/>trades, news")]
    end

    BN[("Binance<br/>REST + WebSocket")]
    RSS[("Nguồn tin RSS")]

    FE <-->|"REST + WebSocket"| API
    BN --> ING
    ING -->|"phát nến"| R
    ING --- P
    API -->|"đẩy job"| R
    R -->|"lấy job"| W
    W -->|"phát event"| R
    R -->|"event"| API
    RSS --> S
    S -->|"phát event"| R
    API --- P
    W --- P
    S --- P
```

## Các tiến trình

| Tiến trình | Loại tải | Lý do tách |
|---|---|---|
| `api`: market ingest và gateway | I/O | Giữ độ trễ realtime thấp, không bị tính toán chặn |
| `worker`: backtest worker | CPU | Tăng số bản để tăng thông lượng; lỗi một worker không ảnh hưởng chart |
| `sentiment`: news và sentiment worker | ML | Dependency nặng; lỗi hoặc đổi model không ảnh hưởng phần còn lại |

Trong service `api` có hai phần tách rời về logic. Market ingest giữ kết nối Binance duy nhất và đẩy nến vào kênh pub/sub. Gateway chỉ nghe kênh đó rồi phát cho frontend, không biết dữ liệu đến từ đâu. Hiện hai phần chạy chung một tiến trình; khi cần nhiều gateway thì tách ingest thành tiến trình riêng mà không viết lại.

## Các module

| Module | Trách nhiệm | Điểm mở rộng |
|---|---|---|
| Market Data | Ingest: lấy nến lịch sử và realtime, chuẩn hóa thành `Candle`, lưu, đẩy vào pub/sub, reconnect và bù nến. Gateway: phát nến từ pub/sub cho frontend | `MarketDataProvider` (Binance, sau này OKX) |
| Strategy | Hợp đồng Strategy, registry, các strategy đơn, composite và combiner | Strategy mới đăng ký vào registry |
| Backtest | Nhận spec và dữ liệu, mô phỏng giao dịch, trả về danh sách trade | Mô hình giao dịch (phí, Stop Loss) |
| Evaluation | Tính metrics từ danh sách trade | Metric mới |
| Search | Sinh candidate, điều khiển vòng lặp, stop condition | `StrategyGenerator` (Random, Domain-guided, Genetic) |
| Ranking | Tính điểm tổng, giữ Top-K, phát `LeaderboardUpdated` | Công thức điểm |
| News | Thu thập, chuẩn hóa thành `NewsItem`, loại trùng | `NewsProvider` (RSS, API, crawler) |
| Sentiment | Gắn nhãn và điểm cho tin, lưu version model | `SentimentAnalyzer` |

Quy tắc phụ thuộc: strategy không gọi Binance, database hay giao diện; nó chỉ nhận context. Frontend không chứa logic giao dịch. Search không biết cách Backtester hoạt động, chỉ gửi candidate và nhận điểm.

## Các quyết định chính

| Quyết định | Vấn đề giải quyết | Đánh đổi |
|---|---|---|
| Một kết nối Binance dùng chung, gateway phát lại | Số kết nối không tăng theo số người dùng | Gateway là điểm lỗi đơn ở quy mô hiện tại |
| Ingest và gateway nối với nhau qua pub/sub | Chạy nhiều gateway mà không mở thêm kết nối Binance hay phát trùng dữ liệu | Thêm một bước trung gian trên đường đi của nến |
| Queue và worker cho backtest | Vòng search chạy lâu, cần pause, resume, retry, theo dõi tiến trình | Thêm Redis và kết quả đến bất đồng bộ |
| Strategy tự mô tả (tham số, nhóm, overlay) | Thêm strategy không phải sửa search, giao diện, database | Hợp đồng strategy phức tạp hơn |
| Version bằng hash của spec | Mỗi experiment truy ra đúng strategy và dataset đã dùng | Spec phải bất biến |
| Generator theo kiểu đề xuất và phản hồi | Genetic cần biết điểm của thế hệ trước | Interface rộng hơn mức Random cần |
| Leaderboard tính từ bảng experiment | Không có hai nguồn dữ liệu lệch nhau | Cần cache khi lượt đọc tăng mạnh |
| Trade lưu tách khỏi metrics của experiment; ở V1 lưu hết, từ V3 chỉ giữ trade của strategy trong Top-K | Mỗi backtest sinh khoảng 80 trade; lưu hết sẽ thành hàng triệu dòng mỗi ngày khi số backtest tăng | Từ V3, xem trade của experiment ngoài Top-K phải chạy lại backtest; làm được vì spec và dataset đã định danh bằng hash |

Mỗi quyết định sẽ có một ADR riêng khi triển khai.

## Công nghệ theo từng khối

### Frontend

| Công nghệ | Dùng để | Lý do chọn |
|---|---|---|
| React + TypeScript | Giao diện dashboard, leaderboard, news | Phổ biến, nhiều tài liệu; TypeScript bắt lỗi kiểu khi ghép với API |
| Vite | Chạy và đóng gói frontend | Cấu hình ít, nạp lại nhanh khi sửa code |
| `lightweight-charts` | Biểu đồ nến, volume, đường MA, marker Buy/Sell | Thư viện mã nguồn mở của TradingView, nhẹ, có sẵn các loại series cần dùng |
| WebSocket của trình duyệt | Nhận giá, tiến trình search, cập nhật leaderboard | Không cần thư viện thêm; frontend không phải gọi lặp lại để hỏi dữ liệu mới |

### Service `api`

| Công nghệ | Dùng để | Lý do chọn |
|---|---|---|
| FastAPI | REST API và WebSocket cho frontend | Hỗ trợ bất đồng bộ, tự sinh tài liệu OpenAPI để frontend dựa vào |
| Uvicorn | Chạy ứng dụng FastAPI | Server chuẩn cho FastAPI |
| Pydantic | Khai báo hợp đồng dữ liệu chung (`Candle`, `StrategySpec`, `Trade`...) | Kiểm tra dữ liệu lúc chạy, bù cho việc Python không ép kiểu |
| `websockets` và `httpx` | Kết nối Binance: luồng realtime và dữ liệu lịch sử | Thư viện bất đồng bộ, không chặn gateway |
| SQLAlchemy + Alembic | Truy cập PostgreSQL và quản lý thay đổi schema | Bốn người cùng sửa schema cần lịch sử migration rõ ràng |

Tiến trình này chỉ làm I/O. Mọi việc tốn CPU được đẩy sang worker.

### Service `worker`

| Công nghệ | Dùng để | Lý do chọn |
|---|---|---|
| RQ | Lấy job từ Redis, chạy, retry khi lỗi | Đơn giản nhất trong các thư viện worker của Python; đủ cho nhu cầu đồ án |
| pandas và numpy | Tính indicator và tín hiệu trên chuỗi nến | Tính trên cả cột dữ liệu, nhanh hơn nhiều so với vòng lặp thuần |

Strategy, composite, backtester, evaluator, generator là code Python thuần của nhóm, không phụ thuộc framework. Tăng thông lượng bằng `docker compose up --scale worker=4`.

### Service `sentiment`

| Công nghệ | Dùng để | Lý do chọn |
|---|---|---|
| `feedparser` | Đọc tin từ các nguồn RSS | RSS ổn định hơn crawl HTML, không vỡ khi website đổi giao diện |
| `transformers` + `torch` bản CPU | Chạy model sentiment | Dùng model có sẵn, không cần huấn luyện |
| FinBERT (`ProsusAI/finbert`) | Phân loại tích cực, trung lập, tiêu cực kèm điểm | Model được huấn luyện trên văn bản tài chính |

Service này có image riêng vì `torch` nặng vài GB. Người không làm phần sentiment có thể tắt nó khi phát triển.

### Lưu trữ và hạ tầng

| Công nghệ | Dùng để | Lý do chọn |
|---|---|---|
| PostgreSQL | Nguồn dữ liệu chính thức: candles, strategy spec, experiments, trades, news | Dữ liệu có quan hệ rõ, cần truy vấn xếp hạng và cần nhất quán để tái lập kết quả |
| Redis | Broker cho job queue; kênh pub/sub đưa event từ worker về gateway | Một component phục vụ cả hai nhu cầu; RQ dùng sẵn Redis |
| Docker Compose | Chạy toàn bộ hệ thống bằng một lệnh | Nhóm dùng cả macOS và Windows; mọi máy chạy cùng môi trường Linux |

Redis chưa được dùng làm cache. Leaderboard truy vấn thẳng PostgreSQL cho đến khi lượt đọc đủ lớn.

### Công cụ phát triển

| Công nghệ | Dùng để |
|---|---|
| `uv` | Quản lý dependency và lockfile cho Python |
| `pytest` | Test, đặc biệt cho strategy, backtester và test chống look-ahead |
| `ruff` | Kiểm tra và định dạng code Python |
| `pyright` | Kiểm tra kiểu tĩnh, phát hiện lệch hợp đồng giữa các module |
| Git + GitHub | Quản lý source và review |

## Lộ trình scale

Hệ thống được code ở mức V1. Các phiên bản sau là lộ trình trên giấy: chỉ thay đổi khi có dấu hiệu tương ứng. Các con số dưới đây là ước lượng và sẽ được thay bằng số đo thật khi hệ thống chạy.

### Ước lượng tải

- 100.000 backtest mỗi ngày, mỗi backtest 2 giây, là 200.000 giây CPU mỗi ngày, tức khoảng 2,3 CPU chạy liên tục. Cần 3–4 worker, chưa cần cụm máy lớn.
- Một lần search 100.000 candidate mất khoảng 56 giờ trên một worker và khoảng 7 giờ trên tám worker. Stop condition và generator tốt hơn có tác dụng lớn hơn thêm phần cứng.
- 50.000 người dùng, mỗi người 4 chart, là 200.000 subscription. Số luồng phía Binance chỉ bằng số cặp nhân số khung thời gian, nên nút thắt nằm ở khâu phát lại cho người dùng.
- 100.000 backtest mỗi ngày với khoảng 80 trade mỗi backtest là khoảng 8 triệu dòng trade mỗi ngày nếu lưu hết.
- 5.000 lượt đọc leaderboard mỗi giây đều đọc cùng một kết quả chỉ đổi khoảng 10 giây một lần.

### Các phiên bản

| Phiên bản | Quy mô | Triển khai |
|---|---|---|
| V1 (đang xây) | Khoảng 100 người dùng, 1 cặp tiền, 20 backtest mỗi giờ | Một máy, Docker Compose, một PostgreSQL, một Redis |
| V2 | Vài nghìn người dùng, vài cặp tiền, vài nghìn backtest mỗi ngày | Worker và sentiment chuyển sang máy riêng; reverse proxy trước `api` |
| V3 | 50.000 người dùng đồng thời, 5.000 lượt đọc leaderboard mỗi giây, 100.000 backtest mỗi ngày | Nhiều gateway sau Load Balancer; ingest là tiến trình riêng; cache; read replica; CDN cho file tĩnh |
| V4 | Như V3, thêm yêu cầu chạy tiếp khi một máy hoặc một vùng gặp sự cố | Mọi thành phần chạy nhiều bản ở nhiều vùng; database và Redis có bản dự phòng |

### Từng bước chuyển

| Bước | Dấu hiệu | Nút thắt | Thay đổi | Đánh đổi | Metric kiểm chứng |
|---|---|---|---|---|---|
| V1 → V2 | CPU máy vượt 80% khi search chạy; độ trễ API tăng trong lúc backtest; hàng đợi job dài dần | Worker, sentiment và `api` tranh CPU trên cùng một máy | Chuyển worker và sentiment sang máy riêng, tăng số worker; thêm reverse proxy; index và partition bảng candles theo thời gian | Nhiều máy hơn để vận hành; phải cấu hình mạng giữa các máy | p95 của API, độ dài hàng đợi, số backtest mỗi phút |
| V2 → V3 | Một gateway không giữ nổi số kết nối WebSocket; database trả cùng một Top-K hàng nghìn lần mỗi giây; bảng trade tăng hàng triệu dòng mỗi ngày | Khâu phát realtime, truy vấn đọc lặp lại, dung lượng lưu trade | Tách ingest thành tiến trình riêng, chạy nhiều gateway sau Load Balancer cùng nghe pub/sub; cache Top-K, cập nhật khi có `LeaderboardUpdated`; read replica cho truy vấn đọc; CDN cho file tĩnh; tăng giảm số worker theo độ dài hàng đợi; chỉ lưu trade của Top-K | Người dùng có thể thấy leaderboard cũ vài giây; read replica trễ so với bản chính; thêm component phải theo dõi | Số kết nối mỗi gateway, độ trễ từ Binance đến chart, tỉ lệ cache hit, số truy vấn database mỗi giây |
| V3 → V4 | Một máy chết làm cả hệ thống dừng; lỗi được phát hiện muộn | `api` ingest, Redis, PostgreSQL là điểm lỗi đơn | Chạy mọi thành phần ở nhiều vùng; PostgreSQL có bản dự phòng tự chuyển; Redis có bản sao; ingest có bản chờ sẵn; danh sách job lỗi, timeout và ngắt mạch khi gọi Binance và nguồn tin; giám sát và cảnh báo; backup định kỳ | Chi phí hạ tầng tăng gấp nhiều lần; phải xử lý trường hợp hai bản ingest cùng chạy | Tỉ lệ thời gian hoạt động, thời gian phục hồi sau sự cố, số job lỗi |

### Giảm chức năng khi có lỗi

- Sentiment worker lỗi: chart, backtest và search vẫn chạy; SentimentStrategy trả về HOLD.
- Worker lỗi: chart và leaderboard hiện tại vẫn xem được; job chờ trong hàng đợi đến khi worker trở lại.
- Binance mất kết nối: chart giữ dữ liệu đã có, ingest tự kết nối lại và bù nến thiếu.

### Mức độ nhất quán của dữ liệu

- Cần nhất quán mạnh: kết quả experiment, spec và version của strategy.
- Chấp nhận trễ vài giây: leaderboard hiển thị, sentiment của tin, tiến trình search.

## Component và công nghệ chưa dùng

### Dùng khi có điều kiện

| Component | Điều kiện để dùng |
|---|---|
| Reverse proxy (Nginx) | Khi triển khai thật: phục vụ file tĩnh và chuyển tiếp WebSocket |
| Cache cho leaderboard | Khi lượt đọc cao đến mức truy vấn database thành nút thắt |
| Load Balancer | Khi một server `api` quá tải và phải chạy nhiều bản |
| CDN | Khi có người dùng ở xa; chỉ cho file tĩnh, không cho giá realtime |
| TimescaleDB hoặc partition theo thời gian | Khi bảng candles lớn đến mức truy vấn theo khoảng thời gian chậm |
| Prometheus và Grafana | Khi endpoint trạng thái và log có cấu trúc không còn đủ để theo dõi |

### Không dùng

| Công nghệ | Lý do |
|---|---|
| Microservices | Ba tiến trình đã đủ tách tải và cô lập lỗi; tám service qua mạng tăng chi phí vận hành và debug với nhóm 4 người |
| Kafka hoặc RabbitMQ | Redis đã đủ cho lượng job và event của đồ án |
| Sharding | Dữ liệu ở mức vài chục GB; index và partition đơn giản hơn nhiều |
| API Gateway | Đồ án không có tài khoản người dùng, phân quyền hay rate limiting |
| Celery | Nhiều tính năng hơn mức cần, cấu hình nặng hơn RQ |
| NestJS hoặc Spring cho backend | Phần ML buộc phải có Python; một ngôn ngữ cho cả backend giúp cả nhóm đọc và sửa được code của nhau |

## Cấu trúc thư mục dự kiến

```text
cryptoinsight/
├── backend/
│   ├── app/
│   │   ├── contracts/      # kiểu dữ liệu và event dùng chung
│   │   ├── market_data/    # adapter, lưu candles, gateway
│   │   ├── strategy/       # contract, registry, các strategy, composite
│   │   ├── backtest/       # backtester, evaluator
│   │   ├── search/         # generator, vòng search, ranking
│   │   ├── news/           # provider, sentiment
│   │   └── api/            # REST và WebSocket
│   └── tests/
├── frontend/
├── docs/                   # tài liệu kiến trúc, ADR
├── plans/
└── docker-compose.yml
```

## Tài liệu liên quan

- [Kế hoạch tổng quát](../plans/261211-1549-crypto-strategy-lab/plan.md)
