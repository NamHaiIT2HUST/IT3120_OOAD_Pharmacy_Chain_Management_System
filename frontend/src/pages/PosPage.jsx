import React, { useEffect, useState } from 'react'
import { Search, ShoppingCart, Plus, Trash2, CheckCircle2, FileText, UserCheck, Clock, ShieldAlert } from 'lucide-react'
import { api, fmtVND } from '../api'

export default function PosPage({ user, onNotify }) {
  const [drugs, setDrugs] = useState([])
  const [q, setQ] = useState('')
  const [cart, setCart] = useState([])
  const [shift, setShift] = useState(null)
  const [customerPhone, setCustomerPhone] = useState('0987654321')
  const [customer, setCustomer] = useState(null)
  const [allergyAlerts, setAllergyAlerts] = useState([])
  const [confirmAllergy, setConfirmAllergy] = useState(false)
  const [fefoPreview, setFefoPreview] = useState(null)
  const [fefoError, setFefoError] = useState('')
  const [usePoints, setUsePoints] = useState(0)
  const [payMethod, setPayMethod] = useState('TIEN_MAT')
  const [rxForm, setRxForm] = useState({
    ma_don_thuoc: 'RX-BVBM-2026-091',
    ten_bac_si: 'BS. Nguyễn Minh Tuấn',
    co_so_kham: 'Bệnh viện Bạch Mai',
    ngay_ke: new Date().toISOString().slice(0, 10),
    chan_doan: 'Viêm họng cấp nhiễm khuẩn',
  })
  const [lastInvoice, setLastInvoice] = useState(null)
  const [busy, setBusy] = useState(false)

  const khoId = 2  // Kho CN Cầu Giấy (có đầy đủ lô FEFO & Rx demo)

  async function loadInitial() {
    try {
      const [dList, sh] = await Promise.all([
        api(`/api/v1/pos/drugs?q=${encodeURIComponent(q)}&kho_id=${khoId}`),
        api('/api/v1/pos/shifts/current'),
      ])
      setDrugs(dList)
      setShift(sh.shift || null)
    } catch (e) {
      onNotify(e.message, 'error')
    }
  }

  useEffect(() => { loadInitial() }, [q])

  async function lookupCustomer(phone = customerPhone) {
    if (!phone.trim()) { setCustomer(null); return }
    try {
      const list = await api(`/api/v1/customers?phone=${encodeURIComponent(phone.trim())}`)
      setCustomer(list.length ? list[0] : null)
    } catch (e) {
      onNotify(e.message, 'error')
    }
  }

  useEffect(() => { lookupCustomer('0987654321') }, [])

  useEffect(() => {
    if (!cart.length) { setFefoPreview(null); setAllergyAlerts([]); setFefoError(''); setConfirmAllergy(false); return }
    const timer = setTimeout(async () => {
      try {
        const res = await api('/api/v1/pos/fefo-preview', {
          method: 'POST',
          body: {
            kho_id: khoId,
            khach_hang_id: customer?.id || null,
            items: cart.map(c => ({ thuoc_id: c.thuoc_id, don_vi_ban: c.don_vi_tinh, so_luong_ban: Number(c.so_luong) })),
          },
        })
        setFefoPreview(res)
        setFefoError('')
        setAllergyAlerts(res.canh_bao_di_ung || [])
        if (!(res.canh_bao_di_ung || []).length) setConfirmAllergy(false)
      } catch (e) {
        setFefoPreview(null)
        setFefoError(e.message)
      }
    }, 150)
    return () => clearTimeout(timer)
  }, [cart, customer, khoId])

  function addToCart(drug) {
    setCart(prev => {
      const idx = prev.findIndex(x => x.thuoc_id === drug.id)
      if (idx >= 0) {
        const copy = [...prev]
        copy[idx] = { ...copy[idx], so_luong: copy[idx].so_luong + 1 }
        return copy
      }
      const units = drug.don_vis?.length ? drug.don_vis : [{ ten_don_vi: drug.don_vi_co_so, he_so_quy_doi: 1, gia_ban: 0 }]
      const defaultUnit = units[0].ten_don_vi
      return [...prev, {
        thuoc_id: drug.id,
        ten: drug.ten,
        hoat_chat: drug.hoat_chat,
        la_thuoc_ke_don: drug.la_thuoc_ke_don,
        don_vi_tinh: defaultUnit,
        don_vis: units,
        so_luong: 1,
      }]
    })
  }

  function updateItem(idx, patch) {
    setCart(prev => prev.map((it, i) => i === idx ? { ...it, ...patch } : it))
  }

  function removeItem(idx) {
    setCart(prev => prev.filter((_, i) => i !== idx))
  }

  const hasRx = cart.some(c => c.la_thuoc_ke_don)
  const subtotal = cart.reduce((acc, c) => {
    const u = c.don_vis.find(x => x.ten_don_vi === c.don_vi_tinh)
    return acc + Number(u?.gia_ban || 0) * Number(c.so_luong || 0)
  }, 0)
  const discount = Math.min(subtotal, Number(usePoints || 0) * 1000)
  const grandTotal = Math.max(0, subtotal - discount)

  async function openShift() {
    try {
      const res = await api('/api/v1/pos/shifts/open', { method: 'POST', body: { tien_dau_ca: 2000000 } })
      setShift({ id: res.ca_id || res.id, ma_ca: res.ma_ca, tien_dau_ca: 2000000 })
      onNotify('Đã mở ca làm việc mới thành công.', 'ok')
    } catch (e) { onNotify(e.message, 'error') }
  }

  async function checkout() {
    if (!cart.length) return
    setBusy(true)
    try {
      const res = await api('/api/v1/pos/checkout', {
        method: 'POST',
        body: {
          kho_id: khoId,
          khach_hang_id: customer?.id || null,
          phuong_thuc_thanh_toan: payMethod,
          diem_su_dung: Number(usePoints || 0),
          xac_nhan_di_ung: confirmAllergy,
          don_thuoc_rx: hasRx ? rxForm : null,
          items: cart.map(c => ({ thuoc_id: c.thuoc_id, don_vi_ban: c.don_vi_tinh, so_luong_ban: Number(c.so_luong) })),
        },
      })
      setLastInvoice(res)
      setCart([])
      setUsePoints(0)
      setConfirmAllergy(false)
      loadInitial()
      if (customerPhone) lookupCustomer(customerPhone)
      onNotify(`Thanh toán thành công hóa đơn ${res.ma_hd} — Tổng: ${fmtVND(res.tong_tien)}`, 'ok')
    } catch (e) {
      onNotify(e.message, 'error')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-end">
        {shift ? (
          <div className="inline-flex items-center gap-2 rounded-lg bg-emerald-50 border border-emerald-200 px-3 py-1.5 text-xs font-semibold text-emerald-800">
            <Clock className="w-4 h-4" /> Ca #{shift.id} đang mở • Đầu ca: {fmtVND(shift.tien_dau_ca)}
          </div>
        ) : (
          <button onClick={openShift} className="btn-primary text-xs">Mở ca bán hàng</button>
        )}
      </div>

      {allergyAlerts.length > 0 && (
        <div className="rounded-xl bg-rose-600 text-white p-3.5 shadow-md flex items-start gap-3">
          <ShieldAlert className="w-6 h-6 shrink-0 mt-0.5" />
          <div className="text-sm flex-1">
            <div className="font-bold uppercase tracking-wide">Cảnh báo Dị ứng Hoạt chất!</div>
            {allergyAlerts.map((a, i) => (
              <div key={i} className="text-rose-100 mt-0.5">
                • {typeof a === 'string' ? a : `Thuốc ${a.ten_thuoc || a.thuoc} (hoạt chất ${a.hoat_chat}) xung đột với tiền sử dị ứng "${a.hoat_chat_xung_dot || a.ghi_chu_di_ung || a.di_ung}" của khách hàng ${customer?.ho_ten}!`}
              </div>
            ))}
            <label className="mt-2 inline-flex items-center gap-2 text-xs font-semibold text-white bg-rose-700/80 px-2.5 py-1 rounded cursor-pointer">
              <input type="checkbox" checked={confirmAllergy} onChange={e => setConfirmAllergy(e.target.checked)} className="rounded accent-white" />
              Dược sĩ đã tư vấn và xác nhận vẫn xuất thuốc
            </label>
          </div>
        </div>
      )}

      <div className="grid grid-cols-12 gap-4">
        <div className="col-span-12 lg:col-span-5 card p-4 flex flex-col">
          <div className="relative mb-3">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input
              className="input pl-10"
              placeholder="Quét mã vạch, tìm tên thuốc hoặc hoạt chất..."
              value={q}
              onChange={e => setQ(e.target.value)}
            />
          </div>
          <div className="space-y-2 max-h-[560px] overflow-y-auto pr-1">
            {drugs.map(d => {
              const baseObj = d.don_vis?.find(u => u.he_so_quy_doi === 1) || d.don_vis?.[0]
              const basePrice = baseObj?.gia_ban || 0
              const baseUnit = baseObj?.ten_don_vi || d.don_vi_co_so
              return (
                <div key={d.id} className="p-2.5 rounded-lg border border-slate-200 hover:border-emerald-400 transition flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-sm text-slate-900 truncate">{d.ten}</span>
                      {d.la_thuoc_ke_don ? <span className="badge-danger">Rx</span> : <span className="badge-info">OTC</span>}
                    </div>
                    <div className="text-xs text-slate-500 mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-0.5">
                      <span><strong className="text-emerald-700">{fmtVND(basePrice)}/{baseUnit}</strong></span>
                      <span>Tồn: <strong className={d.ton_kha_dung_co_so > 0 ? 'text-slate-800' : 'text-rose-600'}>{d.ton_kha_dung_co_so} {d.don_vi_co_so}</strong></span>
                      <span className="font-mono text-[11px] text-slate-400">{d.fefo_so_lo || 'Hết lô'}</span>
                    </div>
                  </div>
                  <button
                    onClick={() => addToCart(d)}
                    disabled={d.ton_kha_dung_co_so <= 0}
                    className="btn-primary px-3 py-1.5 text-xs shrink-0"
                  >
                    <Plus className="w-3.5 h-3.5" /> Chọn
                  </button>
                </div>
              )
            })}
          </div>
        </div>

        <div className="col-span-12 lg:col-span-7 space-y-4">
          <div className="card p-4">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <div className="text-xs font-bold uppercase tracking-wide text-slate-500 flex items-center gap-1.5">
                <UserCheck className="w-4 h-4 text-emerald-600" /> Khách hàng & Tiền sử dị ứng
              </div>
              <div className="flex items-center gap-2">
                <input
                  className="input w-40 py-1 text-xs"
                  placeholder="Nhập SĐT khách..."
                  value={customerPhone}
                  onChange={e => setCustomerPhone(e.target.value)}
                />
                <button onClick={() => lookupCustomer()} className="btn-secondary py-1 text-xs whitespace-nowrap">Tra cứu</button>
              </div>
            </div>
            {customer ? (
              <div className="flex flex-wrap items-center justify-between gap-2 bg-slate-50 rounded-lg px-3 py-2 text-xs">
                <div>
                  <span className="font-bold text-slate-900">{customer.ho_ten}</span> ({customer.so_dien_thoai}) • Điểm: <strong className="text-emerald-700">{customer.tong_diem} điểm</strong>
                </div>
                <div>
                  Dị ứng: {customer.ghi_chu_di_ung ? <span className="badge-danger ml-1">{customer.ghi_chu_di_ung}</span> : <span className="text-slate-400">Không ghi nhận</span>}
                </div>
              </div>
            ) : (
              <div className="text-xs text-slate-400">Khách vãng lai (nhập SĐT 0987654321 để kiểm tra cảnh báo dị ứng Amoxicillin).</div>
            )}
          </div>

          <div className="card p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <ShoppingCart className="w-4 h-4 text-emerald-600" /> Giỏ hàng bán lẻ & Phân bổ lô FEFO
              </div>
              <span className="text-xs text-slate-500">{cart.length} mặt hàng</span>
            </div>

            {!cart.length ? (
              <div className="py-10 text-center text-sm text-slate-400 border border-dashed border-slate-200 rounded-lg">
                Chọn thuốc từ danh mục bên trái để bắt đầu lập hóa đơn bán hàng.
              </div>
            ) : (
              <div className="space-y-3">
                {cart.map((item, idx) => {
                  const uObj = item.don_vis.find(u => u.ten_don_vi === item.don_vi_tinh)
                  const allocs = (fefoPreview?.allocations || []).filter(a => a.thuoc_id === item.thuoc_id)
                  return (
                    <div key={item.thuoc_id} className="p-3 rounded-lg border border-slate-200 bg-slate-50/50">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="font-semibold text-sm text-slate-900 flex items-center gap-2">
                          {item.ten}
                          {item.la_thuoc_ke_don && <span className="badge-danger">Rx</span>}
                        </div>
                        <div className="flex items-center gap-2">
                          <select
                            className="input w-28 py-1 text-xs"
                            value={item.don_vi_tinh}
                            onChange={e => updateItem(idx, { don_vi_tinh: e.target.value })}
                          >
                            {item.don_vis.map(u => (
                              <option key={u.ten_don_vi} value={u.ten_don_vi}>{u.ten_don_vi} (×{u.he_so_quy_doi})</option>
                            ))}
                          </select>
                          <input
                            type="number"
                            min={1}
                            className="input w-16 py-1 text-xs text-center"
                            value={item.so_luong}
                            onChange={e => updateItem(idx, { so_luong: Math.max(1, Number(e.target.value)) })}
                          />
                          <div className="w-24 text-right font-bold text-sm text-emerald-700">
                            {fmtVND(Number(uObj?.gia_ban || 0) * item.so_luong)}
                          </div>
                          <button onClick={() => removeItem(idx)} className="text-slate-400 hover:text-rose-600 p-1">
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </div>
                      {allocs.length > 0 && (
                        <div className="mt-2 pt-2 border-t border-slate-200/80 flex flex-wrap items-center gap-2 text-[11px] text-slate-600">
                          <span className="font-semibold text-teal-700">FEFO tự động tách lô:</span>
                          {allocs.map((al, k) => (
                            <span key={k} className="inline-flex items-center gap-1 bg-teal-50 border border-teal-200 text-teal-800 px-2 py-0.5 rounded">
                              Lô <strong>{al.so_lo}</strong> (HSD {al.han_dung}) → <strong>{al.so_luong_co_so}</strong> đv cơ sở
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  )
                })}
                {fefoError && (
                  <div className="rounded-lg bg-rose-50 border border-rose-200 px-3 py-2 text-xs text-rose-700 font-medium">
                    {fefoError}
                  </div>
                )}
              </div>
            )}

            {hasRx && (
              <div className="mt-4 p-3.5 rounded-lg bg-amber-50 border border-amber-200">
                <div className="text-xs font-bold text-amber-900 flex items-center gap-1.5 mb-2">
                  <FileText className="w-4 h-4" /> Thông tin Đơn thuốc Bác sĩ (Bắt buộc cho thuốc kê đơn Rx)
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <input className="input py-1.5 text-xs" placeholder="Mã đơn thuốc *" value={rxForm.ma_don_thuoc} onChange={e => setRxForm({ ...rxForm, ma_don_thuoc: e.target.value })} />
                  <input className="input py-1.5 text-xs" placeholder="Tên bác sĩ *" value={rxForm.ten_bac_si} onChange={e => setRxForm({ ...rxForm, ten_bac_si: e.target.value })} />
                  <input className="input py-1.5 text-xs" placeholder="Cơ sở khám *" value={rxForm.co_so_kham} onChange={e => setRxForm({ ...rxForm, co_so_kham: e.target.value })} />
                  <input className="input py-1.5 text-xs" placeholder="Chẩn đoán *" value={rxForm.chan_doan} onChange={e => setRxForm({ ...rxForm, chan_doan: e.target.value })} />
                </div>
              </div>
            )}

            {allergyAlerts.length > 0 && (
              <div className="mt-4 p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-900">
                <div className="font-bold text-rose-700 flex items-center gap-1.5">
                  <ShieldAlert className="w-4 h-4 shrink-0" />
                  Cảnh báo dị ứng hoạt chất ({customer?.ho_ten})
                </div>
                <label className="mt-2 inline-flex items-center gap-2 font-semibold text-rose-800 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={confirmAllergy}
                    onChange={e => setConfirmAllergy(e.target.checked)}
                    className="rounded accent-rose-600"
                  />
                  Dược sĩ đã tư vấn và xác nhận vẫn xuất thuốc
                </label>
              </div>
            )}

            <div className="mt-4 pt-4 border-t border-slate-200 flex flex-wrap items-end justify-between gap-4">
              <div className="flex flex-wrap items-center gap-3">
                <div>
                  <label className="block text-[11px] font-semibold text-slate-500 mb-1">Thanh toán</label>
                  <select className="input py-1.5 text-xs w-36" value={payMethod} onChange={e => setPayMethod(e.target.value)}>
                    <option value="TIEN_MAT">Tiền mặt</option>
                    <option value="CHUYEN_KHOAN">Chuyển khoản / QR</option>
                    <option value="THE">Thẻ ngân hàng</option>
                  </select>
                </div>
                {customer && (
                  <div>
                    <label className="block text-[11px] font-semibold text-slate-500 mb-1">Dùng điểm (Tối đa {customer.tong_diem})</label>
                    <input
                      type="number"
                      min={0}
                      max={customer.tong_diem}
                      className="input py-1.5 text-xs w-28"
                      value={usePoints}
                      onChange={e => setUsePoints(Math.min(customer.tong_diem, Math.max(0, Number(e.target.value))))}
                    />
                  </div>
                )}
              </div>

              <div className="text-right">
                <div className="text-xs text-slate-500">Tạm tính: {fmtVND(subtotal)} • Giảm điểm: -{fmtVND(discount)}</div>
                <div className="text-2xl font-extrabold text-emerald-700 mt-0.5">{fmtVND(grandTotal)}</div>
                <button
                  onClick={checkout}
                  disabled={!cart.length || busy}
                  className="btn-primary mt-2 px-6 py-2.5"
                >
                  <CheckCircle2 className="w-4 h-4" /> {busy ? 'Đang xử lý...' : 'Thanh toán & Xuất hóa đơn'}
                </button>
              </div>
            </div>

            {lastInvoice && (
              <div className="mt-3 rounded-lg bg-emerald-50 border border-emerald-200 px-3 py-2 text-xs text-emerald-800 flex items-center justify-between">
                <span>Hóa đơn gần nhất: <strong>{lastInvoice.ma_hd}</strong> • Tổng thanh toán: <strong>{fmtVND(lastInvoice.tong_tien)}</strong></span>
                <span className="badge-ok">DA_THANH_TOAN</span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
