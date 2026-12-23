from datetime import date, datetime, timedelta
import bcrypt
from sqlalchemy.orm import Session
import models as m

def hash_pw(pw: str) -> str:
    return bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def seed_all(db: Session):
    if db.query(m.ChiNhanh).count() > 0:
        return

    today = date.today()
    # 1. Chi nhanh & Kho hang
    cn0 = m.ChiNhanh(ma_chi_nhanh="CN00", ten="Trụ sở & Tổng kho Hà Nội", dia_chi="KCN Bắc Thăng Long, Hà Nội")
    cn1 = m.ChiNhanh(ma_chi_nhanh="CN01", ten="Nhà thuốc CN Cầu Giấy", dia_chi="128 Xuân Thủy, Cầu Giấy, Hà Nội")
    cn2 = m.ChiNhanh(ma_chi_nhanh="CN02", ten="Nhà thuốc CN Hai Bà Trưng", dia_chi="78 Giải Phóng, Hai Bà Trưng, Hà Nội")
    db.add_all([cn0, cn1, cn2]); db.flush()

    k0 = m.KhoHang(ma_kho="K00", chi_nhanh_id=cn0.id, ten="Tổng kho Trung tâm", dia_chi="KCN Bắc Thăng Long")
    k1 = m.KhoHang(ma_kho="K01", chi_nhanh_id=cn1.id, ten="Kho Nhà thuốc Cầu Giấy", dia_chi="128 Xuân Thủy")
    k2 = m.KhoHang(ma_kho="K02", chi_nhanh_id=cn2.id, ten="Kho Nhà thuốc Hai Bà Trưng", dia_chi="78 Giải Phóng")
    db.add_all([k0, k1, k2]); db.flush()

    # 2. Vai tro & Quyen han (14 ma quyen RBAC)
    perms_data = [
        ("POS_SELL", "Bán thuốc Rx/OTC tại quầy POS", "POS"),
        ("POS_SHIFT", "Mở và chốt ca làm việc", "POS"),
        ("CUSTOMER_MANAGE", "Tra cứu dị ứng & quản lý khách hàng", "POS"),
        ("PO_CREATE", "Quản lý NCC & lập đơn đặt hàng sỉ", "NHAP_HANG"),
        ("PO_APPROVE", "Phê duyệt / từ chối đơn đặt hàng", "NHAP_HANG"),
        ("RECEIPT_CREATE", "Tiếp nhận hàng & kiểm nghiệm lô", "NHAP_HANG"),
        ("INVENTORY_VIEW", "Tra cứu tồn kho theo lô & cận hạn", "KHO"),
        ("AUDIT_CREATE", "Lập biên bản kiểm kê định kỳ", "KHO"),
        ("AUDIT_APPROVE", "Phê duyệt chênh lệch kiểm kê", "KHO"),
        ("TRANSFER_CREATE", "Lập phiếu điều chuyển cận hạn", "KHO"),
        ("TRANSFER_APPROVE", "Duyệt, xác nhận xuất/nhận điều chuyển", "KHO"),
        ("DISPOSAL_MANAGE", "Lập & phê duyệt tiêu hủy thuốc", "KHO"),
        ("REPORT_VIEW", "Xem báo cáo doanh thu, lãi gộp & cảnh báo", "QUAN_TRI"),
        ("ADMIN_RBAC", "Quản trị tài khoản & phân quyền RBAC", "QUAN_TRI"),
    ]
    perms = {}
    for code, name, mod in perms_data:
        p = m.QuyenHan(ma_quyen=code, ten_quyen=name, phan_he=mod)
        db.add(p); db.flush()
        perms[code] = p

    roles_cfg = {
        "ADMIN": ("Quản trị viên hệ thống", list(perms.keys())),
        "QUAN_LY": ("Quản lý chi nhánh / Tổng kho", [
            "POS_SELL", "POS_SHIFT", "CUSTOMER_MANAGE", "PO_APPROVE", "INVENTORY_VIEW",
            "AUDIT_APPROVE", "TRANSFER_CREATE", "TRANSFER_APPROVE", "DISPOSAL_MANAGE", "REPORT_VIEW"
        ]),
        "DUOC_SI": ("Dược sĩ bán hàng (POS)", ["POS_SELL", "POS_SHIFT", "CUSTOMER_MANAGE", "INVENTORY_VIEW"]),
        "NHAN_VIEN_KHO": ("Nhân viên kho dược", [
            "RECEIPT_CREATE", "INVENTORY_VIEW", "AUDIT_CREATE", "TRANSFER_CREATE", "TRANSFER_APPROVE", "DISPOSAL_MANAGE"
        ]),
        "MUA_HANG": ("Nhân viên mua hàng", ["PO_CREATE", "INVENTORY_VIEW"]),
    }
    roles = {}
    for rcode, (rname, rperms) in roles_cfg.items():
        r = m.VaiTro(ma_vai_tro=rcode, ten=rname, mo_ta=rname)
        db.add(r); db.flush()
        roles[rcode] = r
        for pcode in rperms:
            db.add(m.VaiTroQuyen(vai_tro_id=r.id, quyen_han_id=perms[pcode].id))

    # 3. Nhan vien & Tai khoan (mat khau mac dinh: 123456)
    pw_hash = hash_pw("123456")
    staff_cfg = [
        ("NV01", cn0.id, "Nguyễn Đào Nam Hải", "0901000001", "admin", "ADMIN"),
        ("NV02", cn1.id, "Trần Hoàng Dương", "0901000002", "quanly_cg", "QUAN_LY"),
        ("NV03", cn1.id, "Cao Thanh Hùng", "0901000003", "duocsi_cg", "DUOC_SI"),
        ("NV04", cn1.id, "Đặng Tân Đạt", "0901000004", "kho_cg", "NHAN_VIEN_KHO"),
        ("NV05", cn0.id, "Phạm Minh Anh", "0901000005", "muahang_tk", "MUA_HANG"),
    ]
    nvs = {}
    tks = {}
    for manv, cnid, hoten, sdt, uname, rcode in staff_cfg:
        nv = m.NhanVien(ma_nv=manv, chi_nhanh_id=cnid, ho_ten=hoten, so_dien_thoai=sdt)
        db.add(nv); db.flush()
        tk = m.TaiKhoan(nhan_vien_id=nv.id, ten_dang_nhap=uname, mat_khau_bam=pw_hash)
        db.add(tk); db.flush()
        db.add(m.TaiKhoanVaiTro(tai_khoan_id=tk.id, vai_tro_id=roles[rcode].id))
        nvs[uname] = nv; tks[uname] = tk

    # 4. Danh muc Thuoc Viet Nam thuc te + Don vi quy doi
    drugs_cfg = [
        ("T01", "8934602001011", "VD-24681-16", "Panadol Extra 500mg", "Paracetamol, Caffeine", "500mg/65mg", False, "Viên", 2200, [("Viên", 1, 2200), ("Vỉ", 12, 25000), ("Hộp", 180, 350000)]),
        ("T02", "8934602002025", "VN-19822-16", "Augmentin 1g (GSK)", "Amoxicillin, Acid Clavulanic", "875mg/125mg", True, "Viên", 18500, [("Viên", 1, 18500), ("Vỉ", 7, 126000), ("Hộp", 14, 248000)]),
        ("T03", "8934602003039", "VD-28910-18", "Amoxicillin 500mg DHG", "Amoxicillin", "500mg", True, "Viên", 1500, [("Viên", 1, 1500), ("Vỉ", 10, 14000), ("Hộp", 100, 130000)]),
        ("T04", "8934602004043", "VD-21504-14", "Cetirizine 10mg Traphaco", "Cetirizine", "10mg", False, "Viên", 1200, [("Viên", 1, 1200), ("Vỉ", 10, 11000), ("Hộp", 100, 102000)]),
        ("T05", "8934602005057", "VN-17533-13", "Efferalgan 500mg Sủi", "Paracetamol", "500mg", False, "Viên", 3500, [("Viên", 1, 3500), ("Vỉ", 4, 13500), ("Hộp", 16, 52000)]),
        ("T06", "8934602006061", "VD-30112-18", "Omeprazole 20mg DHG", "Omeprazole", "20mg", True, "Viên", 2000, [("Viên", 1, 2000), ("Vỉ", 14, 26000), ("Hộp", 28, 50000)]),
        ("T07", "8934602007075", "VD-26419-17", "Berberin 100mg TW3", "Berberin Clorid", "100mg", False, "Viên", 500, [("Viên", 1, 500), ("Lọ", 100, 42000)]),
        ("T08", "8934602008089", "VD-29004-18", "Oresol 245 DHG", "Glucose, Natri Clorid", "27.9g/gói", False, "Gói", 2500, [("Gói", 1, 2500), ("Hộp", 20, 46000)]),
    ]
    thuocs = {}
    for mt, mv, sdk, ten, hc, hl, rx, dvcs, gb, units in drugs_cfg:
        t = m.Thuoc(ma_thuoc=mt, ma_vach=mv, so_dang_ky=sdk, ten=ten, hoat_chat=hc, ham_luong=hl,
                    la_thuoc_ke_don=rx, don_vi_co_so=dvcs, gia_ban_co_so=gb)
        db.add(t); db.flush()
        thuocs[mt] = t
        for idx, (udv, hs, uprice) in enumerate(units):
            db.add(m.DonViQuyDoi(thuoc_id=t.id, ten_don_vi=udv, he_so_quy_doi=hs, gia_ban=uprice, la_don_vi_mac_dinh=(idx == 0)))

    # 5. Lo thuoc & Ton kho lo (da dang trang thai: Can han 20/45/75 ngay, An toan, Het han, Cach ly)
    batches_cfg = [
        # Panadol: Lo gan het han con 8 vien (de test tach lo FEFO khi ban 15 vien!) + Lo an toan 240 vien
        ("T01", "PND-2601", today - timedelta(days=340), today + timedelta(days=25), 1400, "DAT", [(k1.id, 8, 0), (k2.id, 60, 0), (k0.id, 300, 0)]),
        ("T01", "PND-2609", today - timedelta(days=90),  today + timedelta(days=360), 1450, "DAT", [(k1.id, 240, 0), (k2.id, 180, 0), (k0.id, 900, 0)]),
        # Augmentin (Rx): Lo can date 50 ngay + Lo an toan
        ("T02", "AUG-2602", today - timedelta(days=300), today + timedelta(days=50), 12500, "DAT", [(k1.id, 28, 0), (k2.id, 42, 0), (k0.id, 140, 0)]),
        ("T02", "AUG-2610", today - timedelta(days=60),  today + timedelta(days=420), 13000, "DAT", [(k1.id, 70, 0), (k2.id, 56, 0)]),
        # Amoxicillin (Rx)
        ("T03", "AMX-2603", today - timedelta(days=280), today + timedelta(days=80), 900, "DAT", [(k1.id, 120, 0), (k0.id, 500, 0)]),
        # Cetirizine
        ("T04", "CTZ-2604", today - timedelta(days=120), today + timedelta(days=320), 700, "DAT", [(k1.id, 150, 0), (k2.id, 100, 0)]),
        # Efferalgan: 1 lo HET HAN (de test chan ban & tieu huy!) + 1 lo CACH LY + 1 lo DAT
        ("T05", "EFF-2401", today - timedelta(days=750), today - timedelta(days=15), 2200, "HET_HAN", [(k1.id, 32, 0)]),
        ("T05", "EFF-2600", today - timedelta(days=100), today + timedelta(days=250), 2300, "CACH_LY", [(k1.id, 16, 0)]),
        ("T05", "EFF-2611", today - timedelta(days=40),  today + timedelta(days=400), 2350, "DAT", [(k1.id, 80, 0), (k2.id, 64, 0)]),
        # Omeprazole (Rx)
        ("T06", "OMP-2605", today - timedelta(days=200), today + timedelta(days=28), 1100, "DAT", [(k1.id, 56, 0), (k2.id, 84, 0)]),
        # Berberin & Oresol
        ("T07", "BBR-2606", today - timedelta(days=150), today + timedelta(days=300), 280, "DAT", [(k1.id, 300, 0)]),
        ("T08", "ORS-2607", today - timedelta(days=110), today + timedelta(days=290), 1500, "DAT", [(k1.id, 100, 0), (k2.id, 120, 0)]),
    ]
    los = {}
    for mt, solo, nsx, hsd, gv, st, stocks in batches_cfg:
        lo = m.LoThuoc(thuoc_id=thuocs[mt].id, so_lo=solo, ngay_san_xuat=nsx, han_dung=hsd, gia_von=gv, trang_thai=st)
        db.add(lo); db.flush()
        los[solo] = lo
        for kid, sl, gc in stocks:
            db.add(m.TonKhoLo(kho_id=kid, lo_id=lo.id, so_luong=sl, giu_cho=gc))

    # 6. Nha cung cap & Don dat hang mau
    ncc1 = m.NhaCungCap(ma_ncc="NCC01", ten="Công ty CP Dược Hậu Giang (DHG)", ma_so_thue="1800156801", so_dkkd_duoc="GPP-CT-001", lien_he="0292-3891433")
    ncc2 = m.NhaCungCap(ma_ncc="NCC02", ten="Công ty CP Traphaco", ma_so_thue="0100108656", so_dkkd_duoc="GPP-HN-018", lien_he="1800-6612")
    ncc3 = m.NhaCungCap(ma_ncc="NCC03", ten="Sanofi Việt Nam", ma_so_thue="0300478921", so_dkkd_duoc="GPP-HCM-044", lien_he="028-38298526")
    db.add_all([ncc1, ncc2, ncc3]); db.flush()

    po1 = m.DonDatHang(ma_po="PO-2026-001", nha_cung_cap_id=ncc1.id, kho_nhan_id=k1.id, trang_thai="DA_DUYET",
                       ngay_giao_du_kien=today + timedelta(days=2), tong_tien=6500000,
                       nguoi_lap_id=nvs["muahang_tk"].id, nguoi_duyet_id=nvs["quanly_cg"].id, thoi_diem_duyet=datetime.utcnow())
    db.add(po1); db.flush()
    db.add(m.ChiTietDonDat(don_dat_hang_id=po1.id, thuoc_id=thuocs["T03"].id, don_vi_dat="Hộp", he_so_quy_doi=100, so_luong=50, don_gia=130000))

    po2 = m.DonDatHang(ma_po="PO-2026-002", nha_cung_cap_id=ncc2.id, kho_nhan_id=k0.id, trang_thai="CHO_DUYET",
                       ngay_giao_du_kien=today + timedelta(days=5), tong_tien=3060000, nguoi_lap_id=nvs["muahang_tk"].id)
    db.add(po2); db.flush()
    db.add(m.ChiTietDonDat(don_dat_hang_id=po2.id, thuoc_id=thuocs["T04"].id, don_vi_dat="Hộp", he_so_quy_doi=100, so_luong=30, don_gia=102000))

    # 7. Khach hang mau (co di ung hoat chat de demo UC104!)
    kh1 = m.KhachHang(ma_kh="KH001", ho_ten="Lê Thị Hoa", so_dien_thoai="0912345678", ghi_chu_di_ung="Paracetamol", hang_thanh_vien="BAC", tong_diem=120)
    kh2 = m.KhachHang(ma_kh="KH002", ho_ten="Nguyễn Văn An", so_dien_thoai="0987654321", ghi_chu_di_ung="Amoxicillin, Penicillin", hang_thanh_vien="DONG", tong_diem=65)
    kh3 = m.KhachHang(ma_kh="KH003", ho_ten="Trần Minh Tuấn", so_dien_thoai="0909112233", ghi_chu_di_ung="", hang_thanh_vien="VANG", tong_diem=540)
    db.add_all([kh1, kh2, kh3]); db.flush()

    # 8. Ca lam viec dang mo & 2 Hoa don lich su (de Bao cao Doanh thu co so lieu ngay!)
    ca1 = m.CaLamViec(ma_ca="CA-20261213-01", nhan_vien_id=nvs["duocsi_cg"].id, chi_nhanh_id=cn1.id, tien_dau_ca=2000000, trang_thai="DANG_MO")
    db.add(ca1); db.flush()

    hd1 = m.HoaDon(ma_hd="HD-20261212-001", chi_nhanh_id=cn1.id, kho_id=k1.id, nhan_vien_id=nvs["duocsi_cg"].id,
                   ca_lam_viec_id=ca1.id, khach_hang_id=kh3.id, ngay_tao=datetime.utcnow() - timedelta(days=1),
                   phuong_thuc_thanh_toan="CHUYEN_KHOAN", trang_thai="DA_THANH_TOAN",
                   tam_tinh=252000, giam_gia_diem=0, tong_tien=252000)
    db.add(hd1); db.flush()
    db.add(m.ChiTietHoaDon(hoa_don_id=hd1.id, lo_id=los["AUG-2602"].id, so_luong_ban=2, don_vi_ban="Vỉ",
                           so_luong_co_so=14, don_gia=126000, gia_von_don_vi_co_so=12500, thanh_tien=252000))
    db.add(m.DonThuocBacSi(hoa_don_id=hd1.id, ma_don_thuoc="RX-BM-2026-102", ten_bac_si="BS. Nguyễn Minh Quân",
                           co_so_kham="Bệnh viện Bạch Mai", chan_doan="Viêm phế quản cấp", ngay_ke=today - timedelta(days=1)))

    hd2 = m.HoaDon(ma_hd="HD-20261213-001", chi_nhanh_id=cn2.id, kho_id=k2.id, nhan_vien_id=nvs["quanly_cg"].id,
                   ca_lam_viec_id=ca1.id, khach_hang_id=kh2.id, ngay_tao=datetime.utcnow() - timedelta(hours=3),
                   phuong_thuc_thanh_toan="TIEN_MAT", trang_thai="DA_THANH_TOAN",
                   tam_tinh=110000, giam_gia_diem=10000, tong_tien=100000)
    db.add(hd2); db.flush()
    db.add(m.ChiTietHoaDon(hoa_don_id=hd2.id, lo_id=los["CTZ-2604"].id, so_luong_ban=10, don_vi_ban="Vỉ",
                           so_luong_co_so=100, don_gia=11000, gia_von_don_vi_co_so=700, thanh_tien=110000))

    # 9. Phieu dieu chuyen mau (CHO_DUYET co giu cho)
    tk_omp = db.query(m.TonKhoLo).filter_by(kho_id=k1.id, lo_id=los["OMP-2605"].id).first()
    tk_omp.giu_cho = 14
    dc1 = m.PhieuDieuChuyen(ma_phieu="DC-2026-001", kho_nguon_id=k1.id, kho_dich_id=k2.id, trang_thai="CHO_DUYET",
                            ly_do_dieu_chuyen="Điều chuyển lô cận hạn (còn 28 ngày) sang CN Hai Bà Trưng bán nhanh",
                            nguoi_lap_id=nvs["kho_cg"].id)
    db.add(dc1); db.flush()
    db.add(m.ChiTietDieuChuyen(phieu_id=dc1.id, lo_id=los["OMP-2605"].id, so_luong_yeu_cau=14))

    db.add(m.NhatKyHeThong(tai_khoan_id=tks["admin"].id, doi_tuong="HE_THONG", hanh_dong="KHOI_TAO_DU_LIEU",
                           trang_thai_sau="SAN_SANG", ghi_chu="Khởi tạo dữ liệu chuẩn chuỗi nhà thuốc PCMS"))
    db.commit()
