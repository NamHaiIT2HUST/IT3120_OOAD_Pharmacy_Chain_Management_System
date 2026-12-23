-- ============================================================================
-- PCMS - PHARMACY CHAIN MANAGEMENT SYSTEM
-- Database Schema v2.0 (MySQL 8.0 / PostgreSQL / SQLite compatible conventions)
-- Synchronized 100% with BaoCao_PCMS (20 Use Cases, 23 Business Rules, REST API)
-- ============================================================================

-- 1. TO CHUC, CHI NHANH VA KHO HANG
CREATE TABLE chi_nhanh (
    id BIGINT PRIMARY KEY,
    ma_chi_nhanh VARCHAR(30) NOT NULL UNIQUE,
    ten VARCHAR(200) NOT NULL,
    dia_chi VARCHAR(300),
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'HOAT_DONG'
);

CREATE TABLE kho_hang (
    id BIGINT PRIMARY KEY,
    ma_kho VARCHAR(30) NOT NULL UNIQUE,
    chi_nhanh_id BIGINT, -- NULL neu la Tong kho trung tam
    ten VARCHAR(200) NOT NULL,
    dia_chi VARCHAR(300),
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'HOAT_DONG',
    FOREIGN KEY (chi_nhanh_id) REFERENCES chi_nhanh(id)
);

-- 2. NHAN SU, TAI KHOAN, PHAN QUYEN RBAC VA PHIEN DANG NHAP
CREATE TABLE nhan_vien (
    id BIGINT PRIMARY KEY,
    ma_nv VARCHAR(30) NOT NULL UNIQUE,
    chi_nhanh_id BIGINT NOT NULL,
    ho_ten VARCHAR(200) NOT NULL,
    so_dien_thoai VARCHAR(30),
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'HOAT_DONG',
    FOREIGN KEY (chi_nhanh_id) REFERENCES chi_nhanh(id)
);

CREATE TABLE tai_khoan (
    id BIGINT PRIMARY KEY,
    nhan_vien_id BIGINT NOT NULL UNIQUE,
    ten_dang_nhap VARCHAR(100) NOT NULL UNIQUE,
    mat_khau_bam VARCHAR(255) NOT NULL,
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'HOAT_DONG',
    FOREIGN KEY (nhan_vien_id) REFERENCES nhan_vien(id)
);

CREATE TABLE vai_tro (
    id BIGINT PRIMARY KEY,
    ma_vai_tro VARCHAR(50) NOT NULL UNIQUE,
    ten VARCHAR(100) NOT NULL UNIQUE,
    mo_ta VARCHAR(300)
);

CREATE TABLE quyen_han (
    id BIGINT PRIMARY KEY,
    ma_quyen VARCHAR(60) NOT NULL UNIQUE,
    ten_quyen VARCHAR(150) NOT NULL,
    phan_he VARCHAR(60) NOT NULL
);

CREATE TABLE vai_tro_quyen (
    vai_tro_id BIGINT NOT NULL,
    quyen_han_id BIGINT NOT NULL,
    PRIMARY KEY (vai_tro_id, quyen_han_id),
    FOREIGN KEY (vai_tro_id) REFERENCES vai_tro(id),
    FOREIGN KEY (quyen_han_id) REFERENCES quyen_han(id)
);

CREATE TABLE tai_khoan_vai_tro (
    tai_khoan_id BIGINT NOT NULL,
    vai_tro_id BIGINT NOT NULL,
    PRIMARY KEY (tai_khoan_id, vai_tro_id),
    FOREIGN KEY (tai_khoan_id) REFERENCES tai_khoan(id),
    FOREIGN KEY (vai_tro_id) REFERENCES vai_tro(id)
);

CREATE TABLE phien_dang_nhap (
    id BIGINT PRIMARY KEY,
    tai_khoan_id BIGINT NOT NULL,
    token_hash VARCHAR(255) NOT NULL UNIQUE,
    thiet_bi VARCHAR(200) NOT NULL,
    bat_dau DATETIME NOT NULL,
    het_han DATETIME NOT NULL,
    ket_thuc DATETIME,
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'HIEU_LUC', -- HIEU_LUC | DA_THU_HOI | HET_HAN
    FOREIGN KEY (tai_khoan_id) REFERENCES tai_khoan(id)
);

CREATE TABLE nhat_ky_he_thong (
    id BIGINT PRIMARY KEY,
    tai_khoan_id BIGINT NOT NULL,
    doi_tuong VARCHAR(100) NOT NULL,
    doi_tuong_id BIGINT,
    hanh_dong VARCHAR(100) NOT NULL,
    trang_thai_truoc VARCHAR(100),
    trang_thai_sau VARCHAR(100),
    ghi_chu TEXT,
    thoi_gian DATETIME NOT NULL,
    FOREIGN KEY (tai_khoan_id) REFERENCES tai_khoan(id)
);

-- 3. DANH MUC THUOC, QUY DOI DON VI, LO THUOC VA TON KHO THEO LO
CREATE TABLE thuoc (
    id BIGINT PRIMARY KEY,
    ma_thuoc VARCHAR(50) NOT NULL UNIQUE,
    ma_vach VARCHAR(64) NOT NULL UNIQUE,
    so_dang_ky VARCHAR(60),
    ten VARCHAR(200) NOT NULL,
    hoat_chat VARCHAR(255) NOT NULL,
    ham_luong VARCHAR(100),
    la_thuoc_ke_don BOOLEAN NOT NULL DEFAULT FALSE,
    don_vi_co_so VARCHAR(30) NOT NULL, -- VD: Vien, Goi, Ong, Chai
    gia_ban_co_so DECIMAL(18,2) NOT NULL DEFAULT 0,
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'DANG_KINH_DOANH'
);

CREATE TABLE don_vi_quy_doi (
    id BIGINT PRIMARY KEY,
    thuoc_id BIGINT NOT NULL,
    ten_don_vi VARCHAR(30) NOT NULL, -- VD: Vien, Vi, Hop, Thung
    he_so_quy_doi INT NOT NULL,      -- So don vi co so trong 1 don vi nay (VD: Hop = 100 Vien)
    gia_ban DECIMAL(18,2) NOT NULL,
    la_don_vi_mac_dinh BOOLEAN NOT NULL DEFAULT FALSE,
    CHECK (he_so_quy_doi > 0 AND gia_ban >= 0),
    UNIQUE (thuoc_id, ten_don_vi),
    FOREIGN KEY (thuoc_id) REFERENCES thuoc(id)
);

CREATE TABLE lo_thuoc (
    id BIGINT PRIMARY KEY,
    thuoc_id BIGINT NOT NULL,
    so_lo VARCHAR(100) NOT NULL,
    ngay_san_xuat DATE,
    han_dung DATE NOT NULL,
    gia_von DECIMAL(18,2) NOT NULL DEFAULT 0, -- Gia von tren 1 don vi co so
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'CHO_KIEM_NGHIEM',
    -- CHO_KIEM_NGHIEM | DAT | CACH_LY | HET_HAN | DA_HUY
    CHECK (gia_von >= 0),
    UNIQUE (thuoc_id, so_lo),
    FOREIGN KEY (thuoc_id) REFERENCES thuoc(id)
);

CREATE TABLE ton_kho_lo (
    kho_id BIGINT NOT NULL,
    lo_id BIGINT NOT NULL,
    so_luong INT NOT NULL DEFAULT 0, -- Ton thuc te theo don vi co so
    giu_cho INT NOT NULL DEFAULT 0,  -- Luong giu cho cho phieu dieu chuyen Cho duyet / Da duyet
    PRIMARY KEY (kho_id, lo_id),
    CHECK (so_luong >= 0 AND giu_cho >= 0 AND giu_cho <= so_luong),
    FOREIGN KEY (kho_id) REFERENCES kho_hang(id),
    FOREIGN KEY (lo_id) REFERENCES lo_thuoc(id)
);

-- 4. NHA CUNG CAP, DON DAT HANG VA PHIEU NHAP KHO
CREATE TABLE nha_cung_cap (
    id BIGINT PRIMARY KEY,
    ma_ncc VARCHAR(30) NOT NULL UNIQUE,
    ten VARCHAR(200) NOT NULL,
    ma_so_thue VARCHAR(30) UNIQUE,
    so_dkkd_duoc VARCHAR(60),
    lien_he VARCHAR(200),
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'HOAT_DONG' -- HOAT_DONG | NGUNG_HOP_TAC
);

CREATE TABLE don_dat_hang (
    id BIGINT PRIMARY KEY,
    ma_po VARCHAR(50) NOT NULL UNIQUE,
    nha_cung_cap_id BIGINT NOT NULL,
    kho_nhan_id BIGINT NOT NULL,
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'NHAP', -- NHAP | CHO_DUYET | DA_DUYET | TU_CHOI
    ngay_tao DATETIME NOT NULL,
    ngay_giao_du_kien DATE,
    tong_tien DECIMAL(18,2) NOT NULL DEFAULT 0,
    nguoi_lap_id BIGINT NOT NULL,
    nguoi_duyet_id BIGINT,
    thoi_diem_duyet DATETIME,
    ly_do_tu_choi TEXT,
    FOREIGN KEY (nha_cung_cap_id) REFERENCES nha_cung_cap(id),
    FOREIGN KEY (kho_nhan_id) REFERENCES kho_hang(id),
    FOREIGN KEY (nguoi_lap_id) REFERENCES nhan_vien(id),
    FOREIGN KEY (nguoi_duyet_id) REFERENCES nhan_vien(id)
);

CREATE TABLE chi_tiet_don_dat (
    id BIGINT PRIMARY KEY,
    don_dat_hang_id BIGINT NOT NULL,
    thuoc_id BIGINT NOT NULL,
    don_vi_dat VARCHAR(30) NOT NULL,
    he_so_quy_doi INT NOT NULL DEFAULT 1,
    so_luong INT NOT NULL,
    don_gia DECIMAL(18,2) NOT NULL,
    CHECK (so_luong > 0 AND don_gia >= 0 AND he_so_quy_doi > 0),
    FOREIGN KEY (don_dat_hang_id) REFERENCES don_dat_hang(id),
    FOREIGN KEY (thuoc_id) REFERENCES thuoc(id)
);

CREATE TABLE phieu_nhap_kho (
    id BIGINT PRIMARY KEY,
    ma_pn VARCHAR(50) NOT NULL UNIQUE,
    don_dat_hang_id BIGINT NOT NULL,
    kho_id BIGINT NOT NULL,
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'DA_XAC_NHAN',
    nguoi_nhan_id BIGINT NOT NULL,
    ngay_nhan DATETIME NOT NULL,
    ghi_chu TEXT,
    FOREIGN KEY (don_dat_hang_id) REFERENCES don_dat_hang(id),
    FOREIGN KEY (kho_id) REFERENCES kho_hang(id),
    FOREIGN KEY (nguoi_nhan_id) REFERENCES nhan_vien(id)
);

CREATE TABLE chi_tiet_phieu_nhap (
    id BIGINT PRIMARY KEY,
    phieu_nhap_id BIGINT NOT NULL,
    lo_id BIGINT NOT NULL,
    so_luong_co_so INT NOT NULL,
    don_gia_von DECIMAL(18,2) NOT NULL,
    ket_qua_kiem_nghiem VARCHAR(30) NOT NULL, -- DAT | KHONG_DAT
    ly_do_khong_dat TEXT,
    CHECK (so_luong_co_so > 0 AND don_gia_von >= 0),
    FOREIGN KEY (phieu_nhap_id) REFERENCES phieu_nhap_kho(id),
    FOREIGN KEY (lo_id) REFERENCES lo_thuoc(id)
);

-- 5. BAN HANG POS, CA LAM VIEC, KHACH HANG VA DIEM THANH VIEN
CREATE TABLE ca_lam_viec (
    id BIGINT PRIMARY KEY,
    ma_ca VARCHAR(50) NOT NULL UNIQUE,
    nhan_vien_id BIGINT NOT NULL,
    chi_nhanh_id BIGINT NOT NULL,
    mo_ca DATETIME NOT NULL,
    dong_ca DATETIME,
    tien_dau_ca DECIMAL(18,2) NOT NULL DEFAULT 0,
    tien_du_kien DECIMAL(18,2),
    tien_cuoi_ca DECIMAL(18,2),
    chenh_lech DECIMAL(18,2),
    ly_do_chenh_lech TEXT,
    nguoi_xac_nhan_id BIGINT,
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'DANG_MO', -- DANG_MO | DA_CHOT
    FOREIGN KEY (nhan_vien_id) REFERENCES nhan_vien(id),
    FOREIGN KEY (chi_nhanh_id) REFERENCES chi_nhanh(id),
    FOREIGN KEY (nguoi_xac_nhan_id) REFERENCES nhan_vien(id)
);

CREATE TABLE khach_hang (
    id BIGINT PRIMARY KEY,
    ma_kh VARCHAR(30) NOT NULL UNIQUE,
    ho_ten VARCHAR(200) NOT NULL,
    so_dien_thoai VARCHAR(30) NOT NULL UNIQUE,
    ghi_chu_di_ung TEXT, -- Danh sach hoat chat di ung, phan tach bang dau phay
    hang_thanh_vien VARCHAR(30) NOT NULL DEFAULT 'DONG', -- DONG | BAC | VANG
    tong_diem INT NOT NULL DEFAULT 0,
    CHECK (tong_diem >= 0)
);

CREATE TABLE hoa_don (
    id BIGINT PRIMARY KEY,
    ma_hd VARCHAR(50) NOT NULL UNIQUE,
    chi_nhanh_id BIGINT NOT NULL,
    kho_id BIGINT NOT NULL,
    nhan_vien_id BIGINT NOT NULL,
    ca_lam_viec_id BIGINT NOT NULL,
    khach_hang_id BIGINT,
    ngay_tao DATETIME NOT NULL,
    phuong_thuc_thanh_toan VARCHAR(30) NOT NULL DEFAULT 'TIEN_MAT', -- TIEN_MAT | CHUYEN_KHOAN | THE
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'DA_THANH_TOAN', -- MOI | CHO_THANH_TOAN | DA_THANH_TOAN | DA_HUY
    tam_tinh DECIMAL(18,2) NOT NULL DEFAULT 0,
    giam_gia_diem DECIMAL(18,2) NOT NULL DEFAULT 0,
    tong_tien DECIMAL(18,2) NOT NULL DEFAULT 0,
    idempotency_key VARCHAR(100) UNIQUE,
    FOREIGN KEY (chi_nhanh_id) REFERENCES chi_nhanh(id),
    FOREIGN KEY (kho_id) REFERENCES kho_hang(id),
    FOREIGN KEY (nhan_vien_id) REFERENCES nhan_vien(id),
    FOREIGN KEY (ca_lam_viec_id) REFERENCES ca_lam_viec(id),
    FOREIGN KEY (khach_hang_id) REFERENCES khach_hang(id)
);

CREATE TABLE chi_tiet_hoa_don (
    id BIGINT PRIMARY KEY,
    hoa_don_id BIGINT NOT NULL,
    lo_id BIGINT NOT NULL,
    so_luong_ban INT NOT NULL,
    don_vi_ban VARCHAR(30) NOT NULL,
    so_luong_co_so INT NOT NULL,
    don_gia DECIMAL(18,2) NOT NULL,
    gia_von_don_vi_co_so DECIMAL(18,2) NOT NULL DEFAULT 0,
    thanh_tien DECIMAL(18,2) NOT NULL,
    CHECK (so_luong_ban > 0 AND so_luong_co_so > 0 AND don_gia >= 0),
    FOREIGN KEY (hoa_don_id) REFERENCES hoa_don(id),
    FOREIGN KEY (lo_id) REFERENCES lo_thuoc(id)
);

CREATE TABLE don_thuoc_bac_si (
    id BIGINT PRIMARY KEY,
    hoa_don_id BIGINT NOT NULL UNIQUE,
    ma_don_thuoc VARCHAR(100) NOT NULL,
    ten_bac_si VARCHAR(200) NOT NULL,
    co_so_kham VARCHAR(200) NOT NULL,
    chan_doan TEXT NOT NULL,
    ngay_ke DATE,
    anh_don_thuoc VARCHAR(500),
    FOREIGN KEY (hoa_don_id) REFERENCES hoa_don(id)
);

CREATE TABLE giao_dich_diem (
    id BIGINT PRIMARY KEY,
    khach_hang_id BIGINT NOT NULL,
    hoa_don_id BIGINT,
    diem_thay_doi INT NOT NULL, -- > 0: tich diem, < 0: doi diem
    thoi_gian DATETIME NOT NULL,
    ghi_chu VARCHAR(200),
    CHECK (diem_thay_doi <> 0),
    FOREIGN KEY (khach_hang_id) REFERENCES khach_hang(id),
    FOREIGN KEY (hoa_don_id) REFERENCES hoa_don(id)
);

-- 6. KIEM KE, DIEU CHUYEN LIEN CHI NHANH VA TIEU HUY THUOC
CREATE TABLE bien_ban_kiem_ke (
    id BIGINT PRIMARY KEY,
    ma_bb VARCHAR(50) NOT NULL UNIQUE,
    kho_id BIGINT NOT NULL,
    ngay_kiem DATETIME NOT NULL,
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'DANG_LAP', -- DANG_LAP | CHO_DUYET | DA_DUYET | TU_CHOI
    nguoi_lap_id BIGINT NOT NULL,
    nguoi_duyet_id BIGINT,
    thoi_diem_duyet DATETIME,
    FOREIGN KEY (kho_id) REFERENCES kho_hang(id),
    FOREIGN KEY (nguoi_lap_id) REFERENCES nhan_vien(id),
    FOREIGN KEY (nguoi_duyet_id) REFERENCES nhan_vien(id)
);

CREATE TABLE chi_tiet_kiem_ke (
    id BIGINT PRIMARY KEY,
    bien_ban_id BIGINT NOT NULL,
    lo_id BIGINT NOT NULL,
    so_he_thong INT NOT NULL,
    so_thuc_te INT NOT NULL,
    chenh_lech INT NOT NULL,
    ly_do TEXT,
    CHECK (so_he_thong >= 0 AND so_thuc_te >= 0),
    FOREIGN KEY (bien_ban_id) REFERENCES bien_ban_kiem_ke(id),
    FOREIGN KEY (lo_id) REFERENCES lo_thuoc(id)
);

CREATE TABLE phieu_dieu_chuyen (
    id BIGINT PRIMARY KEY,
    ma_phieu VARCHAR(50) NOT NULL UNIQUE,
    kho_nguon_id BIGINT NOT NULL,
    kho_dich_id BIGINT NOT NULL,
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'NHAP',
    -- NHAP | CHO_DUYET | DA_DUYET | TU_CHOI | DA_XUAT | DA_NHAN
    ngay_tao DATETIME NOT NULL,
    ly_do_dieu_chuyen TEXT,
    nguoi_lap_id BIGINT NOT NULL,
    nguoi_duyet_id BIGINT,
    nguoi_xuat_id BIGINT,
    nguoi_nhan_id BIGINT,
    thoi_diem_duyet DATETIME,
    thoi_diem_xuat DATETIME,
    thoi_diem_nhan DATETIME,
    ly_do_tu_choi TEXT,
    bien_ban_doi_soat TEXT,
    CHECK (kho_nguon_id <> kho_dich_id),
    FOREIGN KEY (kho_nguon_id) REFERENCES kho_hang(id),
    FOREIGN KEY (kho_dich_id) REFERENCES kho_hang(id),
    FOREIGN KEY (nguoi_lap_id) REFERENCES nhan_vien(id),
    FOREIGN KEY (nguoi_duyet_id) REFERENCES nhan_vien(id),
    FOREIGN KEY (nguoi_xuat_id) REFERENCES nhan_vien(id),
    FOREIGN KEY (nguoi_nhan_id) REFERENCES nhan_vien(id)
);

CREATE TABLE chi_tiet_dieu_chuyen (
    id BIGINT PRIMARY KEY,
    phieu_id BIGINT NOT NULL,
    lo_id BIGINT NOT NULL,
    so_luong_yeu_cau INT NOT NULL,
    so_luong_xuat INT,
    so_luong_nhan INT,
    CHECK (so_luong_yeu_cau > 0),
    FOREIGN KEY (phieu_id) REFERENCES phieu_dieu_chuyen(id),
    FOREIGN KEY (lo_id) REFERENCES lo_thuoc(id)
);

CREATE TABLE phieu_huy_thuoc (
    id BIGINT PRIMARY KEY,
    ma_phieu VARCHAR(50) NOT NULL UNIQUE,
    kho_id BIGINT NOT NULL,
    trang_thai VARCHAR(30) NOT NULL DEFAULT 'CHO_DUYET', -- CHO_DUYET | DA_DUYET | TU_CHOI | DA_HUY
    ngay_tao DATETIME NOT NULL,
    nguoi_lap_id BIGINT NOT NULL,
    nguoi_duyet_id BIGINT,
    thoi_diem_duyet DATETIME,
    nguoi_huy_id BIGINT,
    ngay_huy DATETIME,
    FOREIGN KEY (kho_id) REFERENCES kho_hang(id),
    FOREIGN KEY (nguoi_lap_id) REFERENCES nhan_vien(id),
    FOREIGN KEY (nguoi_duyet_id) REFERENCES nhan_vien(id),
    FOREIGN KEY (nguoi_huy_id) REFERENCES nhan_vien(id)
);

CREATE TABLE chi_tiet_huy_thuoc (
    id BIGINT PRIMARY KEY,
    phieu_huy_id BIGINT NOT NULL,
    lo_id BIGINT NOT NULL,
    so_luong INT NOT NULL,
    ly_do TEXT NOT NULL,
    CHECK (so_luong > 0),
    FOREIGN KEY (phieu_huy_id) REFERENCES phieu_huy_thuoc(id),
    FOREIGN KEY (lo_id) REFERENCES lo_thuoc(id)
);

-- 7. CHI MUC TOI UU TRUY VAN (FEFO, BAO CAO, TRUY VET)
CREATE INDEX idx_lo_thuoc_fefo ON lo_thuoc (thuoc_id, trang_thai, han_dung);
CREATE INDEX idx_phien_tai_khoan ON phien_dang_nhap (tai_khoan_id, trang_thai);
CREATE INDEX idx_hoa_don_bao_cao ON hoa_don (chi_nhanh_id, trang_thai, ngay_tao);
CREATE INDEX idx_chi_tiet_hoa_don_lo ON chi_tiet_hoa_don (hoa_don_id, lo_id);
CREATE INDEX idx_phieu_nhap_don_kho ON phieu_nhap_kho (don_dat_hang_id, kho_id);
CREATE INDEX idx_chi_tiet_chuyen_lo ON chi_tiet_dieu_chuyen (phieu_id, lo_id);
CREATE INDEX idx_nhat_ky_doi_tuong ON nhat_ky_he_thong (doi_tuong, doi_tuong_id, thoi_gian);
CREATE INDEX idx_nhat_ky_thoi_gian ON nhat_ky_he_thong (thoi_gian);
