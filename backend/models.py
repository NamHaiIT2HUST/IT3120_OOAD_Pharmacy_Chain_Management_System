from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, Date, DateTime, Numeric,
    ForeignKey, UniqueConstraint, CheckConstraint
)
from sqlalchemy.orm import relationship
from database import Base

class ChiNhanh(Base):
    __tablename__ = "chi_nhanh"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_chi_nhanh = Column(String(30), nullable=False, unique=True)
    ten = Column(String(200), nullable=False)
    dia_chi = Column(String(300))
    trang_thai = Column(String(30), nullable=False, default="HOAT_DONG")

class KhoHang(Base):
    __tablename__ = "kho_hang"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_kho = Column(String(30), nullable=False, unique=True)
    chi_nhanh_id = Column(Integer, ForeignKey("chi_nhanh.id"), nullable=True)
    ten = Column(String(200), nullable=False)
    dia_chi = Column(String(300))
    trang_thai = Column(String(30), nullable=False, default="HOAT_DONG")
    chi_nhanh = relationship("ChiNhanh")

class NhanVien(Base):
    __tablename__ = "nhan_vien"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_nv = Column(String(30), nullable=False, unique=True)
    chi_nhanh_id = Column(Integer, ForeignKey("chi_nhanh.id"), nullable=False)
    ho_ten = Column(String(200), nullable=False)
    so_dien_thoai = Column(String(30))
    trang_thai = Column(String(30), nullable=False, default="HOAT_DONG")
    chi_nhanh = relationship("ChiNhanh")

class TaiKhoan(Base):
    __tablename__ = "tai_khoan"
    id = Column(Integer, primary_key=True, autoincrement=True)
    nhan_vien_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=False, unique=True)
    ten_dang_nhap = Column(String(100), nullable=False, unique=True)
    mat_khau_bam = Column(String(255), nullable=False)
    trang_thai = Column(String(30), nullable=False, default="HOAT_DONG")
    nhan_vien = relationship("NhanVien")

class VaiTro(Base):
    __tablename__ = "vai_tro"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_vai_tro = Column(String(50), nullable=False, unique=True)
    ten = Column(String(100), nullable=False, unique=True)
    mo_ta = Column(String(300))

class QuyenHan(Base):
    __tablename__ = "quyen_han"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_quyen = Column(String(60), nullable=False, unique=True)
    ten_quyen = Column(String(150), nullable=False)
    phan_he = Column(String(60), nullable=False)

class VaiTroQuyen(Base):
    __tablename__ = "vai_tro_quyen"
    vai_tro_id = Column(Integer, ForeignKey("vai_tro.id"), primary_key=True)
    quyen_han_id = Column(Integer, ForeignKey("quyen_han.id"), primary_key=True)

class TaiKhoanVaiTro(Base):
    __tablename__ = "tai_khoan_vai_tro"
    tai_khoan_id = Column(Integer, ForeignKey("tai_khoan.id"), primary_key=True)
    vai_tro_id = Column(Integer, ForeignKey("vai_tro.id"), primary_key=True)

class PhienDangNhap(Base):
    __tablename__ = "phien_dang_nhap"
    id = Column(Integer, primary_key=True, autoincrement=True)
    tai_khoan_id = Column(Integer, ForeignKey("tai_khoan.id"), nullable=False)
    token_hash = Column(String(255), nullable=False, unique=True)
    thiet_bi = Column(String(200), nullable=False)
    bat_dau = Column(DateTime, nullable=False, default=datetime.utcnow)
    het_han = Column(DateTime, nullable=False)
    ket_thuc = Column(DateTime, nullable=True)
    trang_thai = Column(String(30), nullable=False, default="HIEU_LUC")

class NhatKyHeThong(Base):
    __tablename__ = "nhat_ky_he_thong"
    id = Column(Integer, primary_key=True, autoincrement=True)
    tai_khoan_id = Column(Integer, ForeignKey("tai_khoan.id"), nullable=False)
    doi_tuong = Column(String(100), nullable=False)
    doi_tuong_id = Column(Integer, nullable=True)
    hanh_dong = Column(String(100), nullable=False)
    trang_thai_truoc = Column(String(100), nullable=True)
    trang_thai_sau = Column(String(100), nullable=True)
    ghi_chu = Column(Text, nullable=True)
    thoi_gian = Column(DateTime, nullable=False, default=datetime.utcnow)

class Thuoc(Base):
    __tablename__ = "thuoc"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_thuoc = Column(String(50), nullable=False, unique=True)
    ma_vach = Column(String(64), nullable=False, unique=True)
    so_dang_ky = Column(String(60))
    ten = Column(String(200), nullable=False)
    hoat_chat = Column(String(255), nullable=False)
    ham_luong = Column(String(100))
    la_thuoc_ke_don = Column(Boolean, nullable=False, default=False)
    don_vi_co_so = Column(String(30), nullable=False)
    gia_ban_co_so = Column(Numeric(18, 2), nullable=False, default=0)
    trang_thai = Column(String(30), nullable=False, default="DANG_KINH_DOANH")
    don_vi_quy_dois = relationship("DonViQuyDoi", back_populates="thuoc")

class DonViQuyDoi(Base):
    __tablename__ = "don_vi_quy_doi"
    __table_args__ = (
        UniqueConstraint("thuoc_id", "ten_don_vi"),
        CheckConstraint("he_so_quy_doi > 0 AND gia_ban >= 0"),
    )
    id = Column(Integer, primary_key=True, autoincrement=True)
    thuoc_id = Column(Integer, ForeignKey("thuoc.id"), nullable=False)
    ten_don_vi = Column(String(30), nullable=False)
    he_so_quy_doi = Column(Integer, nullable=False)
    gia_ban = Column(Numeric(18, 2), nullable=False)
    la_don_vi_mac_dinh = Column(Boolean, nullable=False, default=False)
    thuoc = relationship("Thuoc", back_populates="don_vi_quy_dois")

class LoThuoc(Base):
    __tablename__ = "lo_thuoc"
    __table_args__ = (UniqueConstraint("thuoc_id", "so_lo"), CheckConstraint("gia_von >= 0"))
    id = Column(Integer, primary_key=True, autoincrement=True)
    thuoc_id = Column(Integer, ForeignKey("thuoc.id"), nullable=False)
    so_lo = Column(String(100), nullable=False)
    ngay_san_xuat = Column(Date, nullable=True)
    han_dung = Column(Date, nullable=False)
    gia_von = Column(Numeric(18, 2), nullable=False, default=0)
    trang_thai = Column(String(30), nullable=False, default="CHO_KIEM_NGHIEM")
    thuoc = relationship("Thuoc")

class TonKhoLo(Base):
    __tablename__ = "ton_kho_lo"
    __table_args__ = (CheckConstraint("so_luong >= 0 AND giu_cho >= 0 AND giu_cho <= so_luong"),)
    kho_id = Column(Integer, ForeignKey("kho_hang.id"), primary_key=True)
    lo_id = Column(Integer, ForeignKey("lo_thuoc.id"), primary_key=True)
    so_luong = Column(Integer, nullable=False, default=0)
    giu_cho = Column(Integer, nullable=False, default=0)
    kho = relationship("KhoHang")
    lo = relationship("LoThuoc")

class NhaCungCap(Base):
    __tablename__ = "nha_cung_cap"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_ncc = Column(String(30), nullable=False, unique=True)
    ten = Column(String(200), nullable=False)
    ma_so_thue = Column(String(30), unique=True)
    so_dkkd_duoc = Column(String(60))
    lien_he = Column(String(200))
    trang_thai = Column(String(30), nullable=False, default="HOAT_DONG")

class DonDatHang(Base):
    __tablename__ = "don_dat_hang"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_po = Column(String(50), nullable=False, unique=True)
    nha_cung_cap_id = Column(Integer, ForeignKey("nha_cung_cap.id"), nullable=False)
    kho_nhan_id = Column(Integer, ForeignKey("kho_hang.id"), nullable=False)
    trang_thai = Column(String(30), nullable=False, default="CHO_DUYET")
    ngay_tao = Column(DateTime, nullable=False, default=datetime.utcnow)
    ngay_giao_du_kien = Column(Date, nullable=True)
    tong_tien = Column(Numeric(18, 2), nullable=False, default=0)
    nguoi_lap_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=False)
    nguoi_duyet_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=True)
    thoi_diem_duyet = Column(DateTime, nullable=True)
    ly_do_tu_choi = Column(Text, nullable=True)
    nha_cung_cap = relationship("NhaCungCap")
    chi_tiets = relationship("ChiTietDonDat", back_populates="don_dat")

class ChiTietDonDat(Base):
    __tablename__ = "chi_tiet_don_dat"
    id = Column(Integer, primary_key=True, autoincrement=True)
    don_dat_hang_id = Column(Integer, ForeignKey("don_dat_hang.id"), nullable=False)
    thuoc_id = Column(Integer, ForeignKey("thuoc.id"), nullable=False)
    don_vi_dat = Column(String(30), nullable=False, default="Hộp")
    he_so_quy_doi = Column(Integer, nullable=False, default=1)
    so_luong = Column(Integer, nullable=False)
    don_gia = Column(Numeric(18, 2), nullable=False)
    don_dat = relationship("DonDatHang", back_populates="chi_tiets")
    thuoc = relationship("Thuoc")

class PhieuNhapKho(Base):
    __tablename__ = "phieu_nhap_kho"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_pn = Column(String(50), nullable=False, unique=True)
    don_dat_hang_id = Column(Integer, ForeignKey("don_dat_hang.id"), nullable=False)
    kho_id = Column(Integer, ForeignKey("kho_hang.id"), nullable=False)
    trang_thai = Column(String(30), nullable=False, default="DA_XAC_NHAN")
    nguoi_nhan_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=False)
    ngay_nhan = Column(DateTime, nullable=False, default=datetime.utcnow)
    ghi_chu = Column(Text, nullable=True)
    chi_tiets = relationship("ChiTietPhieuNhap", back_populates="phieu_nhap")

class ChiTietPhieuNhap(Base):
    __tablename__ = "chi_tiet_phieu_nhap"
    id = Column(Integer, primary_key=True, autoincrement=True)
    phieu_nhap_id = Column(Integer, ForeignKey("phieu_nhap_kho.id"), nullable=False)
    lo_id = Column(Integer, ForeignKey("lo_thuoc.id"), nullable=False)
    so_luong_co_so = Column(Integer, nullable=False)
    don_gia_von = Column(Numeric(18, 2), nullable=False)
    ket_qua_kiem_nghiem = Column(String(30), nullable=False)
    ly_do_khong_dat = Column(Text, nullable=True)
    phieu_nhap = relationship("PhieuNhapKho", back_populates="chi_tiets")
    lo = relationship("LoThuoc")

class CaLamViec(Base):
    __tablename__ = "ca_lam_viec"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_ca = Column(String(50), nullable=False, unique=True)
    nhan_vien_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=False)
    chi_nhanh_id = Column(Integer, ForeignKey("chi_nhanh.id"), nullable=False)
    mo_ca = Column(DateTime, nullable=False, default=datetime.utcnow)
    dong_ca = Column(DateTime, nullable=True)
    tien_dau_ca = Column(Numeric(18, 2), nullable=False, default=0)
    tien_du_kien = Column(Numeric(18, 2), nullable=True)
    tien_cuoi_ca = Column(Numeric(18, 2), nullable=True)
    chenh_lech = Column(Numeric(18, 2), nullable=True)
    ly_do_chenh_lech = Column(Text, nullable=True)
    nguoi_xac_nhan_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=True)
    trang_thai = Column(String(30), nullable=False, default="DANG_MO")

class KhachHang(Base):
    __tablename__ = "khach_hang"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_kh = Column(String(30), nullable=False, unique=True)
    ho_ten = Column(String(200), nullable=False)
    so_dien_thoai = Column(String(30), nullable=False, unique=True)
    ghi_chu_di_ung = Column(Text, nullable=True)
    hang_thanh_vien = Column(String(30), nullable=False, default="DONG")
    tong_diem = Column(Integer, nullable=False, default=0)

class HoaDon(Base):
    __tablename__ = "hoa_don"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_hd = Column(String(50), nullable=False, unique=True)
    chi_nhanh_id = Column(Integer, ForeignKey("chi_nhanh.id"), nullable=False)
    kho_id = Column(Integer, ForeignKey("kho_hang.id"), nullable=False)
    nhan_vien_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=False)
    ca_lam_viec_id = Column(Integer, ForeignKey("ca_lam_viec.id"), nullable=False)
    khach_hang_id = Column(Integer, ForeignKey("khach_hang.id"), nullable=True)
    ngay_tao = Column(DateTime, nullable=False, default=datetime.utcnow)
    phuong_thuc_thanh_toan = Column(String(30), nullable=False, default="TIEN_MAT")
    trang_thai = Column(String(30), nullable=False, default="DA_THANH_TOAN")
    tam_tinh = Column(Numeric(18, 2), nullable=False, default=0)
    giam_gia_diem = Column(Numeric(18, 2), nullable=False, default=0)
    tong_tien = Column(Numeric(18, 2), nullable=False, default=0)
    idempotency_key = Column(String(100), unique=True, nullable=True)
    chi_tiets = relationship("ChiTietHoaDon", back_populates="hoa_don")

class ChiTietHoaDon(Base):
    __tablename__ = "chi_tiet_hoa_don"
    id = Column(Integer, primary_key=True, autoincrement=True)
    hoa_don_id = Column(Integer, ForeignKey("hoa_don.id"), nullable=False)
    lo_id = Column(Integer, ForeignKey("lo_thuoc.id"), nullable=False)
    so_luong_ban = Column(Integer, nullable=False)
    don_vi_ban = Column(String(30), nullable=False)
    so_luong_co_so = Column(Integer, nullable=False)
    don_gia = Column(Numeric(18, 2), nullable=False)
    gia_von_don_vi_co_so = Column(Numeric(18, 2), nullable=False, default=0)
    thanh_tien = Column(Numeric(18, 2), nullable=False)
    hoa_don = relationship("HoaDon", back_populates="chi_tiets")
    lo = relationship("LoThuoc")

class DonThuocBacSi(Base):
    __tablename__ = "don_thuoc_bac_si"
    id = Column(Integer, primary_key=True, autoincrement=True)
    hoa_don_id = Column(Integer, ForeignKey("hoa_don.id"), nullable=False, unique=True)
    ma_don_thuoc = Column(String(100), nullable=False)
    ten_bac_si = Column(String(200), nullable=False)
    co_so_kham = Column(String(200), nullable=False)
    chan_doan = Column(Text, nullable=False)
    ngay_ke = Column(Date, nullable=True)
    anh_don_thuoc = Column(String(500), nullable=True)

class GiaoDichDiem(Base):
    __tablename__ = "giao_dich_diem"
    id = Column(Integer, primary_key=True, autoincrement=True)
    khach_hang_id = Column(Integer, ForeignKey("khach_hang.id"), nullable=False)
    hoa_don_id = Column(Integer, ForeignKey("hoa_don.id"), nullable=True)
    diem_thay_doi = Column(Integer, nullable=False)
    thoi_gian = Column(DateTime, nullable=False, default=datetime.utcnow)
    ghi_chu = Column(String(200), nullable=True)

class BienBanKiemKe(Base):
    __tablename__ = "bien_ban_kiem_ke"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_bb = Column(String(50), nullable=False, unique=True)
    kho_id = Column(Integer, ForeignKey("kho_hang.id"), nullable=False)
    ngay_kiem = Column(DateTime, nullable=False, default=datetime.utcnow)
    trang_thai = Column(String(30), nullable=False, default="CHO_DUYET")
    nguoi_lap_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=False)
    nguoi_duyet_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=True)
    thoi_diem_duyet = Column(DateTime, nullable=True)
    chi_tiets = relationship("ChiTietKiemKe", back_populates="bien_ban")

class ChiTietKiemKe(Base):
    __tablename__ = "chi_tiet_kiem_ke"
    id = Column(Integer, primary_key=True, autoincrement=True)
    bien_ban_id = Column(Integer, ForeignKey("bien_ban_kiem_ke.id"), nullable=False)
    lo_id = Column(Integer, ForeignKey("lo_thuoc.id"), nullable=False)
    so_he_thong = Column(Integer, nullable=False)
    so_thuc_te = Column(Integer, nullable=False)
    chenh_lech = Column(Integer, nullable=False)
    ly_do = Column(Text, nullable=True)
    bien_ban = relationship("BienBanKiemKe", back_populates="chi_tiets")
    lo = relationship("LoThuoc")

class PhieuDieuChuyen(Base):
    __tablename__ = "phieu_dieu_chuyen"
    __table_args__ = (CheckConstraint("kho_nguon_id <> kho_dich_id"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_phieu = Column(String(50), nullable=False, unique=True)
    kho_nguon_id = Column(Integer, ForeignKey("kho_hang.id"), nullable=False)
    kho_dich_id = Column(Integer, ForeignKey("kho_hang.id"), nullable=False)
    trang_thai = Column(String(30), nullable=False, default="CHO_DUYET")
    ngay_tao = Column(DateTime, nullable=False, default=datetime.utcnow)
    ly_do_dieu_chuyen = Column(Text, nullable=True)
    nguoi_lap_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=False)
    nguoi_duyet_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=True)
    nguoi_xuat_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=True)
    nguoi_nhan_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=True)
    thoi_diem_duyet = Column(DateTime, nullable=True)
    thoi_diem_xuat = Column(DateTime, nullable=True)
    thoi_diem_nhan = Column(DateTime, nullable=True)
    ly_do_tu_choi = Column(Text, nullable=True)
    bien_ban_doi_soat = Column(Text, nullable=True)
    chi_tiets = relationship("ChiTietDieuChuyen", back_populates="phieu")

class ChiTietDieuChuyen(Base):
    __tablename__ = "chi_tiet_dieu_chuyen"
    id = Column(Integer, primary_key=True, autoincrement=True)
    phieu_id = Column(Integer, ForeignKey("phieu_dieu_chuyen.id"), nullable=False)
    lo_id = Column(Integer, ForeignKey("lo_thuoc.id"), nullable=False)
    so_luong_yeu_cau = Column(Integer, nullable=False)
    so_luong_xuat = Column(Integer, nullable=True)
    so_luong_nhan = Column(Integer, nullable=True)
    phieu = relationship("PhieuDieuChuyen", back_populates="chi_tiets")
    lo = relationship("LoThuoc")

class PhieuHuyThuoc(Base):
    __tablename__ = "phieu_huy_thuoc"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ma_phieu = Column(String(50), nullable=False, unique=True)
    kho_id = Column(Integer, ForeignKey("kho_hang.id"), nullable=False)
    trang_thai = Column(String(30), nullable=False, default="CHO_DUYET")
    ngay_tao = Column(DateTime, nullable=False, default=datetime.utcnow)
    nguoi_lap_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=False)
    nguoi_duyet_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=True)
    thoi_diem_duyet = Column(DateTime, nullable=True)
    nguoi_huy_id = Column(Integer, ForeignKey("nhan_vien.id"), nullable=True)
    ngay_huy = Column(DateTime, nullable=True)
    chi_tiets = relationship("ChiTietHuyThuoc", back_populates="phieu_huy")

class ChiTietHuyThuoc(Base):
    __tablename__ = "chi_tiet_huy_thuoc"
    id = Column(Integer, primary_key=True, autoincrement=True)
    phieu_huy_id = Column(Integer, ForeignKey("phieu_huy_thuoc.id"), nullable=False)
    lo_id = Column(Integer, ForeignKey("lo_thuoc.id"), nullable=False)
    so_luong = Column(Integer, nullable=False)
    ly_do = Column(Text, nullable=False)
    phieu_huy = relationship("PhieuHuyThuoc", back_populates="chi_tiets")
    lo = relationship("LoThuoc")
