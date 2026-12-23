# PCMS — Hệ thống Quản lý Chuỗi Nhà thuốc Thông minh (GPP Compliant)

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%2B%20SQLAlchemy%202.0-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React%2018%20%2B%20Vite%20%2B%20TailwindCSS-2563eb?logo=react&logoColor=white)](https://react.dev/)
[![Tests](https://img.shields.io/badge/Acceptance%20Tests-12%2F12%20Passed-16a34a?logo=pytest&logoColor=white)](#5-kiểm-thử-tự-động-12-test-case)
[![GPP](https://img.shields.io/badge/Standard-TT%2002%2F2018%2FTT--BYT%20(GPP)-0f766e)](#tổng-quan-hệ-thống)

**PCMS (Pharmacy Chain Management System)** là ứng dụng Web MVP quản lý chuỗi nhà thuốc chuẩn **GPP (Thông tư 02/2018/TT-BYT)**, được phân tích, thiết kế và hiện thực trọn vẹn cho học phần **Phân tích & Thiết kế Hệ thống (IT3120 — SoICT, Đại học Bách khoa Hà Nội)**.

Hệ thống giải quyết bài toán cốt lõi của chuỗi nhà thuốc: quản lý tồn kho tập trung đến từng cặp **`(Kho hàng — Lô thuốc)`**, tự động tách lô bán hàng theo nguyên tắc **FEFO** (*First-Expired, First-Out*), kiểm soát đơn thuốc kê đơn (**Rx**), cảnh báo dị ứng hoạt chất, kiểm nghiệm lô nhập (**QC / Cách ly**), điều chuyển nội bộ hai đầu có giữ chỗ (**Reserve**) và bảo mật phiên đơn (**Single Session**) kết hợp phân quyền **RBAC**.

---

## 1. Tính năng cốt lõi (4 Phân hệ • 20 Use Case • 23 Quy tắc BR01–BR23)

| Phân hệ | Nghiệp vụ nổi bật | Quy tắc GPP áp dụng |
|---|---|---|
| **1. Bán hàng POS & Khách hàng** | Tìm thuốc theo tên/mã vạch, quy đổi đơn vị đa cấp (`Viên / Vỉ / Hộp`), tự động tách lô **FEFO**, bắt buộc thông tin bác sĩ cho thuốc **Rx**, cảnh báo đỏ khi hoạt chất trùng tiền sử dị ứng, tích/đổi điểm, mở/chốt ca. | `BR01–BR12`, ACID + `Idempotency-Key` |
| **2. Mua hàng & Tiếp nhận lô QC** | Quản lý nhà cung cấp, lập & duyệt đơn đặt hàng (**PO**), tiếp nhận kiểm nghiệm từng lô: lô **Đạt** cộng tồn khả dụng, lô **Không đạt / Quá hạn** tự động chuyển khu **Cách ly (`CACH_LY`)**. | `BR13–BR15` |
| **3. Kho dược & Điều chuyển 2 đầu** | Tra cứu tồn thực tế – giữ chỗ – khả dụng theo lô, kiểm kê kho đối soát chênh lệch bắt buộc lý do, điều chuyển 2 đầu (`Giữ chỗ → Duyệt → Xuất → Nhận` kèm biên bản đối soát nếu lệch), tiêu hủy thuốc hết hạn. | `BR16–BR19` |
| **4. Quản trị, RBAC & Báo cáo** | Đăng nhập phiên đơn (`Single Session` tự thu hồi phiên cũ), phân quyền **RBAC** 6 vai trò (bảo vệ tài khoản Admin cuối cùng), báo cáo **Doanh thu – Giá vốn lô (COGS) – Lãi gộp**, cảnh báo HSD 30/60/90 ngày và **Audit Log** bất biến. | `BR20–BR23` |

---

## 2. Giao diện thực tế (Web MVP)

| Bán hàng POS (FEFO, Đơn Rx & Cảnh báo Dị ứng) | Duyệt Đơn mua PO & Kiểm nghiệm lô GPP |
| :---: | :---: |
| ![POS Screen](docs/screenshots/ui_01_pos.jpg) | ![Procurement Screen](docs/screenshots/ui_02_procurement.jpg) |

| Tồn kho theo Lô, Giữ chỗ & HSD | Báo cáo Doanh thu, Lãi gộp COGS & Audit Log |
| :---: | :---: |
| ![Inventory Batches](docs/screenshots/ui_03_batches.jpg) | ![Reports & Alerts](docs/screenshots/ui_07_reports.jpg) |

<details>
<summary>Xem thêm 4 màn hình nghiệp vụ khác (Kiểm kê, Điều chuyển 2 đầu, Tiêu hủy, RBAC)</summary>

| Kiểm kê kho theo Lô | Lập phiếu Điều chuyển & Giữ chỗ |
| :---: | :---: |
| ![Audit Screen](docs/screenshots/ui_04_audit.jpg) | ![Transfer Create](docs/screenshots/ui_05_transfer_create.jpg) |

| Duyệt, Xác nhận Điều chuyển & Tiêu hủy | Quản trị Tài khoản & Ma trận RBAC |
| :---: | :---: |
| ![Transfer Manage](docs/screenshots/ui_06_transfer_manage.jpg) | ![Admin RBAC](docs/screenshots/ui_08_rbac.jpg) |

</details>

---

## 3. Kiến trúc & Cấu trúc thư mục

- **Frontend:** React 18, Vite, Tailwind CSS, Lucide Icons (SPA 8 màn hình nghiệp vụ).
- **Backend:** Python FastAPI, Pydantic, bcrypt, SQLAlchemy 2.0 (28 REST API Endpoints chuẩn OpenAPI/Swagger).
- **Database:** Lược đồ quan hệ **31 bảng chuẩn 3NF** (`database/DatabaseSchema.sql`), hỗ trợ SQLite khi chạy demo cục bộ và PostgreSQL 16 khi triển khai Docker/Cloud.

```text
.
├── backend/
│   ├── database.py               # Cấu hình kết nối SQLite / PostgreSQL
│   ├── models.py                 # Mô hình ORM ánh xạ lược đồ CSDL PCMS
│   ├── seed.py                   # Dữ liệu mẫu dược phẩm Việt Nam chuẩn GPP
│   ├── main.py                   # 28 REST API endpoints + FEFO + RBAC + Single-Session
│   ├── requirements.txt
│   ├── Dockerfile
│   └── tests/
│       └── test_pcms_12_cases.py # 12 kịch bản kiểm thử chấp nhận tự động (TC01–TC12)
├── frontend/
│   ├── src/
│   │   ├── api.js                # HTTP client gắn Bearer token & xử lý lỗi chuẩn
│   │   ├── App.jsx               # Layout Sidebar 4 phân hệ + Topbar + Floating Toast
│   │   └── pages/                # 9 trang React (Login + 8 màn hình nghiệp vụ)
│   ├── vercel.json
│   └── Dockerfile
├── database/
│   └── DatabaseSchema.sql        # DDL đầy đủ 31 bảng chuẩn 3NF + Constraints + Indexes
├── docs/
│   └── screenshots/              # 8 ảnh chụp giao diện thực tế
├── docker-compose.yml            # PostgreSQL 16 + FastAPI + Nginx
├── render.yaml                   # Render Blueprint (Cloud Backend + DB)
└── start_local.ps1               # Script khởi chạy nhanh 1-click trên Windows
```

---

## 4. Hướng dẫn chạy nhanh (Quick Start)

### Cách 1: Chạy cục bộ 1-click trên Windows (Không cần Docker)

```powershell
.\start_local.ps1
```

Hoặc chạy thủ công từng dịch vụ:

```powershell
# Terminal 1 — Backend FastAPI
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Terminal 2 — Frontend React + Vite
cd frontend
npm install
npm run dev
```

- **Web App:** `http://localhost:5173`
- **Swagger API Docs (28 endpoints):** `http://localhost:8000/docs`

### Tài khoản Demo có sẵn (Mật khẩu chung: `123456`)

| Tài khoản | Vai trò | Chi nhánh | Phạm vi nghiệp vụ |
|---|---|---|---|
| `admin` | Quản trị viên | Kho Tổng Hà Nội | Toàn quyền, Quản trị RBAC, Báo cáo |
| `duocsi_cg` | Dược sĩ | CN Cầu Giấy | Bán hàng POS, Kê đơn Rx, Mở/Chốt ca |
| `quanly_cg` | Quản lý chi nhánh | CN Cầu Giấy | Duyệt PO, Điều chuyển, Kiểm kê, Tiêu hủy |
| `kho_cg` | Thủ kho | CN Cầu Giấy | Tiếp nhận lô kiểm nghiệm QC, Kiểm kê, Điều chuyển |
| `muahang_tk` | NV Mua hàng | Kho Tổng Hà Nội | Quản lý NCC, Lập đơn đặt hàng PO |

### Cách 2: Chạy bằng Docker Compose (PostgreSQL 16 + FastAPI + Nginx)

```bash
docker compose up --build
```

### Cách 3: Triển khai Cloud miễn phí (Render + Vercel)

1. **Backend + PostgreSQL (Render):** Tạo **New Blueprint** trên Render trỏ tới file `render.yaml` để tự động khởi tạo database `pcms-db` và web service `pcms-backend`.
2. **Frontend (Vercel):** Import repository vào Vercel → đặt **Root Directory** là `frontend` → cấu hình biến môi trường `VITE_API_BASE=https://<your-render-service>.onrender.com` → Deploy.

---

## 5. Kiểm thử tự động (12 Test Case)

```powershell
cd backend
pytest -v
```

Bộ kiểm thử xác minh toàn bộ **12 kịch bản chấp nhận (`TC01`–`TC12`)** bao gồm: tự động tách lô FEFO, chặn lô hết hạn/cách ly, chặn thuốc Rx thiếu đơn bác sĩ, cảnh báo dị ứng hoạt chất, tích/đổi điểm, cách ly lô nhập lỗi QC, kiểm kê bắt buộc lý do, điều chuyển 2 đầu (giữ chỗ/từ chối/xuất–nhận lệch), thu hồi phiên cũ (`Single Session`), bảo vệ Admin cuối cùng và độ chính xác báo cáo lãi gộp theo giá vốn lô.

---

## Nhóm thực hiện

**Nhóm 15 — IT3120 (Phân tích & Thiết kế Hệ thống) • SoICT, Đại học Bách khoa Hà Nội**  
Cao Thanh Hùng • Trần Hoàng Dương • Đặng Tân Đạt • Nguyễn Đào Nam Hải
