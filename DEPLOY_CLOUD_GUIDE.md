# 🚀 Hướng Dẫn Deploy Thành Trang Web Công Khai 24/7

Dự án **Threads TikTok Video Studio Pro** đã được tối ưu hóa toàn diện (tương thích Linux/Docker, hỗ trợ biến `PORT` động, `/health` check, tự động dọn dẹp file rác sau 6 giờ `AUTO_CLEANUP_HOURS=6`, và tách riêng cấu hình GitHub nhẹ gọn).

Bạn có thể chọn **1 trong 2 cách** dưới đây để đưa lên mạng cho tất cả mọi người truy cập bằng điện thoại/máy tính 24/7 (kể cả khi bạn tắt máy tính ở nhà):

---

## CÁCH 1: Deploy lên Railway.app (Nhanh nhất, không cần biết Linux)

Phù hợp nếu bạn muốn có ngay link web `https://ten-web.up.railway.app` (hoặc gắn tên miền riêng) trong 5 phút.

### Bước 1: Đưa mã nguồn lên GitHub
1. Tạo 1 tài khoản/repository trống trên [github.com](https://github.com/new) (đặt tên ví dụ `video-studio-web`, có thể chọn **Private** hoặc **Public**).
2. Mở Terminal/PowerShell tại thư mục `E:\VIDEO AI` (Git đã được khởi tạo sẵn cho bạn) và chạy 3 lệnh mà GitHub hiển thị, ví dụ:
   ```bash
   git branch -M main
   git remote add origin https://github.com/<TEN_USER_CUA_BAN>/video-studio-web.git
   git push -u origin main
   ```

### Bước 2: Kết nối GitHub với Railway
1. Đăng nhập [railway.app](https://railway.app) bằng tài khoản GitHub.
2. Bấm **New Project** -> **Deploy from GitHub repo** -> chọn repo `video-studio-web`.
3. Railway sẽ tự động đọc file `Dockerfile` và `railway.toml` để cài Python, FFmpeg, thư viện AI và chạy trang web (lần đầu build mất khoảng 3–5 phút).
4. Vào mục **Settings -> Networking -> Generate Domain** để nhận đường link web công khai (hoặc gắn tên miền riêng ở **Custom Domain**).
5. *(Quan trọng)* Ở **Settings -> Resources**, nên nâng giới hạn RAM lên tối thiểu **4GB RAM / 2-4 vCPU** (gói Hobby $5/tháng trở lên) để render video FFmpeg 60fps không bị thiếu RAM.

---

## CÁCH 2: Deploy lên Cloud VPS riêng (Khuyên dùng nếu nhiều người truy cập & tiết kiệm chi phí)

Phù hợp để chạy ổn định với chi phí cố định (khoảng 100k–150k/tháng ở Vietnix, TinoHost, Hetzner, Vultr, DigitalOcean - cấu hình đề xuất **4 vCPU, 4GB–8GB RAM, 50GB SSD, Ubuntu 22.04/24.04**).

### Bước 1: Cài Docker trên VPS
SSH vào VPS và chạy:
```bash
curl -fsSL https://get.docker.com | sh
```

### Bước 2: Đưa mã nguồn lên VPS
Clone từ GitHub của bạn (hoặc tải thư mục lên VPS):
```bash
git clone https://github.com/<TEN_USER_CUA_BAN>/video-studio-web.git
cd video-studio-web
```
*(Nếu muốn chép thêm các video nền siêu nặng từ máy Windows lên VPS, chạy `scp "E:\VIDEO AI\studio-web\assets\bg\*.mp4" root@IP_VPS:~/video-studio-web/studio-web/assets/bg/`)*

### Bước 3: Khởi chạy trang web chỉ với 1 lệnh
```bash
docker compose up -d --build
```
Trang web sẽ chạy tại `http://IP_CUA_VPS:8000` (tự động khởi động lại nếu VPS reboot).

### Bước 4: Gắn tên miền & HTTPS miễn phí (ví dụ `https://studio.tenmien.com`)
Cài Caddy (tự động cấp chứng chỉ SSL HTTPS miễn phí trong 30 giây):
```bash
sudo apt install -y caddy
```
Sửa `/etc/caddy/Caddyfile`:
```
studio.tenmien.com {
    reverse_proxy localhost:8000
}
```
Khởi động lại Caddy:
```bash
sudo systemctl reload caddy
```
Từ giờ bất kỳ ai truy cập `https://studio.tenmien.com` bằng điện thoại hay máy tính đều có thể tạo video 24/7!
