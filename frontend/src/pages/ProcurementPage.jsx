import React, { useEffect, useState } from 'react'
import { PackageCheck, ClipboardList, CheckCircle, XCircle, AlertOctagon, Plus } from 'lucide-react'
import { api, fmtVND } from '../api'

export default function ProcurementPage({ user, onNotify }) {
  const [pos, setPos] = useState([])
  const [receipts, setReceipts] = useState([])
  const [drugs, setDrugs] = useState([])
  const [selectedPoId, setSelectedPoId] = useState('')
  const [form, setForm] = useState({
    kho_id: 2,
    thuoc_id: 1,
    so_lo: 'LOT-QC-2026-09',
    ngay_san_xuat: '2026-01-15',
    han_dung: '2028-01-15',
    so_luong_co_so: 100,
    don_gia_von: 1100,
    ket_qua_kiem_nghiem: 'DAT',
    ly_do_khong_dat: '',
    ghi_chu: 'Kiểm nghiệm cảm quan, COA & hóa đơn VAT đầy đủ',
  })

  async function load() {
    try {
      const [poList, rcList, dList] = await Promise.all([
        api('/api/v1/procurement/pos'),
        api('/api/v1/procurement/receipts'),
        api('/api/v1/pos/drugs?q=&kho_id=2'),
      ])
      setPos(poList)
      setReceipts(rcList)
      setDrugs(dList)
      const approved = poList.find(p => p.trang_thai === 'DA_DUYET')
      if (approved && !selectedPoId) setSelectedPoId(String(approved.id))
    } catch (e) { onNotify(e.message, 'error') }
  }

  useEffect(() => { load() }, [])

  async function decidePo(poId, decision) {
    try {
      await api(`/api/v1/procurement/pos/${poId}/approve`, {
        method: 'PATCH',
        body: { quyet_dinh: decision, ly_do_tu_choi: decision === 'TU_CHOI' ? 'Vượt ngân sách quý' : null },
      })
      onNotify(`Đã cập nhật trạng thái PO #${poId} → ${decision}.`, 'ok')
      load()
    } catch (e) { onNotify(e.message, 'error') }
  }

  async function submitReceipt(e) {
    e.preventDefault()
    if (!selectedPoId) { onNotify('Vui lòng chọn Đơn đặt hàng (PO) đã duyệt.', 'error'); return }
    try {
      const res = await api('/api/v1/procurement/receipts', {
        method: 'POST',
        body: {
          don_dat_hang_id: Number(selectedPoId),
          kho_id: Number(form.kho_id),
          ghi_chu: form.ghi_chu,
          lines: [{
            thuoc_id: Number(form.thuoc_id),
            so_lo: form.so_lo,
            ngay_san_xuat: form.ngay_san_xuat,
            han_dung: form.han_dung,
            so_luong_co_so: Number(form.so_luong_co_so),
            don_gia_von: Number(form.don_gia_von),
            ket_qua_kiem_nghiem: form.ket_qua_kiem_nghiem,
            ly_do_khong_dat: form.ket_qua_kiem_nghiem === 'KHONG_DAT' ? (form.ly_do_khong_dat || 'Bao bì ẩm mốc') : null,
          }],
        },
      })
      const st = res.batches?.[0]?.trang_thai
      onNotify(`Đã lập phiếu nhập ${res.ma_pn} • Trạng thái lô: ${st} (${st === 'CACH_LY' ? 'Cách ly — không cộng tồn bán' : 'Đạt — đã cộng tồn kho'}).`, 'ok')
      load()
    } catch (e) { onNotify(e.message, 'error') }
  }

  const approvedPos = pos.filter(p => p.trang_thai === 'DA_DUYET')

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Mua hàng, Duyệt PO & Tiếp nhận Kiểm nghiệm Lô (UC201–UC204)</h1>
        <p className="text-xs text-slate-500">Chỉ nhập kho từ PO đã duyệt (BR14). Lô kiểm nghiệm Không đạt tự động chuyển trạng thái Cách ly (BR15).</p>
      </div>

      <div className="grid grid-cols-12 gap-4">
        {/* Left: PO List */}
        <div className="col-span-12 lg:col-span-6 card p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <ClipboardList className="w-4 h-4 text-emerald-600" /> Danh sách Đơn đặt hàng (PO — UC202/UC203)
            </h2>
          </div>
          <div className="space-y-2.5">
            {pos.map(po => (
              <div key={po.id} className="p-3 rounded-lg border border-slate-200 bg-slate-50/50">
                <div className="flex items-center justify-between">
                  <div className="font-bold text-sm text-slate-900">{po.ma_po}</div>
                  <span className={po.trang_thai === 'DA_DUYET' ? 'badge-ok' : po.trang_thai === 'CHO_DUYET' ? 'badge-warn' : 'badge-danger'}>
                    {po.trang_thai}
                  </span>
                </div>
                <div className="text-xs text-slate-600 mt-1">
                  NCC: <strong>{po.nha_cung_cap}</strong> • Tổng tiền: <strong className="text-emerald-700">{fmtVND(po.tong_tien)}</strong>
                </div>
                <div className="mt-2 space-y-1 text-[11px] text-slate-500">
                  {po.lines.map((l, i) => (
                    <div key={i}>• {l.ten_thuoc}: {l.so_luong} × {fmtVND(l.don_gia)}</div>
                  ))}
                </div>
                {po.trang_thai === 'CHO_DUYET' && (
                  <div className="mt-2.5 flex items-center gap-2">
                    <button onClick={() => decidePo(po.id, 'DA_DUYET')} className="btn-primary py-1 text-xs">
                      <CheckCircle className="w-3.5 h-3.5" /> Phê duyệt PO
                    </button>
                    <button onClick={() => decidePo(po.id, 'TU_CHOI')} className="btn-danger py-1 text-xs">
                      <XCircle className="w-3.5 h-3.5" /> Từ chối
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>

          <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500 mt-5 mb-2">Phiếu nhập kho gần đây</h3>
          <div className="space-y-1.5 max-h-48 overflow-y-auto">
            {receipts.map(r => (
              <div key={r.id} className="text-xs p-2 rounded border border-slate-200 flex items-center justify-between">
                <div>
                  <span className="font-semibold text-slate-800">{r.ma_pn}</span>
                  <span className="text-slate-500 ml-2">{r.lines.map(l => `${l.so_lo} (${l.so_luong_co_so})`).join(', ')}</span>
                </div>
                <span className={r.lines.some(l => l.ket_qua === 'KHONG_DAT') ? 'badge-danger' : 'badge-ok'}>
                  {r.lines[0]?.ket_qua || 'DAT'}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Right: Goods Receipt & QC Inspection Form (UI204) */}
        <div className="col-span-12 lg:col-span-6 card p-4">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-3">
            <PackageCheck className="w-4 h-4 text-emerald-600" /> Tiếp nhận & Kiểm nghiệm Lô nhập (UC204 / UI204)
          </h2>
          <form onSubmit={submitReceipt} className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Đơn đặt hàng (PO đã duyệt) *</label>
                <select className="input text-xs" value={selectedPoId} onChange={e => setSelectedPoId(e.target.value)} required>
                  <option value="">-- Chọn PO --</option>
                  {approvedPos.map(p => <option key={p.id} value={p.id}>{p.ma_po} ({p.nha_cung_cap})</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Kho tiếp nhận</label>
                <select className="input text-xs" value={form.kho_id} onChange={e => setForm({ ...form, kho_id: Number(e.target.value) })}>
                  <option value={1}>Kho Tổng Hà Nội</option>
                  <option value={2}>Kho CN Cầu Giấy</option>
                  <option value={3}>Kho CN Hai Bà Trưng</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Thuốc nhập</label>
                <select className="input text-xs" value={form.thuoc_id} onChange={e => setForm({ ...form, thuoc_id: Number(e.target.value) })}>
                  {drugs.map(d => <option key={d.id} value={d.id}>{d.ten}</option>)}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Số lô (Batch No.) *</label>
                <input className="input text-xs" value={form.so_lo} onChange={e => setForm({ ...form, so_lo: e.target.value })} required />
              </div>
            </div>

            <div className="grid grid-cols-3 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Ngày sản xuất</label>
                <input type="date" className="input text-xs" value={form.ngay_san_xuat} onChange={e => setForm({ ...form, ngay_san_xuat: e.target.value })} required />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Hạn sử dụng (HSD) *</label>
                <input type="date" className="input text-xs" value={form.han_dung} onChange={e => setForm({ ...form, han_dung: e.target.value })} required />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Số lượng cơ sở *</label>
                <input type="number" min={1} className="input text-xs" value={form.so_luong_co_so} onChange={e => setForm({ ...form, so_luong_co_so: Number(e.target.value) })} required />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Đơn giá vốn (VNĐ/đv cơ sở)</label>
                <input type="number" min={0} className="input text-xs" value={form.don_gia_von} onChange={e => setForm({ ...form, don_gia_von: Number(e.target.value) })} />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Kết quả Kiểm nghiệm GPP *</label>
                <select className="input text-xs font-semibold" value={form.ket_qua_kiem_nghiem} onChange={e => setForm({ ...form, ket_qua_kiem_nghiem: e.target.value })}>
                  <option value="DAT">ĐẠT — Nhập kho khả dụng</option>
                  <option value="KHONG_DAT">KHÔNG ĐẠT — Chuyển Cách ly (BR15)</option>
                </select>
              </div>
            </div>

            {form.ket_qua_kiem_nghiem === 'KHONG_DAT' && (
              <div className="p-3 rounded-lg bg-rose-50 border border-rose-200">
                <div className="text-xs font-bold text-rose-800 flex items-center gap-1.5 mb-1.5">
                  <AlertOctagon className="w-4 h-4" /> Lô sẽ bị khóa ở trạng thái CACH_LY (Không cho phép bán POS)
                </div>
                <input
                  className="input text-xs"
                  placeholder="Nhập lý do không đạt kiểm nghiệm (ví dụ: rách tem niêm phong, ẩm mốc)..."
                  value={form.ly_do_khong_dat}
                  onChange={e => setForm({ ...form, ly_do_khong_dat: e.target.value })}
                />
              </div>
            )}

            <button type="submit" className="btn-primary w-full py-2.5">
              <Plus className="w-4 h-4" /> Xác nhận Nhập kho & Ghi nhận Kiểm nghiệm
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
