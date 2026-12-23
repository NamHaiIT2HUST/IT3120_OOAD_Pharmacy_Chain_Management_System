import hashlib
import secrets
from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import List, Optional

import bcrypt
from fastapi import FastAPI, Depends, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Base, engine, get_db, SessionLocal
import models as m
from seed import seed_all

Base.metadata.create_all(bind=engine)
with SessionLocal() as _db:
    seed_all(_db)

app = FastAPI(title="PCMS - Pharmacy Chain Management System API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def api_error(status: int, code: str, message: str, details: dict | None = None):
    raise HTTPException(status_code=status, detail={"code": code, "message": message, "details": details or {}})

def hash_token(tok: str) -> str:
    return hashlib.sha256(tok.encode("utf-8")).hexdigest()

def write_audit(db: Session, tai_khoan_id: int, doi_tuong: str, hanh_dong: str,
                doi_tuong_id: int | None = None, truoc: str | None = None,
                sau: str | None = None, ghi_chu: str | None = None):
    db.add(m.NhatKyHeThong(
        tai_khoan_id=tai_khoan_id, doi_tuong=doi_tuong, doi_tuong_id=doi_tuong_id,
        hanh_dong=hanh_dong, trang_thai_truoc=truoc, trang_thai_sau=sau, ghi_chu=ghi_chu
    ))

def get_user_roles_perms(db: Session, tk_id: int):
    role_rows = (
        db.query(m.VaiTro)
        .join(m.TaiKhoanVaiTro, m.TaiKhoanVaiTro.vai_tro_id == m.VaiTro.id)
        .filter(m.TaiKhoanVaiTro.tai_khoan_id == tk_id)
        .all()
    )
    role_ids = [r.id for r in role_rows]
    perm_rows = (
        db.query(m.QuyenHan.ma_quyen)
        .join(m.VaiTroQuyen, m.VaiTroQuyen.quyen_han_id == m.QuyenHan.id)
        .filter(m.VaiTroQuyen.vai_tro_id.in_(role_ids))
        .distinct()
        .all()
    ) if role_ids else []
    return [r.ma_vai_tro for r in role_rows], [p[0] for p in perm_rows]

def get_current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        api_error(401, "ERR_UNAUTHORIZED", "Thiếu mã xác thực phiên đăng nhập.")
    token = authorization.split(" ", 1)[1].strip()
    th = hash_token(token)
    phien = db.query(m.PhienDangNhap).filter_by(token_hash=th).first()
    if not phien or phien.trang_thai != "HIEU_LUC" or phien.het_han < datetime.utcnow():
        api_error(401, "ERR_SESSION_REVOKED", "Phiên đăng nhập đã hết hạn hoặc bị thu hồi do đăng nhập trên thiết bị khác.")
    tk = db.query(m.TaiKhoan).filter_by(id=phien.tai_khoan_id).first()
    if not tk or tk.trang_thai != "HOAT_DONG":
        api_error(403, "ERR_ACCOUNT_LOCKED", "Tài khoản đã bị vô hiệu hóa.")
    roles, perms = get_user_roles_perms(db, tk.id)
    return {"tai_khoan": tk, "nhan_vien": tk.nhan_vien, "roles": roles, "perms": perms, "phien": phien}

def require_perm(perm_code: str):
    def _checker(user=Depends(get_current_user)):
        if "ADMIN" not in user["roles"] and perm_code not in user["perms"]:
            api_error(403, "ERR_FORBIDDEN", f"Tài khoản không có quyền thực hiện thao tác ({perm_code}).")
        return user
    return _checker

# ---------------------------------------------------------------------------
# SCHEMAS
# ---------------------------------------------------------------------------
class LoginReq(BaseModel):
    ten_dang_nhap: str
    mat_khau: str
    thiet_bi: str = "Web Browser"

class CartItemReq(BaseModel):
    thuoc_id: int
    don_vi_ban: str
    so_luong_ban: int = Field(..., gt=0)

class RxInfoReq(BaseModel):
    ma_don_thuoc: str
    ten_bac_si: str
    co_so_kham: str
    chan_doan: str
    anh_don_thuoc: Optional[str] = None

class FefoPreviewReq(BaseModel):
    kho_id: int
    khach_hang_id: Optional[int] = None
    items: List[CartItemReq]

class CheckoutReq(BaseModel):
    kho_id: int
    ca_lam_viec_id: Optional[int] = None
    khach_hang_id: Optional[int] = None
    phuong_thuc_thanh_toan: str = "TIEN_MAT"
    diem_su_dung: int = Field(0, ge=0)
    xac_nhan_di_ung: bool = False
    don_thuoc_rx: Optional[RxInfoReq] = None
    items: List[CartItemReq]

class OpenShiftReq(BaseModel):
    tien_dau_ca: Decimal = Field(0, ge=0)

class CloseShiftReq(BaseModel):
    tien_cuoi_ca: Decimal = Field(..., ge=0)
    ly_do_chenh_lech: Optional[str] = None

class CustomerCreateReq(BaseModel):
    ho_ten: str
    so_dien_thoai: str
    ghi_chu_di_ung: Optional[str] = ""

class SupplierCreateReq(BaseModel):
    ma_ncc: str
    ten: str
    ma_so_thue: Optional[str] = None
    so_dkkd_duoc: Optional[str] = None
    lien_he: Optional[str] = None

class POLineReq(BaseModel):
    thuoc_id: int
    don_vi_dat: str = "Hộp"
    he_so_quy_doi: int = Field(1, gt=0)
    so_luong: int = Field(..., gt=0)
    don_gia: Decimal = Field(..., ge=0)

class POCreateReq(BaseModel):
    nha_cung_cap_id: int
    kho_nhan_id: int
    ngay_giao_du_kien: Optional[date] = None
    lines: List[POLineReq]

class ApproveReq(BaseModel):
    quyet_dinh: str # DUYET | TU_CHOI
    ly_do_tu_choi: Optional[str] = None

class ReceiptLineReq(BaseModel):
    thuoc_id: int
    so_lo: str
    ngay_san_xuat: Optional[date] = None
    han_dung: date
    so_luong_co_so: int = Field(..., gt=0)
    don_gia_von: Decimal = Field(..., ge=0)
    ket_qua_kiem_nghiem: str = "DAT" # DAT | KHONG_DAT
    ly_do_khong_dat: Optional[str] = None

class ReceiptCreateReq(BaseModel):
    don_dat_hang_id: int
    kho_id: int
    ghi_chu: Optional[str] = None
    lines: List[ReceiptLineReq]

class AuditLineReq(BaseModel):
    lo_id: int
    so_thuc_te: int = Field(..., ge=0)
    ly_do: Optional[str] = None

class AuditCreateReq(BaseModel):
    kho_id: int
    lines: List[AuditLineReq]

class TransferLineReq(BaseModel):
    lo_id: int
    so_luong_yeu_cau: int = Field(..., gt=0)

class TransferCreateReq(BaseModel):
    kho_nguon_id: int
    kho_dich_id: int
    ly_do_dieu_chuyen: Optional[str] = None
    lines: List[TransferLineReq]

class TransferReceiveLineReq(BaseModel):
    lo_id: int
    so_luong_nhan: int = Field(..., ge=0)

class TransferReceiveReq(BaseModel):
    lines: List[TransferReceiveLineReq]
    bien_ban_doi_soat: Optional[str] = None

class DisposalLineReq(BaseModel):
    lo_id: int
    so_luong: int = Field(..., gt=0)
    ly_do: str

class DisposalCreateReq(BaseModel):
    kho_id: int
    lines: List[DisposalLineReq]

class UserCreateReq(BaseModel):
    ma_nv: str
    ho_ten: str
    chi_nhanh_id: int
    so_dien_thoai: Optional[str] = None
    ten_dang_nhap: str
    mat_khau: str
    vai_tro_id: int

class RolePermsUpdateReq(BaseModel):
    permission_codes: List[str]

# ---------------------------------------------------------------------------
# CORE FEFO & ALLERGY HELPERS
# ---------------------------------------------------------------------------
def check_allergy_conflicts(db: Session, khach_hang_id: Optional[int], thuoc_ids: List[int]) -> List[dict]:
    if not khach_hang_id:
        return []
    kh = db.query(m.KhachHang).filter_by(id=khach_hang_id).first()
    if not kh or not kh.ghi_chu_di_ung:
        return []
    allergens = [a.strip().lower() for a in kh.ghi_chu_di_ung.split(",") if a.strip()]
    if not allergens:
        return []
    conflicts = []
    drugs = db.query(m.Thuoc).filter(m.Thuoc.id.in_(thuoc_ids)).all()
    for d in drugs:
        hc_lower = (d.hoat_chat or "").lower()
        for al in allergens:
            if al in hc_lower:
                conflicts.append({"thuoc_id": d.id, "ten_thuoc": d.ten, "hoat_chat": d.hoat_chat, "di_ung_khop": al})
    return conflicts

def compute_fefo_plan(db: Session, kho_id: int, items: List[CartItemReq]):
    today = date.today()
    allocations = []
    has_rx = False
    tam_tinh = Decimal(0)

    for item in items:
        thuoc = db.query(m.Thuoc).filter_by(id=item.thuoc_id).first()
        if not thuoc:
            api_error(404, "ERR_NOT_FOUND", f"Không tìm thấy thuốc id={item.thuoc_id}.")
        if thuoc.la_thuoc_ke_don:
            has_rx = True
        dv = db.query(m.DonViQuyDoi).filter_by(thuoc_id=thuoc.id, ten_don_vi=item.don_vi_ban).first()
        if not dv:
            api_error(400, "ERR_VALIDATION", f"Đơn vị bán '{item.don_vi_ban}' không hợp lệ cho {thuoc.ten}.")

        qty_base_needed = item.so_luong_ban * dv.he_so_quy_doi
        unit_price_base = Decimal(dv.gia_ban) / Decimal(dv.he_so_quy_doi)
        tam_tinh += Decimal(dv.gia_ban) * Decimal(item.so_luong_ban)

        # Eligible batches: trang_thai == DAT, han_dung > today, (so_luong - giu_cho) > 0, ORDER BY han_dung ASC
        rows = (
            db.query(m.TonKhoLo, m.LoThuoc)
            .join(m.LoThuoc, m.LoThuoc.id == m.TonKhoLo.lo_id)
            .filter(
                m.TonKhoLo.kho_id == kho_id,
                m.LoThuoc.thuoc_id == thuoc.id,
                m.LoThuoc.trang_thai == "DAT",
                m.LoThuoc.han_dung > today,
            )
            .order_by(m.LoThuoc.han_dung.asc(), m.LoThuoc.id.asc())
            .all()
        )
        rem = qty_base_needed
        for tk_lo, lo in rows:
            avail = tk_lo.so_luong - tk_lo.giu_cho
            if avail <= 0:
                continue
            take = min(avail, rem)
            allocations.append({
                "thuoc_id": thuoc.id,
                "ten_thuoc": thuoc.ten,
                "la_thuoc_ke_don": thuoc.la_thuoc_ke_don,
                "lo_id": lo.id,
                "so_lo": lo.so_lo,
                "han_dung": lo.han_dung.isoformat(),
                "don_vi_ban": item.don_vi_ban,
                "so_luong_ban": item.so_luong_ban,
                "so_luong_co_so": take,
                "don_gia": float(dv.gia_ban),
                "gia_von_don_vi_co_so": float(lo.gia_von),
                "thanh_tien": float(unit_price_base * Decimal(take)),
            })
            rem -= take
            if rem == 0:
                break
        if rem > 0:
            api_error(409, "ERR_INSUFFICIENT_STOCK",
                      f"Không đủ tồn khả dụng từ các lô đạt & còn hạn cho '{thuoc.ten}' (thiếu {rem} {thuoc.don_vi_co_so}).")
    return allocations, has_rx, tam_tinh

# ---------------------------------------------------------------------------
# 1. AUTH & META ENDPOINTS
# ---------------------------------------------------------------------------
@app.get("/api/v1/health")
def health():
    return {"status": "ok", "system": "PCMS v2.0"}

@app.get("/api/v1/meta/warehouses")
def list_warehouses(db: Session = Depends(get_db)):
    khos = db.query(m.KhoHang).all()
    cns = db.query(m.ChiNhanh).all()
    return {
        "chi_nhanhs": [{"id": c.id, "ma": c.ma_chi_nhanh, "ten": c.ten, "dia_chi": c.dia_chi} for c in cns],
        "kho_hangs": [{"id": k.id, "ma": k.ma_kho, "ten": k.ten, "chi_nhanh_id": k.chi_nhanh_id} for k in khos],
    }

@app.post("/api/v1/auth/login")
def login(req: LoginReq, db: Session = Depends(get_db)):
    tk = db.query(m.TaiKhoan).filter_by(ten_dang_nhap=req.ten_dang_nhap).first()
    if not tk or not bcrypt.checkpw(req.mat_khau.encode("utf-8"), tk.mat_khau_bam.encode("utf-8")):
        api_error(401, "ERR_INVALID_CREDENTIALS", "Tên đăng nhập hoặc mật khẩu không đúng.")
    if tk.trang_thai != "HOAT_DONG":
        api_error(403, "ERR_ACCOUNT_LOCKED", "Tài khoản đã bị vô hiệu hóa.")

    # BR20: Revoke all existing active sessions for this account
    now = datetime.utcnow()
    active_sessions = db.query(m.PhienDangNhap).filter_by(tai_khoan_id=tk.id, trang_thai="HIEU_LUC").all()
    for s in active_sessions:
        s.trang_thai = "DA_THU_HOI"
        s.ket_thuc = now

    raw_token = secrets.token_urlsafe(32)
    phien = m.PhienDangNhap(
        tai_khoan_id=tk.id, token_hash=hash_token(raw_token), thiet_bi=req.thiet_bi,
        bat_dau=now, het_han=now + timedelta(hours=8), trang_thai="HIEU_LUC"
    )
    db.add(phien)
    write_audit(db, tk.id, "TAI_KHOAN", "DANG_NHAP", tk.id, sau="HIEU_LUC", ghi_chu=f"Thiết bị: {req.thiet_bi}")
    db.commit()

    roles, perms = get_user_roles_perms(db, tk.id)
    kho = db.query(m.KhoHang).filter_by(chi_nhanh_id=tk.nhan_vien.chi_nhanh_id).first()
    return {
        "access_token": raw_token,
        "token_type": "bearer",
        "user": {
            "tai_khoan_id": tk.id, "nhan_vien_id": tk.nhan_vien.id,
            "ho_ten": tk.nhan_vien.ho_ten, "ten_dang_nhap": tk.ten_dang_nhap,
            "chi_nhanh_id": tk.nhan_vien.chi_nhanh_id, "kho_id": kho.id if kho else 1,
            "roles": roles, "permissions": perms,
        },
    }

@app.post("/api/v1/auth/logout")
def logout(user=Depends(get_current_user), db: Session = Depends(get_db)):
    user["phien"].trang_thai = "DA_THU_HOI"
    user["phien"].ket_thuc = datetime.utcnow()
    write_audit(db, user["tai_khoan"].id, "TAI_KHOAN", "DANG_XUAT", user["tai_khoan"].id)
    db.commit()
    return {"message": "Đã đăng xuất thành công."}

@app.get("/api/v1/auth/me")
def me(user=Depends(get_current_user), db: Session = Depends(get_db)):
    tk = user["tai_khoan"]
    kho = db.query(m.KhoHang).filter_by(chi_nhanh_id=tk.nhan_vien.chi_nhanh_id).first()
    return {
        "tai_khoan_id": tk.id, "nhan_vien_id": tk.nhan_vien.id,
        "ho_ten": tk.nhan_vien.ho_ten, "ten_dang_nhap": tk.ten_dang_nhap,
        "chi_nhanh_id": tk.nhan_vien.chi_nhanh_id, "kho_id": kho.id if kho else 1,
        "roles": user["roles"], "permissions": user["perms"],
    }

# ---------------------------------------------------------------------------
# 2. POS, SHIFTS & CUSTOMERS (UC101 - UC105)
# ---------------------------------------------------------------------------
@app.get("/api/v1/pos/drugs")
def search_pos_drugs(kho_id: int = Query(2), q: str = Query(""), user=Depends(require_perm("POS_SELL")), db: Session = Depends(get_db)):
    today = date.today()
    query = db.query(m.Thuoc)
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter((m.Thuoc.ten.ilike(like)) | (m.Thuoc.ma_vach.ilike(like)) | (m.Thuoc.hoat_chat.ilike(like)) | (m.Thuoc.ma_thuoc.ilike(like)))
    drugs = query.all()
    out = []
    for d in drugs:
        batches = (
            db.query(m.TonKhoLo, m.LoThuoc)
            .join(m.LoThuoc, m.LoThuoc.id == m.TonKhoLo.lo_id)
            .filter(m.TonKhoLo.kho_id == kho_id, m.LoThuoc.thuoc_id == d.id,
                    m.LoThuoc.trang_thai == "DAT", m.LoThuoc.han_dung > today)
            .order_by(m.LoThuoc.han_dung.asc()).all()
        )
        avail_base = sum(max(0, t.so_luong - t.giu_cho) for t, _ in batches)
        fefo_lot = batches[0][1] if batches else None
        out.append({
            "id": d.id, "ma_thuoc": d.ma_thuoc, "ma_vach": d.ma_vach, "ten": d.ten,
            "hoat_chat": d.hoat_chat, "ham_luong": d.ham_luong, "la_thuoc_ke_don": d.la_thuoc_ke_don,
            "don_vi_co_so": d.don_vi_co_so, "ton_kha_dung_co_so": avail_base,
            "fefo_so_lo": fefo_lot.so_lo if fefo_lot else None,
            "fefo_han_dung": fefo_lot.han_dung.isoformat() if fefo_lot else None,
            "don_vis": [{"ten_don_vi": u.ten_don_vi, "he_so_quy_doi": u.he_so_quy_doi, "gia_ban": float(u.gia_ban)} for u in d.don_vi_quy_dois],
        })
    return out

@app.post("/api/v1/pos/fefo-preview")
def fefo_preview(req: FefoPreviewReq, user=Depends(require_perm("POS_SELL")), db: Session = Depends(get_db)):
    allocs, has_rx, tam_tinh = compute_fefo_plan(db, req.kho_id, req.items)
    conflicts = check_allergy_conflicts(db, req.khach_hang_id, [i.thuoc_id for i in req.items])
    return {"allocations": allocs, "yeu_cau_don_rx": has_rx, "tam_tinh": float(tam_tinh), "canh_bao_di_ung": conflicts}

@app.post("/api/v1/pos/checkout", status_code=201)
def pos_checkout(req: CheckoutReq, idempotency_key: Optional[str] = Header(None, alias="Idempotency-Key"),
                 user=Depends(require_perm("POS_SELL")), db: Session = Depends(get_db)):
    if not req.items:
        api_error(400, "ERR_VALIDATION", "Giỏ hàng không được để trống.")
    if idempotency_key:
        existed = db.query(m.HoaDon).filter_by(idempotency_key=idempotency_key).first()
        if existed:
            return {"ma_hd": existed.ma_hd, "hoa_don_id": existed.id, "tong_tien": float(existed.tong_tien), "idempotent_replay": True}

    allocs, has_rx, tam_tinh = compute_fefo_plan(db, req.kho_id, req.items)
    if has_rx:
        if not req.don_thuoc_rx or not all([req.don_thuoc_rx.ma_don_thuoc.strip(), req.don_thuoc_rx.ten_bac_si.strip(),
                                            req.don_thuoc_rx.co_so_kham.strip(), req.don_thuoc_rx.chan_doan.strip()]):
            api_error(422, "ERR_RX_REQUIRED", "Giỏ hàng chứa thuốc kê đơn (Rx), bắt buộc nhập đầy đủ thông tin bác sĩ, cơ sở khám và chẩn đoán (BR07).")

    conflicts = check_allergy_conflicts(db, req.khach_hang_id, [i.thuoc_id for i in req.items])
    if conflicts and not req.xac_nhan_di_ung:
        api_error(422, "ERR_ALLERGY_CONFLICT", "Phát hiện thuốc trùng hoạt chất dị ứng của khách hàng!", {"conflicts": conflicts})

    # Shift check
    ca = db.query(m.CaLamViec).filter_by(id=req.ca_lam_viec_id, trang_thai="DANG_MO").first() if req.ca_lam_viec_id else \
         db.query(m.CaLamViec).filter_by(trang_thai="DANG_MO").first()
    if not ca:
        api_error(409, "ERR_NO_OPEN_SHIFT", "Chưa có ca làm việc nào đang mở.")

    # Loyalty points validation (BR10: 1 point = 1,000 VND, max 30% of tam_tinh)
    giam_gia = Decimal(0)
    kh = db.query(m.KhachHang).filter_by(id=req.khach_hang_id).first() if req.khach_hang_id else None
    if req.diem_su_dung > 0:
        if not kh:
            api_error(400, "ERR_VALIDATION", "Cần chọn khách hàng thành viên để sử dụng điểm.")
        if req.diem_su_dung > kh.tong_diem:
            api_error(400, "ERR_VALIDATION", f"Điểm sử dụng ({req.diem_su_dung}) vượt số dư hiện có ({kh.tong_diem}).")
        max_discount = tam_tinh * Decimal("0.30")
        giam_gia = Decimal(req.diem_su_dung) * Decimal(1000)
        if giam_gia > max_discount:
            api_error(400, "ERR_VALIDATION", "Số điểm đổi không được vượt quá 30% giá trị hóa đơn.")

    tong_tien = max(Decimal(0), tam_tinh - giam_gia)
    kho = db.query(m.KhoHang).filter_by(id=req.kho_id).first()
    ma_hd = f"HD-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2).upper()}"
    hd = m.HoaDon(
        ma_hd=ma_hd, chi_nhanh_id=kho.chi_nhanh_id or 1, kho_id=kho.id,
        nhan_vien_id=user["nhan_vien"].id, ca_lam_viec_id=ca.id, khach_hang_id=kh.id if kh else None,
        phuong_thuc_thanh_toan=req.phuong_thuc_thanh_toan, trang_thai="DA_THANH_TOAN",
        tam_tinh=tam_tinh, giam_gia_diem=giam_gia, tong_tien=tong_tien, idempotency_key=idempotency_key
    )
    db.add(hd); db.flush()

    for al in allocs:
        tk_lo = db.query(m.TonKhoLo).filter_by(kho_id=kho.id, lo_id=al["lo_id"]).first()
        if tk_lo.so_luong - tk_lo.giu_cho < al["so_luong_co_so"]:
            db.rollback()
            api_error(409, "ERR_INSUFFICIENT_STOCK", "Tồn kho thay đổi đồng thời, không đủ số lượng khả dụng.")
        tk_lo.so_luong -= al["so_luong_co_so"]
        db.add(m.ChiTietHoaDon(
            hoa_don_id=hd.id, lo_id=al["lo_id"], so_luong_ban=al["so_luong_ban"], don_vi_ban=al["don_vi_ban"],
            so_luong_co_so=al["so_luong_co_so"], don_gia=al["don_gia"],
            gia_von_don_vi_co_so=al["gia_von_don_vi_co_so"], thanh_tien=al["thanh_tien"]
        ))

    if has_rx and req.don_thuoc_rx:
        db.add(m.DonThuocBacSi(
            hoa_don_id=hd.id, ma_don_thuoc=req.don_thuoc_rx.ma_don_thuoc, ten_bac_si=req.don_thuoc_rx.ten_bac_si,
            co_so_kham=req.don_thuoc_rx.co_so_kham, chan_doan=req.don_thuoc_rx.chan_doan,
            ngay_ke=date.today(), anh_don_thuoc=req.don_thuoc_rx.anh_don_thuoc
        ))

    diem_tich = 0
    if kh:
        if req.diem_su_dung > 0:
            kh.tong_diem -= req.diem_su_dung
            db.add(m.GiaoDichDiem(khach_hang_id=kh.id, hoa_don_id=hd.id, diem_thay_doi=-req.diem_su_dung, ghi_chu=f"Đổi điểm cho {ma_hd}"))
        diem_tich = int(tong_tien // Decimal(10000))
        if diem_tich > 0:
            kh.tong_diem += diem_tich
            db.add(m.GiaoDichDiem(khach_hang_id=kh.id, hoa_don_id=hd.id, diem_thay_doi=diem_tich, ghi_chu=f"Tích điểm từ {ma_hd}"))
        kh.hang_thanh_vien = "VANG" if kh.tong_diem >= 2000 else ("BAC" if kh.tong_diem >= 500 else "DONG")

    write_audit(db, user["tai_khoan"].id, "HOA_DON", "THANH_TOAN_POS", hd.id, sau="DA_THANH_TOAN", ghi_chu=f"{ma_hd} - {float(tong_tien):,.0f} VND")
    db.commit()
    return {
        "hoa_don_id": hd.id, "ma_hd": ma_hd, "trang_thai": hd.trang_thai,
        "tam_tinh": float(tam_tinh), "giam_gia_diem": float(giam_gia), "tong_tien": float(tong_tien),
        "diem_tich": diem_tich, "allocations": allocs,
    }

@app.get("/api/v1/pos/shifts/current")
def current_shift(user=Depends(require_perm("POS_SHIFT")), db: Session = Depends(get_db)):
    ca = db.query(m.CaLamViec).filter_by(trang_thai="DANG_MO").order_by(m.CaLamViec.id.desc()).first()
    if not ca:
        return {"shift": None}
    hds = db.query(m.HoaDon).filter_by(ca_lam_viec_id=ca.id, trang_thai="DA_THANH_TOAN").all()
    cash_sales = sum(Decimal(h.tong_tien) for h in hds if h.phuong_thuc_thanh_toan == "TIEN_MAT")
    return {
        "shift": {
            "id": ca.id, "ma_ca": ca.ma_ca, "tien_dau_ca": float(ca.tien_dau_ca),
            "doanh_thu_tien_mat": float(cash_sales), "tien_du_kien": float(Decimal(ca.tien_dau_ca) + cash_sales),
            "so_hoa_don": len(hds), "trang_thai": ca.trang_thai,
        }
    }

@app.post("/api/v1/pos/shifts/open", status_code=201)
def open_shift(req: OpenShiftReq, user=Depends(require_perm("POS_SHIFT")), db: Session = Depends(get_db)):
    ca = m.CaLamViec(
        ma_ca=f"CA-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}",
        nhan_vien_id=user["nhan_vien"].id, chi_nhanh_id=user["nhan_vien"].chi_nhanh_id,
        tien_dau_ca=req.tien_dau_ca, trang_thai="DANG_MO"
    )
    db.add(ca); db.commit()
    return {"id": ca.id, "ma_ca": ca.ma_ca, "tien_dau_ca": float(ca.tien_dau_ca), "trang_thai": ca.trang_thai}

@app.post("/api/v1/pos/shifts/{shift_id}/close")
def close_shift(shift_id: int, req: CloseShiftReq, user=Depends(require_perm("POS_SHIFT")), db: Session = Depends(get_db)):
    ca = db.query(m.CaLamViec).filter_by(id=shift_id).first()
    if not ca or ca.trang_thai != "DANG_MO":
        api_error(409, "ERR_INVALID_STATE", "Ca làm việc không ở trạng thái đang mở.")
    hds = db.query(m.HoaDon).filter_by(ca_lam_viec_id=ca.id, trang_thai="DA_THANH_TOAN").all()
    expected = Decimal(ca.tien_dau_ca) + sum((Decimal(h.tong_tien) for h in hds if h.phuong_thuc_thanh_toan == "TIEN_MAT"), Decimal(0))
    diff = req.tien_cuoi_ca - expected
    if diff != 0 and not (req.ly_do_chenh_lech and req.ly_do_chenh_lech.strip()):
        api_error(400, "ERR_VALIDATION", "Tiền thực đếm chênh lệch so với dự kiến, bắt buộc nhập lý do giải trình (BR11).")
    ca.tien_du_kien = expected; ca.tien_cuoi_ca = req.tien_cuoi_ca; ca.chenh_lech = diff
    ca.ly_do_chenh_lech = req.ly_do_chenh_lech; ca.dong_ca = datetime.utcnow(); ca.trang_thai = "DA_CHOT"
    write_audit(db, user["tai_khoan"].id, "CA_LAM_VIEC", "CHOT_CA", ca.id, "DANG_MO", "DA_CHOT", f"Chênh lệch: {float(diff):,.0f}")
    db.commit()
    return {"id": ca.id, "trang_thai": ca.trang_thai, "tien_du_kien": float(expected), "chenh_lech": float(diff)}

@app.get("/api/v1/customers")
def list_customers(phone: str = Query(""), user=Depends(require_perm("CUSTOMER_MANAGE")), db: Session = Depends(get_db)):
    q = db.query(m.KhachHang)
    if phone.strip():
        q = q.filter((m.KhachHang.so_dien_thoai.ilike(f"%{phone.strip()}%")) | (m.KhachHang.ho_ten.ilike(f"%{phone.strip()}%")))
    return [
        {"id": k.id, "ma_kh": k.ma_kh, "ho_ten": k.ho_ten, "so_dien_thoai": k.so_dien_thoai,
         "ghi_chu_di_ung": k.ghi_chu_di_ung or "", "hang_thanh_vien": k.hang_thanh_vien, "tong_diem": k.tong_diem}
        for k in q.all()
    ]

@app.post("/api/v1/customers", status_code=201)
def create_customer(req: CustomerCreateReq, user=Depends(require_perm("CUSTOMER_MANAGE")), db: Session = Depends(get_db)):
    if db.query(m.KhachHang).filter_by(so_dien_thoai=req.so_dien_thoai).first():
        api_error(409, "ERR_DUPLICATE", "Số điện thoại khách hàng đã tồn tại.")
    kh = m.KhachHang(ma_kh=f"KH-{secrets.token_hex(3).upper()}", ho_ten=req.ho_ten,
                     so_dien_thoai=req.so_dien_thoai, ghi_chu_di_ung=req.ghi_chu_di_ung)
    db.add(kh); db.commit()
    return {"id": kh.id, "ma_kh": kh.ma_kh, "ho_ten": kh.ho_ten}

# ---------------------------------------------------------------------------
# 3. PROCUREMENT: SUPPLIERS, PO & GRN RECEIPT (UC201 - UC205)
# ---------------------------------------------------------------------------
@app.get("/api/v1/procurement/suppliers")
def list_suppliers(user=Depends(get_current_user), db: Session = Depends(get_db)):
    return [{"id": s.id, "ma_ncc": s.ma_ncc, "ten": s.ten, "ma_so_thue": s.ma_so_thue, "so_dkkd_duoc": s.so_dkkd_duoc, "lien_he": s.lien_he, "trang_thai": s.trang_thai}
            for s in db.query(m.NhaCungCap).all()]

@app.post("/api/v1/procurement/suppliers", status_code=201)
def create_supplier(req: SupplierCreateReq, user=Depends(require_perm("PO_CREATE")), db: Session = Depends(get_db)):
    if db.query(m.NhaCungCap).filter_by(ma_ncc=req.ma_ncc).first():
        api_error(409, "ERR_DUPLICATE", "Mã nhà cung cấp đã tồn tại.")
    s = m.NhaCungCap(**req.model_dump())
    db.add(s); db.commit()
    return {"id": s.id, "ma_ncc": s.ma_ncc, "ten": s.ten}

@app.get("/api/v1/procurement/pos")
def list_pos(user=Depends(get_current_user), db: Session = Depends(get_db)):
    pos = db.query(m.DonDatHang).order_by(m.DonDatHang.id.desc()).all()
    return [
        {
            "id": p.id, "ma_po": p.ma_po, "nha_cung_cap": p.nha_cung_cap.ten, "kho_nhan_id": p.kho_nhan_id,
            "trang_thai": p.trang_thai, "tong_tien": float(p.tong_tien), "ngay_tao": p.ngay_tao.isoformat(),
            "ly_do_tu_choi": p.ly_do_tu_choi,
            "lines": [{"thuoc_id": c.thuoc_id, "ten_thuoc": c.thuoc.ten, "don_vi_dat": c.don_vi_dat,
                       "he_so_quy_doi": c.he_so_quy_doi, "so_luong": c.so_luong, "don_gia": float(c.don_gia)} for c in p.chi_tiets]
        } for p in pos
    ]

@app.post("/api/v1/procurement/pos", status_code=201)
def create_po(req: POCreateReq, user=Depends(require_perm("PO_CREATE")), db: Session = Depends(get_db)):
    if not req.lines:
        api_error(400, "ERR_VALIDATION", "Đơn đặt hàng phải có ít nhất một dòng thuốc (BR13).")
    ncc = db.query(m.NhaCungCap).filter_by(id=req.nha_cung_cap_id).first()
    if not ncc or ncc.trang_thai != "HOAT_DONG":
        api_error(400, "ERR_VALIDATION", "Nhà cung cấp không hợp lệ hoặc đã ngừng hợp tác.")
    tong = sum(Decimal(l.so_luong) * Decimal(l.don_gia) for l in req.lines)
    po = m.DonDatHang(
        ma_po=f"PO-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}",
        nha_cung_cap_id=ncc.id, kho_nhan_id=req.kho_nhan_id, trang_thai="CHO_DUYET",
        ngay_giao_du_kien=req.ngay_giao_du_kien, tong_tien=tong, nguoi_lap_id=user["nhan_vien"].id
    )
    db.add(po); db.flush()
    for l in req.lines:
        db.add(m.ChiTietDonDat(don_dat_hang_id=po.id, **l.model_dump()))
    write_audit(db, user["tai_khoan"].id, "DON_DAT_HANG", "TAO_PO", po.id, sau="CHO_DUYET")
    db.commit()
    return {"id": po.id, "ma_po": po.ma_po, "trang_thai": po.trang_thai, "tong_tien": float(tong)}

@app.patch("/api/v1/procurement/pos/{po_id}/approve")
def approve_po(po_id: int, req: ApproveReq, user=Depends(require_perm("PO_APPROVE")), db: Session = Depends(get_db)):
    po = db.query(m.DonDatHang).filter_by(id=po_id).first()
    if not po or po.trang_thai != "CHO_DUYET":
        api_error(409, "ERR_INVALID_STATE", "Đơn đặt hàng không ở trạng thái Chờ duyệt.")
    if req.quyet_dinh == "TU_CHOI":
        if not (req.ly_do_tu_choi and req.ly_do_tu_choi.strip()):
            api_error(400, "ERR_VALIDATION", "Bắt buộc nhập lý do khi từ chối đơn đặt hàng (BR14).")
        po.trang_thai = "TU_CHOI"; po.ly_do_tu_choi = req.ly_do_tu_choi
    elif req.quyet_dinh in ("DUYET", "DA_DUYET"):
        po.trang_thai = "DA_DUYET"
    else:
        api_error(400, "ERR_VALIDATION", "Quyết định phải là DUYET hoặc TU_CHOI.")
    po.nguoi_duyet_id = user["nhan_vien"].id; po.thoi_diem_duyet = datetime.utcnow()
    write_audit(db, user["tai_khoan"].id, "DON_DAT_HANG", f"PO_{po.trang_thai}", po.id, "CHO_DUYET", po.trang_thai)
    db.commit()
    return {"id": po.id, "ma_po": po.ma_po, "trang_thai": po.trang_thai}

@app.post("/api/v1/procurement/receipts", status_code=201)
def create_receipt(req: ReceiptCreateReq, user=Depends(require_perm("RECEIPT_CREATE")), db: Session = Depends(get_db)):
    po = db.query(m.DonDatHang).filter_by(id=req.don_dat_hang_id).first()
    if not po or po.trang_thai != "DA_DUYET":
        api_error(409, "ERR_INVALID_STATE", "Chỉ được tiếp nhận hàng từ đơn đặt hàng đã duyệt (BR14).")
    pn = m.PhieuNhapKho(
        ma_pn=f"PN-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2).upper()}",
        don_dat_hang_id=po.id, kho_id=req.kho_id, nguoi_nhan_id=user["nhan_vien"].id, ghi_chu=req.ghi_chu
    )
    db.add(pn); db.flush()
    created_batches = []
    for l in req.lines:
        is_ok = (l.ket_qua_kiem_nghiem == "DAT") and (l.han_dung > date.today())
        lo_status = "DAT" if is_ok else "CACH_LY"
        lo = db.query(m.LoThuoc).filter_by(thuoc_id=l.thuoc_id, so_lo=l.so_lo).first()
        if not lo:
            lo = m.LoThuoc(thuoc_id=l.thuoc_id, so_lo=l.so_lo, ngay_san_xuat=l.ngay_san_xuat,
                           han_dung=l.han_dung, gia_von=l.don_gia_von, trang_thai=lo_status)
            db.add(lo); db.flush()
        else:
            lo.trang_thai = lo_status
        db.add(m.ChiTietPhieuNhap(
            phieu_nhap_id=pn.id, lo_id=lo.id, so_luong_co_so=l.so_luong_co_so, don_gia_von=l.don_gia_von,
            ket_qua_kiem_nghiem="DAT" if is_ok else "KHONG_DAT", ly_do_khong_dat=l.ly_do_khong_dat
        ))
        tk = db.query(m.TonKhoLo).filter_by(kho_id=req.kho_id, lo_id=lo.id).first()
        if is_ok:
            if not tk:
                db.add(m.TonKhoLo(kho_id=req.kho_id, lo_id=lo.id, so_luong=l.so_luong_co_so, giu_cho=0))
            else:
                tk.so_luong += l.so_luong_co_so
        else:
            if not tk:
                db.add(m.TonKhoLo(kho_id=req.kho_id, lo_id=lo.id, so_luong=l.so_luong_co_so, giu_cho=0))
        created_batches.append({"lo_id": lo.id, "so_lo": lo.so_lo, "trang_thai": lo_status, "so_luong_co_so": l.so_luong_co_so})

    write_audit(db, user["tai_khoan"].id, "PHIEU_NHAP_KHO", "NHAP_LO", pn.id, sau="DA_XAC_NHAN", ghi_chu=pn.ma_pn)
    db.commit()
    return {"id": pn.id, "ma_pn": pn.ma_pn, "batches": created_batches}

@app.get("/api/v1/procurement/receipts")
def list_receipts(user=Depends(get_current_user), db: Session = Depends(get_db)):
    pns = db.query(m.PhieuNhapKho).order_by(m.PhieuNhapKho.id.desc()).all()
    return [
        {"id": p.id, "ma_pn": p.ma_pn, "don_dat_hang_id": p.don_dat_hang_id, "kho_id": p.kho_id,
         "ngay_nhan": p.ngay_nhan.isoformat(),
         "lines": [{"so_lo": c.lo.so_lo, "thuoc": c.lo.thuoc.ten, "so_luong_co_so": c.so_luong_co_so, "ket_qua": c.ket_qua_kiem_nghiem} for c in p.chi_tiets]}
        for p in pns
    ]

# ---------------------------------------------------------------------------
# 4. INVENTORY, AUDITS, TRANSFERS & DISPOSALS (UC301 - UC305)
# ---------------------------------------------------------------------------
@app.get("/api/v1/inventory/batches")
def list_batches(kho_id: Optional[int] = Query(None), max_days: Optional[int] = Query(None),
                 q: str = Query(""), user=Depends(require_perm("INVENTORY_VIEW")), db: Session = Depends(get_db)):
    today = date.today()
    qry = db.query(m.TonKhoLo, m.LoThuoc, m.Thuoc, m.KhoHang).join(m.LoThuoc, m.LoThuoc.id == m.TonKhoLo.lo_id) \
            .join(m.Thuoc, m.Thuoc.id == m.LoThuoc.thuoc_id).join(m.KhoHang, m.KhoHang.id == m.TonKhoLo.kho_id)
    if kho_id:
        qry = qry.filter(m.TonKhoLo.kho_id == kho_id)
    if q.strip():
        like = f"%{q.strip()}%"
        qry = qry.filter((m.Thuoc.ten.ilike(like)) | (m.LoThuoc.so_lo.ilike(like)))
    rows = qry.order_by(m.LoThuoc.han_dung.asc()).all()
    res = []
    for tk, lo, th, kh in rows:
        days_left = (lo.han_dung - today).days
        if max_days is not None and days_left > max_days:
            continue
        sellable = (lo.trang_thai == "DAT" and days_left > 0)
        kha_dung = max(0, tk.so_luong - tk.giu_cho) if sellable else 0
        res.append({
            "kho_id": kh.id, "ten_kho": kh.ten, "lo_id": lo.id, "thuoc_id": th.id, "ten_thuoc": th.ten,
            "don_vi_co_so": th.don_vi_co_so, "so_lo": lo.so_lo, "han_dung": lo.han_dung.isoformat(),
            "so_ngay_con_lai": days_left, "trang_thai_lo": lo.trang_thai,
            "so_luong": tk.so_luong, "giu_cho": tk.giu_cho, "kha_dung": kha_dung, "gia_von": float(lo.gia_von)
        })
    return res

@app.get("/api/v1/inventory/audits")
def list_audits(user=Depends(require_perm("INVENTORY_VIEW")), db: Session = Depends(get_db)):
    bbs = db.query(m.BienBanKiemKe).order_by(m.BienBanKiemKe.id.desc()).all()
    return [
        {"id": b.id, "ma_bb": b.ma_bb, "kho_id": b.kho_id, "ngay_kiem": b.ngay_kiem.isoformat(), "trang_thai": b.trang_thai,
         "lines": [{"lo_id": c.lo_id, "so_lo": c.lo.so_lo, "ten_thuoc": c.lo.thuoc.ten, "so_he_thong": c.so_he_thong,
                    "so_thuc_te": c.so_thuc_te, "chenh_lech": c.chenh_lech, "ly_do": c.ly_do} for c in b.chi_tiets]}
        for b in bbs
    ]

@app.post("/api/v1/inventory/audits", status_code=201)
def create_audit(req: AuditCreateReq, user=Depends(require_perm("AUDIT_CREATE")), db: Session = Depends(get_db)):
    bb = m.BienBanKiemKe(ma_bb=f"KK-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2).upper()}",
                         kho_id=req.kho_id, trang_thai="CHO_DUYET", nguoi_lap_id=user["nhan_vien"].id)
    db.add(bb); db.flush()
    for l in req.lines:
        tk = db.query(m.TonKhoLo).filter_by(kho_id=req.kho_id, lo_id=l.lo_id).first()
        if not tk:
            api_error(404, "ERR_NOT_FOUND", f"Không tìm thấy tồn kho cho lô id={l.lo_id}.")
        diff = l.so_thuc_te - tk.so_luong
        if diff != 0 and not (l.ly_do and l.ly_do.strip()):
            db.rollback()
            api_error(400, "ERR_VALIDATION", "Dòng kiểm kê có chênh lệch bắt buộc phải nhập lý do (BR16).")
        db.add(m.ChiTietKiemKe(bien_ban_id=bb.id, lo_id=l.lo_id, so_he_thong=tk.so_luong,
                               so_thuc_te=l.so_thuc_te, chenh_lech=diff, ly_do=l.ly_do))
    write_audit(db, user["tai_khoan"].id, "BIEN_BAN_KIEM_KE", "LAP_KIEM_KE", bb.id, sau="CHO_DUYET")
    db.commit()
    return {"id": bb.id, "ma_bb": bb.ma_bb, "trang_thai": bb.trang_thai}

@app.patch("/api/v1/inventory/audits/{audit_id}/approve")
def approve_audit(audit_id: int, user=Depends(require_perm("AUDIT_APPROVE")), db: Session = Depends(get_db)):
    bb = db.query(m.BienBanKiemKe).filter_by(id=audit_id).first()
    if not bb or bb.trang_thai != "CHO_DUYET":
        api_error(409, "ERR_INVALID_STATE", "Biên bản kiểm kê không ở trạng thái Chờ duyệt.")
    for c in bb.chi_tiets:
        tk = db.query(m.TonKhoLo).filter_by(kho_id=bb.kho_id, lo_id=c.lo_id).first()
        if c.so_thuc_te < tk.giu_cho:
            api_error(409, "ERR_INSUFFICIENT_STOCK", "Số thực tế nhỏ hơn số lượng đang giữ chỗ.")
        tk.so_luong = c.so_thuc_te
    bb.trang_thai = "DA_DUYET"; bb.nguoi_duyet_id = user["nhan_vien"].id; bb.thoi_diem_duyet = datetime.utcnow()
    write_audit(db, user["tai_khoan"].id, "BIEN_BAN_KIEM_KE", "DUYET_KIEM_KE", bb.id, "CHO_DUYET", "DA_DUYET")
    db.commit()
    return {"id": bb.id, "trang_thai": bb.trang_thai}

@app.get("/api/v1/inventory/transfers")
def list_transfers(user=Depends(require_perm("INVENTORY_VIEW")), db: Session = Depends(get_db)):
    khos = {k.id: k.ten for k in db.query(m.KhoHang).all()}
    dcs = db.query(m.PhieuDieuChuyen).order_by(m.PhieuDieuChuyen.id.desc()).all()
    return [
        {"id": d.id, "ma_phieu": d.ma_phieu, "kho_nguon_id": d.kho_nguon_id, "ten_kho_nguon": khos.get(d.kho_nguon_id),
         "kho_dich_id": d.kho_dich_id, "ten_kho_dich": khos.get(d.kho_dich_id), "trang_thai": d.trang_thai,
         "ly_do_dieu_chuyen": d.ly_do_dieu_chuyen, "ly_do_tu_choi": d.ly_do_tu_choi, "bien_ban_doi_soat": d.bien_ban_doi_soat,
         "lines": [{"lo_id": c.lo_id, "so_lo": c.lo.so_lo, "ten_thuoc": c.lo.thuoc.ten,
                    "so_luong_yeu_cau": c.so_luong_yeu_cau, "so_luong_xuat": c.so_luong_xuat, "so_luong_nhan": c.so_luong_nhan} for c in d.chi_tiets]}
        for d in dcs
    ]

@app.post("/api/v1/inventory/transfers", status_code=201)
def create_transfer(req: TransferCreateReq, user=Depends(require_perm("TRANSFER_CREATE")), db: Session = Depends(get_db)):
    if req.kho_nguon_id == req.kho_dich_id:
        api_error(400, "ERR_VALIDATION", "Kho nguồn và kho đích không được trùng nhau.")
    if not req.lines:
        api_error(400, "ERR_VALIDATION", "Phiếu điều chuyển phải có ít nhất một lô thuốc.")
    dc = m.PhieuDieuChuyen(
        ma_phieu=f"DC-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2).upper()}",
        kho_nguon_id=req.kho_nguon_id, kho_dich_id=req.kho_dich_id, trang_thai="CHO_DUYET",
        ly_do_dieu_chuyen=req.ly_do_dieu_chuyen, nguoi_lap_id=user["nhan_vien"].id
    )
    db.add(dc); db.flush()
    for l in req.lines:
        tk = db.query(m.TonKhoLo).filter_by(kho_id=req.kho_nguon_id, lo_id=l.lo_id).first()
        lo = db.query(m.LoThuoc).filter_by(id=l.lo_id).first()
        if not tk or not lo or lo.trang_thai != "DAT" or lo.han_dung <= date.today():
            db.rollback()
            api_error(400, "ERR_VALIDATION", "Lô thuốc không đủ điều kiện điều chuyển (hết hạn hoặc cách ly).")
        if tk.so_luong - tk.giu_cho < l.so_luong_yeu_cau:
            db.rollback()
            api_error(409, "ERR_INSUFFICIENT_STOCK", "Số lượng yêu cầu vượt tồn khả dụng tại kho nguồn.")
        tk.giu_cho += l.so_luong_yeu_cau  # BR17: Reserve stock
        db.add(m.ChiTietDieuChuyen(phieu_id=dc.id, lo_id=l.lo_id, so_luong_yeu_cau=l.so_luong_yeu_cau))
    write_audit(db, user["tai_khoan"].id, "PHIEU_DIEU_CHUYEN", "GUI_DUYET", dc.id, sau="CHO_DUYET")
    db.commit()
    return {"id": dc.id, "ma_phieu": dc.ma_phieu, "trang_thai": dc.trang_thai}

@app.patch("/api/v1/inventory/transfers/{tid}/approve")
def approve_transfer(tid: int, req: ApproveReq, user=Depends(require_perm("TRANSFER_APPROVE")), db: Session = Depends(get_db)):
    dc = db.query(m.PhieuDieuChuyen).filter_by(id=tid).first()
    if not dc or dc.trang_thai != "CHO_DUYET":
        api_error(409, "ERR_INVALID_STATE", "Phiếu điều chuyển không ở trạng thái Chờ duyệt.")
    if req.quyet_dinh == "TU_CHOI":
        if not (req.ly_do_tu_choi and req.ly_do_tu_choi.strip()):
            api_error(400, "ERR_VALIDATION", "Bắt buộc nhập lý do từ chối.")
        for c in dc.chi_tiets:
            tk = db.query(m.TonKhoLo).filter_by(kho_id=dc.kho_nguon_id, lo_id=c.lo_id).first()
            tk.giu_cho = max(0, tk.giu_cho - c.so_luong_yeu_cau)  # BR17: Release reservation
        dc.trang_thai = "TU_CHOI"; dc.ly_do_tu_choi = req.ly_do_tu_choi
    else:
        dc.trang_thai = "DA_DUYET"
    dc.nguoi_duyet_id = user["nhan_vien"].id; dc.thoi_diem_duyet = datetime.utcnow()
    write_audit(db, user["tai_khoan"].id, "PHIEU_DIEU_CHUYEN", f"DC_{dc.trang_thai}", dc.id, "CHO_DUYET", dc.trang_thai)
    db.commit()
    return {"id": dc.id, "trang_thai": dc.trang_thai}

@app.patch("/api/v1/inventory/transfers/{tid}/dispatch")
def dispatch_transfer(tid: int, user=Depends(require_perm("TRANSFER_APPROVE")), db: Session = Depends(get_db)):
    dc = db.query(m.PhieuDieuChuyen).filter_by(id=tid).first()
    if not dc or dc.trang_thai != "DA_DUYET":
        api_error(409, "ERR_INVALID_STATE", "Chỉ được xuất kho phiếu điều chuyển đã duyệt (BR18).")
    for c in dc.chi_tiets:
        tk = db.query(m.TonKhoLo).filter_by(kho_id=dc.kho_nguon_id, lo_id=c.lo_id).first()
        c.so_luong_xuat = c.so_luong_yeu_cau
        tk.so_luong -= c.so_luong_xuat
        tk.giu_cho = max(0, tk.giu_cho - c.so_luong_yeu_cau)
    dc.trang_thai = "DA_XUAT"; dc.nguoi_xuat_id = user["nhan_vien"].id; dc.thoi_diem_xuat = datetime.utcnow()
    write_audit(db, user["tai_khoan"].id, "PHIEU_DIEU_CHUYEN", "XAC_NHAN_XUAT", dc.id, "DA_DUYET", "DA_XUAT")
    db.commit()
    return {"id": dc.id, "trang_thai": dc.trang_thai}

@app.patch("/api/v1/inventory/transfers/{tid}/receive")
def receive_transfer(tid: int, req: TransferReceiveReq, user=Depends(require_perm("TRANSFER_APPROVE")), db: Session = Depends(get_db)):
    dc = db.query(m.PhieuDieuChuyen).filter_by(id=tid).first()
    if not dc or dc.trang_thai != "DA_XUAT":
        api_error(409, "ERR_INVALID_STATE", "Chỉ được xác nhận nhận hàng cho phiếu ở trạng thái Đã xuất (BR18).")
    recv_map = {l.lo_id: l.so_luong_nhan for l in req.lines}
    has_mismatch = False
    for c in dc.chi_tiets:
        qty_in = recv_map.get(c.lo_id, c.so_luong_xuat)
        if qty_in != c.so_luong_xuat:
            has_mismatch = True
        c.so_luong_nhan = qty_in
    if has_mismatch and not (req.bien_ban_doi_soat and req.bien_ban_doi_soat.strip()):
        api_error(400, "ERR_VALIDATION", "Số thực nhận lệch số xuất, bắt buộc nhập biên bản đối soát (BR18).")
    for c in dc.chi_tiets:
        tk_dest = db.query(m.TonKhoLo).filter_by(kho_id=dc.kho_dich_id, lo_id=c.lo_id).first()
        if not tk_dest:
            db.add(m.TonKhoLo(kho_id=dc.kho_dich_id, lo_id=c.lo_id, so_luong=c.so_luong_nhan, giu_cho=0))
        else:
            tk_dest.so_luong += c.so_luong_nhan
    dc.bien_ban_doi_soat = req.bien_ban_doi_soat
    dc.trang_thai = "DA_NHAN"; dc.nguoi_nhan_id = user["nhan_vien"].id; dc.thoi_diem_nhan = datetime.utcnow()
    write_audit(db, user["tai_khoan"].id, "PHIEU_DIEU_CHUYEN", "XAC_NHAN_NHAN", dc.id, "DA_XUAT", "DA_NHAN", req.bien_ban_doi_soat)
    db.commit()
    return {"id": dc.id, "trang_thai": dc.trang_thai, "co_chenh_lech": has_mismatch}

@app.get("/api/v1/inventory/disposals")
def list_disposals(user=Depends(require_perm("INVENTORY_VIEW")), db: Session = Depends(get_db)):
    ds = db.query(m.PhieuHuyThuoc).order_by(m.PhieuHuyThuoc.id.desc()).all()
    return [
        {"id": d.id, "ma_phieu": d.ma_phieu, "kho_id": d.kho_id, "trang_thai": d.trang_thai, "ngay_tao": d.ngay_tao.isoformat(),
         "lines": [{"lo_id": c.lo_id, "so_lo": c.lo.so_lo, "ten_thuoc": c.lo.thuoc.ten, "so_luong": c.so_luong, "ly_do": c.ly_do} for c in d.chi_tiets]}
        for d in ds
    ]

@app.post("/api/v1/inventory/disposals", status_code=201)
def create_disposal(req: DisposalCreateReq, user=Depends(require_perm("DISPOSAL_MANAGE")), db: Session = Depends(get_db)):
    ph = m.PhieuHuyThuoc(ma_phieu=f"HUY-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2).upper()}",
                         kho_id=req.kho_id, trang_thai="CHO_DUYET", nguoi_lap_id=user["nhan_vien"].id)
    db.add(ph); db.flush()
    for l in req.lines:
        tk = db.query(m.TonKhoLo).filter_by(kho_id=req.kho_id, lo_id=l.lo_id).first()
        if not tk or l.so_luong > tk.so_luong:
            db.rollback()
            api_error(409, "ERR_INSUFFICIENT_STOCK", "Số lượng hủy vượt tồn thực tế của lô.")
        db.add(m.ChiTietHuyThuoc(phieu_huy_id=ph.id, lo_id=l.lo_id, so_luong=l.so_luong, ly_do=l.ly_do))
    write_audit(db, user["tai_khoan"].id, "PHIEU_HUY_THUOC", "LAP_PHIEU_HUY", ph.id, sau="CHO_DUYET")
    db.commit()
    return {"id": ph.id, "ma_phieu": ph.ma_phieu, "trang_thai": ph.trang_thai}

@app.patch("/api/v1/inventory/disposals/{did}/approve")
def approve_disposal(did: int, action: str = Query("APPROVE"), user=Depends(require_perm("DISPOSAL_MANAGE")), db: Session = Depends(get_db)):
    ph = db.query(m.PhieuHuyThuoc).filter_by(id=did).first()
    if not ph:
        api_error(404, "ERR_NOT_FOUND", "Không tìm thấy phiếu tiêu hủy.")
    if action == "EXECUTE":
        if ph.trang_thai != "DA_DUYET":
            api_error(409, "ERR_INVALID_STATE", "Phiếu tiêu hủy chưa được phê duyệt, không thể trừ tồn (BR19).")
        for c in ph.chi_tiets:
            tk = db.query(m.TonKhoLo).filter_by(kho_id=ph.kho_id, lo_id=c.lo_id).first()
            tk.so_luong = max(0, tk.so_luong - c.so_luong)
            if tk.so_luong == 0:
                c.lo.trang_thai = "DA_HUY"
        ph.trang_thai = "DA_HUY"; ph.nguoi_huy_id = user["nhan_vien"].id; ph.ngay_huy = datetime.utcnow()
        write_audit(db, user["tai_khoan"].id, "PHIEU_HUY_THUOC", "XAC_NHAN_HUY", ph.id, "DA_DUYET", "DA_HUY")
    else:
        if ph.trang_thai != "CHO_DUYET":
            api_error(409, "ERR_INVALID_STATE", "Phiếu tiêu hủy không ở trạng thái Chờ duyệt.")
        ph.trang_thai = "DA_DUYET"; ph.nguoi_duyet_id = user["nhan_vien"].id; ph.thoi_diem_duyet = datetime.utcnow()
        write_audit(db, user["tai_khoan"].id, "PHIEU_HUY_THUOC", "DUYET_HUY", ph.id, "CHO_DUYET", "DA_DUYET")
    db.commit()
    return {"id": ph.id, "trang_thai": ph.trang_thai}

# ---------------------------------------------------------------------------
# 5. ADMIN, RBAC, REPORTS & ALERTS (UC402 - UC405)
# ---------------------------------------------------------------------------
@app.get("/api/v1/admin/users")
def list_users(user=Depends(require_perm("ADMIN_RBAC")), db: Session = Depends(get_db)):
    tks = db.query(m.TaiKhoan).all()
    out = []
    for tk in tks:
        roles, _ = get_user_roles_perms(db, tk.id)
        out.append({
            "id": tk.id, "ten_dang_nhap": tk.ten_dang_nhap, "trang_thai": tk.trang_thai,
            "ho_ten": tk.nhan_vien.ho_ten, "ma_nv": tk.nhan_vien.ma_nv,
            "chi_nhanh": tk.nhan_vien.chi_nhanh.ten, "roles": roles
        })
    return out

@app.patch("/api/v1/admin/users/{tk_id}/lock")
def toggle_lock_user(tk_id: int, user=Depends(require_perm("ADMIN_RBAC")), db: Session = Depends(get_db)):
    tk = db.query(m.TaiKhoan).filter_by(id=tk_id).first()
    if not tk:
        api_error(404, "ERR_NOT_FOUND", "Không tìm thấy tài khoản.")
    roles, _ = get_user_roles_perms(db, tk.id)
    if tk.trang_thai == "HOAT_DONG" and "ADMIN" in roles:
        admin_role = db.query(m.VaiTro).filter_by(ma_vai_tro="ADMIN").first()
        active_admins = (
            db.query(m.TaiKhoan).join(m.TaiKhoanVaiTro, m.TaiKhoanVaiTro.tai_khoan_id == m.TaiKhoan.id)
            .filter(m.TaiKhoanVaiTro.vai_tro_id == admin_role.id, m.TaiKhoan.trang_thai == "HOAT_DONG").count()
        )
        if active_admins <= 1:
            api_error(422, "ERR_LAST_ADMIN", "Không thể khóa tài khoản Quản trị viên hiệu lực cuối cùng (BR21).")
    old_st = tk.trang_thai
    tk.trang_thai = "KHOA" if old_st == "HOAT_DONG" else "HOAT_DONG"
    write_audit(db, user["tai_khoan"].id, "TAI_KHOAN", "DOI_TRANG_THAI", tk.id, old_st, tk.trang_thai)
    db.commit()
    return {"id": tk.id, "trang_thai": tk.trang_thai}

@app.get("/api/v1/admin/roles")
def list_roles(user=Depends(require_perm("ADMIN_RBAC")), db: Session = Depends(get_db)):
    roles = db.query(m.VaiTro).all()
    all_perms = db.query(m.QuyenHan).all()
    out = []
    for r in roles:
        pids = {x.quyen_han_id for x in db.query(m.VaiTroQuyen).filter_by(vai_tro_id=r.id).all()}
        pcodes = [p.ma_quyen for p in all_perms if p.id in pids]
        out.append({"id": r.id, "ma_vai_tro": r.ma_vai_tro, "ten": r.ten, "permissions": pcodes})
    return {"roles": out, "all_permissions": [{"ma_quyen": p.ma_quyen, "ten_quyen": p.ten_quyen, "phan_he": p.phan_he} for p in all_perms]}

@app.put("/api/v1/admin/roles/{role_id}/permissions")
def update_role_perms(role_id: int, req: RolePermsUpdateReq, user=Depends(require_perm("ADMIN_RBAC")), db: Session = Depends(get_db)):
    role = db.query(m.VaiTro).filter_by(id=role_id).first()
    if not role:
        api_error(404, "ERR_NOT_FOUND", "Không tìm thấy vai trò.")
    if role.ma_vai_tro == "ADMIN" and "ADMIN_RBAC" not in req.permission_codes:
        api_error(422, "ERR_LAST_ADMIN", "Không được phép gỡ quyền ADMIN_RBAC khỏi vai trò Quản trị viên (BR21).")
    db.query(m.VaiTroQuyen).filter_by(vai_tro_id=role.id).delete()
    for code in set(req.permission_codes):
        p = db.query(m.QuyenHan).filter_by(ma_quyen=code).first()
        if p:
            db.add(m.VaiTroQuyen(vai_tro_id=role.id, quyen_han_id=p.id))
    write_audit(db, user["tai_khoan"].id, "VAI_TRO", "CAP_NHAT_QUYEN", role.id, sau=",".join(sorted(req.permission_codes)))
    db.commit()
    return {"role_id": role.id, "permissions": req.permission_codes}

@app.get("/api/v1/reports/revenue")
def revenue_report(chi_nhanh_id: Optional[int] = Query(None), user=Depends(require_perm("REPORT_VIEW")), db: Session = Depends(get_db)):
    qry = db.query(m.HoaDon).filter_by(trang_thai="DA_THANH_TOAN")
    if chi_nhanh_id:
        qry = qry.filter(m.HoaDon.chi_nhanh_id == chi_nhanh_id)
    hds = qry.all()
    cns = {c.id: c.ten for c in db.query(m.ChiNhanh).all()}
    by_branch = {}
    total_rev = Decimal(0); total_cogs = Decimal(0)
    for h in hds:
        rev = Decimal(h.tong_tien)
        cogs = sum((Decimal(c.so_luong_co_so) * Decimal(c.gia_von_don_vi_co_so) for c in h.chi_tiets), Decimal(0))
        total_rev += rev; total_cogs += cogs
        b = by_branch.setdefault(h.chi_nhanh_id, {"chi_nhanh_id": h.chi_nhanh_id, "ten_chi_nhanh": cns.get(h.chi_nhanh_id), "so_hoa_don": 0, "doanh_thu": Decimal(0), "gia_von": Decimal(0)})
        b["so_hoa_don"] += 1; b["doanh_thu"] += rev; b["gia_von"] += cogs
    branches_list = [
        {"chi_nhanh_id": v["chi_nhanh_id"], "ten_chi_nhanh": v["ten_chi_nhanh"], "so_hoa_don": v["so_hoa_don"],
         "doanh_thu": float(v["doanh_thu"]), "gia_von": float(v["gia_von"]), "lai_gop": float(v["doanh_thu"] - v["gia_von"])}
        for v in by_branch.values()
    ]
    return {
        "tong_hoa_don": len(hds), "tong_doanh_thu": float(total_rev),
        "tong_gia_von": float(total_cogs), "tong_lai_gop": float(total_rev - total_cogs),
        "theo_chi_nhanh": branches_list
    }

@app.get("/api/v1/reports/expiry-alerts")
def expiry_alerts(user=Depends(require_perm("REPORT_VIEW")), db: Session = Depends(get_db)):
    today = date.today()
    rows = db.query(m.TonKhoLo, m.LoThuoc, m.Thuoc, m.KhoHang) \
             .join(m.LoThuoc, m.LoThuoc.id == m.TonKhoLo.lo_id) \
             .join(m.Thuoc, m.Thuoc.id == m.LoThuoc.thuoc_id) \
             .join(m.KhoHang, m.KhoHang.id == m.TonKhoLo.kho_id) \
             .filter(m.TonKhoLo.so_luong > 0).order_by(m.LoThuoc.han_dung.asc()).all()
    alerts = []
    for tk, lo, th, kh in rows:
        days = (lo.han_dung - today).days
        if days <= 90 or lo.trang_thai in ("HET_HAN", "CACH_LY"):
            muc = "HET_HAN" if days <= 0 else ("CAN_30" if days <= 30 else ("CAN_60" if days <= 60 else "CAN_90"))
            alerts.append({
                "kho": kh.ten, "thuoc": th.ten, "so_lo": lo.so_lo, "han_dung": lo.han_dung.isoformat(),
                "so_ngay_con_lai": days, "so_luong": tk.so_luong, "trang_thai": lo.trang_thai, "muc_canh_bao": muc
            })
    return alerts

@app.get("/api/v1/reports/audit-logs")
def audit_logs(limit: int = Query(50), user=Depends(require_perm("REPORT_VIEW")), db: Session = Depends(get_db)):
    tks = {t.id: t.ten_dang_nhap for t in db.query(m.TaiKhoan).all()}
    logs = db.query(m.NhatKyHeThong).order_by(m.NhatKyHeThong.id.desc()).limit(limit).all()
    return [
        {"id": l.id, "tai_khoan": tks.get(l.tai_khoan_id), "doi_tuong": l.doi_tuong, "doi_tuong_id": l.doi_tuong_id,
         "hanh_dong": l.hanh_dong, "trang_thai_truoc": l.trang_thai_truoc, "trang_thai_sau": l.trang_thai_sau,
         "ghi_chu": l.ghi_chu, "thoi_gian": l.thoi_gian.isoformat()}
        for l in logs
    ]
