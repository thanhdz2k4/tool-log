Docker Log Viewer Tool

## Overview
Docker Log Viewer Tool là một web tool nhỏ (chạy local) giúp bạn:
- Kết nối SSH tới server remote
- Xem danh sách Docker containers đang chạy (`docker ps`)
- Xem logs theo container (`docker logs --tail N ...`)
- Stream logs real-time (`docker logs -f ...`) qua WebSocket

Mục tiêu: thay thế workflow dùng PuTTY/SSH thủ công, cung cấp UI đẹp và dễ thao tác khi cần xem logs nhanh.

## Tech stack
- Backend: Python + FastAPI
- SSH: `paramiko`
- Real-time: FastAPI WebSocket
- Frontend: HTML/CSS/JS (Jinja2 template, single page)
- Container hóa: Docker + Docker Compose (tuỳ chọn)

## Project structure
```
Log Tool/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app + WebSocket
│   ├── ssh_manager.py       # SSH connection via paramiko
│   └── templates/
│       └── index.html       # Frontend UI (single page)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── bat_run.bat
├── bat_build.bat
├── docs.md                  # Requirements (ghi chú)
└── documentation.md         # Tài liệu sử dụng
```

## Cài đặt & chạy (Windows - khuyến nghị)
Yêu cầu:
- Python 3.11+
- Có thể truy cập SSH tới server cần xem log

Chạy:
1. Mở PowerShell tại thư mục dự án
2. Chạy: `bat_run.bat`
3. Mở trình duyệt: `http://localhost:8501`

`bat_run.bat` sẽ tự tạo virtualenv `.venv`, cài dependencies, và chạy `uvicorn` (có `--reload`).

## Chạy bằng Docker / Docker Compose
Yêu cầu:
- Docker Desktop

Chạy:
1. (Tuỳ chọn) copy `.env.example` → `.env` và chỉnh biến
2. Chạy: `bat_build.bat`
3. Mở trình duyệt: `http://localhost:8501`

Hoặc dùng lệnh trực tiếp:
```bash
docker compose build
docker compose up -d
```

## Hướng dẫn sử dụng
1. Vào trang `/` và nhập:
   - Host/IP
   - SSH port (mặc định 22)
   - Username
   - Password
   - (Tuỳ chọn) bật/tắt **Use sudo**
2. Bấm **Connect**
3. Bấm **Refresh** để lấy danh sách containers
4. Bấm **View** ở container cần xem log
5. Chỉnh **Tail** (số dòng cuối) nếu cần, bấm **Load logs**
6. Bật **Follow (-f)** để stream real-time; bấm **Stop** để dừng stream
7. Dùng ô **Search logs...** (hoặc `Ctrl+F`) để tìm kiếm trong log (có `Prev/Next`, `Aa` case sensitive)
8. Bấm **Disconnect** khi xong

Gợi ý hiển thị:
- Dòng log có chứa `error|fatal|exception|traceback|panic` sẽ được tô màu đỏ.
- Dòng log có chứa `warn|warning|deprecated` sẽ được tô màu vàng.

### Use sudo hoạt động như thế nào?
Khi bật **Use sudo**, backend sẽ chạy các lệnh docker qua:
```
sudo -S -p '' docker ...
```
và gửi password vào stdin.

Nếu user SSH đã có quyền chạy docker không cần sudo (ví dụ thuộc group `docker` hoặc login bằng `root`) thì có thể tắt Use sudo.

## Cấu hình (.env)
Bạn có thể cấu hình một số giá trị mặc định bằng biến môi trường:
- `APP_PORT` (mặc định `8501`): port chạy web
- `DEFAULT_TAIL_LINES` (mặc định `200`): số dòng tail mặc định
- `DEFAULT_USE_SUDO` (mặc định `true`): bật/tắt Use sudo mặc định trên UI
- `DEFAULT_SSH_HOST` (tuỳ chọn): prefill Host/IP trên UI
- `DEFAULT_SSH_PORT` (mặc định `22`): prefill SSH port trên UI
- `DEFAULT_SSH_USERNAME` (tuỳ chọn): prefill Username trên UI

Ví dụ `.env`:
```
APP_PORT=8501
DEFAULT_TAIL_LINES=300
DEFAULT_USE_SUDO=true
DEFAULT_SSH_HOST=192.168.10.7
DEFAULT_SSH_USERNAME=aiserver3
```

## API endpoints (tóm tắt)
- `GET /`: UI
- `POST /api/connect`: tạo session + kết nối SSH
- `POST /api/disconnect`: ngắt session
- `GET /api/containers`: `docker ps`
- `GET /api/logs/{container_id}`: `docker logs --tail N ...`
- `WS /ws/logs/{container_id}`: `docker logs --tail N -f ...`

## Security notes
- Password SSH được gửi từ browser tới backend và chỉ lưu trong RAM (cho mục đích SSH/sudo). Khi app restart hoặc bạn bấm **Disconnect**, session sẽ bị mất.
- Không nên expose tool ra internet. Chỉ chạy local hoặc trong mạng nội bộ tin cậy.

## Troubleshooting
### Không connect được SSH
- Kiểm tra IP/hostname, port 22, firewall/VPN
- Kiểm tra đúng username/password
- Thử SSH bằng terminal trước để chắc chắn login được

### Lỗi permission khi chạy docker
Các lỗi thường gặp:
- `permission denied while trying to connect to the Docker daemon socket`
  - Bật **Use sudo**, hoặc thêm user vào group `docker` (trên server), hoặc dùng user có quyền.
- `sudo: a password is required`
  - User SSH không có quyền sudo, hoặc sudo yêu cầu TTY/prompt khác.
  - Thử login bằng user có sudo hoặc root, hoặc cấu hình sudoers phù hợp.

### Stream logs không chạy / bị đứng
- Tắt **Follow** rồi bật lại
- Bấm **Load logs** để lấy lại phần tail mới nhất
- Kiểm tra server có output logs (thử `docker logs -f <id>` trực tiếp qua SSH)

## Verification plan (manual)
1. Chạy `bat_run.bat`
2. Mở `http://localhost:8501`
3. Connect SSH tới server
4. Refresh containers → chọn container → Load logs → bật Follow → xem logs cập nhật
