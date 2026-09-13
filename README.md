# Mini Blockchain

Hệ thống blockchain đơn giản được xây dựng bằng Python, mô phỏng mạng lưới phi tập trung với cơ chế đồng thuận bỏ phiếu (Voting-based Consensus). Dự án phục vụ mục đích học tập và minh họa các khái niệm cốt lõi của công nghệ blockchain.

## Tính năng chính

- **Ví điện tử (Wallet)** — Tạo cặp khóa RSA 2048-bit, ký và xác minh giao dịch bằng chữ ký số
- **Giao dịch (Transaction)** — Tạo, ký, phát sóng và xác minh giao dịch giữa các ví
- **Khối (Block)** — Đóng gói giao dịch, liên kết chuỗi bằng SHA-256 hash
- **Đồng thuận bỏ phiếu** — Yêu cầu ≥ 2/3 node đồng ý trước khi thêm block vào chain
- **Mạng P2P** — Nhiều node Flask giao tiếp qua HTTP, tự động phát sóng giao dịch và block
- **Xoay vòng Leader** — Node đề xuất block luân phiên sau mỗi block được chấp nhận
- **Dashboard Web** — Giao diện trực quan theo dõi chain, giao dịch, bỏ phiếu và trạng thái mạng

## Cấu trúc dự án

```
mini-blockchain/
├── core/                   # Lõi blockchain
│   ├── wallet.py           # Ví: tạo khóa RSA, ký, xác minh chữ ký
│   ├── transaction.py      # Giao dịch: tạo, ký, xác minh
│   ├── block.py            # Block: hash SHA-256, bỏ phiếu, finalize
│   └── blockchain.py       # Chain: genesis block, thêm block, validate
├── consensus/
│   └── voting.py           # Quản lý vòng bỏ phiếu, đếm phiếu 2/3
├── network/
│   ├── node.py             # Node: xử lý giao dịch, đề xuất block, bỏ phiếu
│   └── server.py           # Flask server: REST API cho mỗi node
├── simulation/
│   └── run_network.py      # Khởi chạy mạng nhiều node tự động
├── ui/
│   └── templates/
│       └── dashboard.html  # Giao diện web dashboard
├── tests/
│   └── test_blockchain.py  # Test suite
├── screenshots/            # Ảnh chụp màn hình demo
├── requirements.txt        # Thư viện Python cần thiết
└── README.md
```

## Yêu cầu

- Python 3.10+
- pip

## Cài đặt & Chạy

### 1. Clone repo

```bash
git clone https://github.com/gloryy2k/mini-blackchain.git
cd mini-blackchain
```

### 2. Cài thư viện

```bash
pip install -r requirements.txt
```

Thư viện sử dụng:
| Thư viện | Phiên bản | Mục đích |
|---|---|---|
| Flask | 3.1.1 | Web server cho mỗi node |
| cryptography | 44.0.0 | Mã hóa RSA, chữ ký số |
| requests | 2.32.3 | Giao tiếp HTTP giữa các node |

### 3. Chạy mạng (4 node tự động)

```bash
python simulation/run_network.py
```

Kết quả:
```
============================================================
  Mini Blockchain Network - Starting 4 nodes
============================================================

  [+] Node node_5001 started on port 5001
  [+] Node node_5002 started on port 5002
  [+] Node node_5003 started on port 5003
  [+] Node node_5004 started on port 5004

  Network is running!
  Dashboard: http://localhost:5001
  Nodes: http://localhost:5001, ..., http://localhost:5004
============================================================
```

Mở trình duyệt tại `http://localhost:5001` để xem Dashboard.

### 4. Chạy từng node riêng lẻ (tùy chọn)

```bash
# Terminal 1
python network/server.py --node-id node_5001 --port 5001 --peers 5002 5003

# Terminal 2
python network/server.py --node-id node_5002 --port 5002 --peers 5001 5003

# Terminal 3
python network/server.py --node-id node_5003 --port 5003 --peers 5001 5002
```

### 5. Chạy test

```bash
python tests/test_blockchain.py
```

## API Endpoints

Mỗi node cung cấp các API sau (thay `PORT` bằng port của node, ví dụ `5001`):

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| GET | `/` | Dashboard web |
| GET | `/api/status` | Trạng thái node (leader, chain length, peers) |
| GET | `/api/chain` | Toàn bộ blockchain |
| GET | `/api/balance/<address>` | Số dư của một địa chỉ |
| GET | `/api/wallet` | Thông tin ví của node |
| GET | `/api/voting` | Trạng thái bỏ phiếu hiện tại |
| GET | `/api/peers` | Danh sách peers |
| POST | `/api/transaction/create` | Tạo giao dịch mới |
| POST | `/api/block/mine` | Đề xuất block mới (chỉ leader) |

### Ví dụ sử dụng API

**Tạo giao dịch:**
```bash
curl -X POST http://localhost:5001/api/transaction/create \
  -H "Content-Type: application/json" \
  -d '{"receiver": "dia_chi_nguoi_nhan", "amount": 10.5}'
```

**Đề xuất block (node phải là leader):**
```bash
curl -X POST http://localhost:5001/api/block/mine
```

**Xem blockchain:**
```bash
curl http://localhost:5001/api/chain
```

## Cách hoạt động

### Luồng tạo block

```
1. User gửi giao dịch → Node leader nhận và phát sóng cho tất cả peers
2. Leader đóng gói giao dịch pending → Tạo block mới
3. Leader đề xuất block → Phát sóng cho các node khác
4. Mỗi node xác minh block → Bỏ phiếu APPROVE hoặc REJECT
5. Nếu ≥ 2/3 node APPROVE → Block được finalize và thêm vào chain
6. Leader xoay vòng sang node tiếp theo
```

### Cơ chế đồng thuận

- Sử dụng mô hình **Byzantine Fault Tolerance (BFT) đơn giản**
- Yêu cầu tối thiểu `⌈2n/3⌉` phiếu đồng ý (n = tổng số node)
- Ví dụ: 4 node → cần 3 phiếu đồng ý

### Bảo mật giao dịch

- Mỗi ví tạo cặp khóa RSA 2048-bit
- Giao dịch được ký bằng PSS padding + SHA-256
- Node xác minh chữ ký trước khi chấp nhận giao dịch

## Screenshots

| Header & Network | Consensus Flow |
|:---:|:---:|
| ![Header](screenshots/01_header_network_topology.jpg) | ![Consensus](screenshots/02_consensus_flow_voting.jpg) |

| Block Structure | Core Components |
|:---:|:---:|
| ![Blocks](screenshots/03_block_chain_structure.jpg) | ![Components](screenshots/04_core_components_techstack.jpg) |

| Project Structure & API |
|:---:|
| ![Structure](screenshots/05_project_structure_api.jpg) |

## Tech Stack

- **Ngôn ngữ:** Python 3
- **Web Framework:** Flask
- **Mã hóa:** cryptography (RSA-2048, SHA-256, PSS)
- **Giao tiếp mạng:** requests (HTTP)
- **Frontend:** HTML/CSS/JavaScript (vanilla)

## Giấy phép

Dự án phục vụ mục đích học tập. Tự do sử dụng và chỉnh sửa.
