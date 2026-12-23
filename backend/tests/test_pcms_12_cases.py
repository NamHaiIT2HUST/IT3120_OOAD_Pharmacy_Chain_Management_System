import os, sys, secrets
from datetime import date, timedelta
from pathlib import Path

# Use isolated test SQLite DB
TEST_DB = Path(__file__).parent / "test_pcms.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def login_as(username: str, device: str = "TestDevice"):
    r = client.post("/api/v1/auth/login", json={"ten_dang_nhap": username, "mat_khau": "123456", "thiet_bi": device})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}

def test_tc01_block_rx_without_prescription():
    h = login_as("duocsi_cg")
    # Augmentin (id=2) is Rx
    r = client.post("/api/v1/pos/checkout", headers=h, json={
        "kho_id": 2, "items": [{"thuoc_id": 2, "don_vi_ban": "Vỉ", "so_luong_ban": 1}]
    })
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "ERR_RX_REQUIRED"

def test_tc02_allergy_warning_by_active_ingredient():
    h = login_as("duocsi_cg")
    # Customer id=1 (Lê Thị Hoa) allergic to Paracetamol; Panadol (id=1) contains Paracetamol
    r = client.post("/api/v1/pos/checkout", headers=h, json={
        "kho_id": 2, "khach_hang_id": 1, "xac_nhan_di_ung": False,
        "items": [{"thuoc_id": 1, "don_vi_ban": "Viên", "so_luong_ban": 2}]
    })
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "ERR_ALLERGY_CONFLICT"

def test_tc03_fefo_batch_splitting_and_unit_conversion():
    h = login_as("duocsi_cg")
    # Panadol at kho_id=2 has PND-2601 (8 pills, expires in 25d) and PND-2609 (240 pills, expires in 360d)
    # Sell 15 pills -> MUST split 8 from PND-2601 + 7 from PND-2609!
    r = client.post("/api/v1/pos/checkout", headers={**h, "Idempotency-Key": "tc03-key"}, json={
        "kho_id": 2, "items": [{"thuoc_id": 1, "don_vi_ban": "Viên", "so_luong_ban": 15}]
    })
    assert r.status_code == 201, r.text
    allocs = r.json()["allocations"]
    assert len(allocs) == 2
    assert allocs[0]["so_lo"] == "PND-2601" and allocs[0]["so_luong_co_so"] == 8
    assert allocs[1]["so_lo"] == "PND-2609" and allocs[1]["so_luong_co_so"] == 7

def test_tc04_block_expired_and_quarantined_batches():
    h = login_as("duocsi_cg")
    # Efferalgan (id=5) at kho_id=2 has 32 expired + 16 quarantined + 80 DAT -> trying to buy 90 pills MUST FAIL!
    r = client.post("/api/v1/pos/checkout", headers=h, json={
        "kho_id": 2, "items": [{"thuoc_id": 5, "don_vi_ban": "Viên", "so_luong_ban": 90}]
    })
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "ERR_INSUFFICIENT_STOCK"

def test_tc05_receipt_quarantine_failed_batch():
    h = login_as("kho_cg")
    # PO id=1 is DA_DUYET
    r = client.post("/api/v1/procurement/receipts", headers=h, json={
        "don_dat_hang_id": 1, "kho_id": 2,
        "lines": [
            {"thuoc_id": 3, "so_lo": "AMX-OK-99", "han_dung": (date.today() + timedelta(days=365)).isoformat(),
             "so_luong_co_so": 50, "don_gia_von": 900, "ket_qua_kiem_nghiem": "DAT"},
            {"thuoc_id": 3, "so_lo": "AMX-BAD-99", "han_dung": (date.today() + timedelta(days=365)).isoformat(),
             "so_luong_co_so": 10, "don_gia_von": 900, "ket_qua_kiem_nghiem": "KHONG_DAT", "ly_do_khong_dat": "Ẩm mốc bao bì"}
        ]
    })
    assert r.status_code == 201, r.text
    batches = client.get("/api/v1/inventory/batches?kho_id=2&q=AMX-BAD-99", headers=h).json()
    assert batches[0]["trang_thai_lo"] == "CACH_LY" and batches[0]["kha_dung"] == 0

def test_tc06_transfer_reserve_and_release_on_reject():
    h_kho = login_as("kho_cg")
    h_ql = login_as("quanly_cg")
    # Pick CTZ-2604 at kho_id=2
    b_before = client.get("/api/v1/inventory/batches?kho_id=2&q=CTZ-2604", headers=h_kho).json()[0]
    r_tr = client.post("/api/v1/inventory/transfers", headers=h_kho, json={
        "kho_nguon_id": 2, "kho_dich_id": 3, "ly_do_dieu_chuyen": "Test giữ chỗ",
        "lines": [{"lo_id": b_before["lo_id"], "so_luong_yeu_cau": 20}]
    })
    assert r_tr.status_code == 201
    b_res = client.get("/api/v1/inventory/batches?kho_id=2&q=CTZ-2604", headers=h_kho).json()[0]
    assert b_res["giu_cho"] == b_before["giu_cho"] + 20
    # Reject -> reservation released
    r_rej = client.patch(f"/api/v1/inventory/transfers/{r_tr.json()['id']}/approve", headers=h_ql,
                         json={"quyet_dinh": "TU_CHOI", "ly_do_tu_choi": "Kho đích chưa cần"})
    assert r_rej.status_code == 200
    b_after = client.get("/api/v1/inventory/batches?kho_id=2&q=CTZ-2604", headers=h_kho).json()[0]
    assert b_after["giu_cho"] == b_before["giu_cho"]

def test_tc07_transfer_two_step_with_mismatch_reconciliation():
    h_ql = login_as("quanly_cg")
    b = client.get("/api/v1/inventory/batches?kho_id=2&q=CTZ-2604", headers=h_ql).json()[0]
    r_tr = client.post("/api/v1/inventory/transfers", headers=h_ql, json={
        "kho_nguon_id": 2, "kho_dich_id": 3, "lines": [{"lo_id": b["lo_id"], "so_luong_yeu_cau": 10}]
    })
    tid = r_tr.json()["id"]
    assert client.patch(f"/api/v1/inventory/transfers/{tid}/approve", headers=h_ql, json={"quyet_dinh": "DUYET"}).status_code == 200
    assert client.patch(f"/api/v1/inventory/transfers/{tid}/dispatch", headers=h_ql).status_code == 200
    # Receive mismatch without reconciliation note -> 400
    r_fail = client.patch(f"/api/v1/inventory/transfers/{tid}/receive", headers=h_ql,
                          json={"lines": [{"lo_id": b["lo_id"], "so_luong_nhan": 8}]})
    assert r_fail.status_code == 400
    # Receive mismatch WITH reconciliation note -> 200
    r_ok = client.patch(f"/api/v1/inventory/transfers/{tid}/receive", headers=h_ql,
                        json={"lines": [{"lo_id": b["lo_id"], "so_luong_nhan": 8}], "bien_ban_doi_soat": "Hỏng 2 viên khi vận chuyển"})
    assert r_ok.status_code == 200 and r_ok.json()["co_chenh_lech"] is True

def test_tc08_audit_requires_reason_on_diff():
    h_kho = login_as("kho_cg")
    h_ql = login_as("quanly_cg")
    b = client.get("/api/v1/inventory/batches?kho_id=2&q=BBR-2606", headers=h_kho).json()[0]
    r_bad = client.post("/api/v1/inventory/audits", headers=h_kho, json={
        "kho_id": 2, "lines": [{"lo_id": b["lo_id"], "so_thuc_te": b["so_luong"] - 2}]
    })
    assert r_bad.status_code == 400
    r_ok = client.post("/api/v1/inventory/audits", headers=h_kho, json={
        "kho_id": 2, "lines": [{"lo_id": b["lo_id"], "so_thuc_te": b["so_luong"] - 2, "ly_do": "Vỡ 2 viên khi kiểm đếm"}]
    })
    assert r_ok.status_code == 201
    assert client.patch(f"/api/v1/inventory/audits/{r_ok.json()['id']}/approve", headers=h_ql).status_code == 200

def test_tc09_disposal_requires_approval_before_execute():
    h = login_as("quanly_cg")
    b = client.get("/api/v1/inventory/batches?kho_id=2&q=EFF-2401", headers=h).json()[0]
    r_d = client.post("/api/v1/inventory/disposals", headers=h, json={
        "kho_id": 2, "lines": [{"lo_id": b["lo_id"], "so_luong": 10, "ly_do": "Hết hạn sử dụng"}]
    })
    did = r_d.json()["id"]
    # Try execute before approve -> 409
    assert client.patch(f"/api/v1/inventory/disposals/{did}/approve?action=EXECUTE", headers=h).status_code == 409
    assert client.patch(f"/api/v1/inventory/disposals/{did}/approve?action=APPROVE", headers=h).status_code == 200
    assert client.patch(f"/api/v1/inventory/disposals/{did}/approve?action=EXECUTE", headers=h).status_code == 200

def test_tc10_single_session_enforcement():
    h1 = login_as("duocsi_cg", "POS-Quay-1")
    h2 = login_as("duocsi_cg", "POS-Quay-2")
    # Device 1 MUST be revoked!
    r1 = client.get("/api/v1/auth/me", headers=h1)
    assert r1.status_code == 401 and r1.json()["detail"]["code"] == "ERR_SESSION_REVOKED"
    assert client.get("/api/v1/auth/me", headers=h2).status_code == 200

def test_tc11_prevent_removing_last_admin():
    h = login_as("admin")
    r_lock = client.patch("/api/v1/admin/users/1/lock", headers=h)
    assert r_lock.status_code == 422 and r_lock.json()["detail"]["code"] == "ERR_LAST_ADMIN"
    r_perm = client.put("/api/v1/admin/roles/1/permissions", headers=h, json={"permission_codes": ["POS_SELL"]})
    assert r_perm.status_code == 422 and r_perm.json()["detail"]["code"] == "ERR_LAST_ADMIN"

def test_tc12_revenue_and_gross_profit_report():
    h = login_as("admin")
    r = client.get("/api/v1/reports/revenue", headers=h)
    assert r.status_code == 200
    data = r.json()
    assert data["tong_hoa_don"] >= 3
    assert data["tong_doanh_thu"] > 0
    assert data["tong_lai_gop"] == data["tong_doanh_thu"] - data["tong_gia_von"]
