import React, { useEffect, useState } from 'react'
import { ArrowLeftRight, Plus, Trash2, Send } from 'lucide-react'
import { api } from '../api'

export default function TransferCreatePage({ onNotify, onCreated }) {
  const [khoNguon, setKhoNguon] = useState(1)
  const [khoDich, setKhoDich] = useState(2)
  const [lyDo, setLyDo] = useState('Bổ sung hàng bán chạy tuần mới cho chi nhánh Cầu Giấy')
  const [sourceBatches, setSourceBatches] = useState([])
  const [lines, setLines] = useState([])
  const [selectedLoId, setSelectedLoId] = useState('')
  const [qty, setQty] = useState(20)

  async function loadBatches() {
    try {
      const list = await api(`/api/v1/inventory/batches?kho_id=${khoNguon}`)
      const sellable = list.filter(b => b.kha_dung > 0)
      setSourceBatches(sellable)
      if (sellable.length) setSelectedLoId(String(sellable[0].lo_id))
      else setSelectedLoId('')
    } catch (e) { onNotify(e.message, 'error') }
  }

  useEffect(() => { loadBatches(); setLines([]) }, [khoNguon])

  function addLine() {
    const b = sourceBatches.find(x => String(x.lo_id) === String(selectedLoId))
    if (!b) return
    if (qty <= 0 || qty > b.kha_dung) {
      onNotify(`Số lượng phải từ 1 đến ${b.kha_dung} (tồn khả dụng).`, 'error')
      return
    }
    if (lines.some(l => l.lo_id === b.lo_id)) return
    setLines([...lines, { lo_id: b.lo_id, so_lo: b.so_lo, ten_thuoc: b.ten_thuoc, han_dung: b.han_dung, kha_dung: b.kha_dung, so_luong_yeu_cau: Number(qty) }])
  }

  async function submitTransfer(e) {
    e.preventDefault()
    if (!lines.length) { onNotify('Vui lòng thêm ít nhất 1 lô thuốc vào phiếu điều chuyển.', 'error'); return }
    try {
      const res = await api('/api/v1/inventory/transfers', {
        method: 'POST',
        body: {
          kho_nguon_id: Number(khoNguon),
          kho_dich_id: Number(khoDich),
          ly_do_dieu_chuyen: lyDo,
          lines: lines.map(l => ({ lo_id: l.lo_id, so_luong_yeu_cau: l.so_luong_yeu_cau })),
        },
      })
      onNotify(`Đã lập phiếu điều chuyển ${res.ma_phieu} & giữ chỗ tồn kho nguồn thành công (BR17).`, 'ok')
      setLines([])
      loadBatches()
      if (onCreated) onCreated()
    } catch (e) { onNotify(e.message, 'error') }
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Lập phiếu Điều chuyển nội bộ (UC303 / UI303)</h1>
        <p className="text-xs text-slate-500">Ngay khi gửi duyệt, hệ thống tự động giữ chỗ (Reserve) tồn kho nguồn để tránh xung đột bán hàng (BR17).</p>
      </div>

      <div className="grid grid-cols-12 gap-4">
        <div className="col-span-12 lg:col-span-5 card p-4 space-y-3">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <ArrowLeftRight className="w-4 h-4 text-emerald-600" /> Thông tin tuyến điều chuyển
          </h2>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Kho nguồn (Xuất)</label>
              <select className="input text-xs" value={khoNguon} onChange={e => setKhoNguon(Number(e.target.value))}>
                <option value={1}>Kho Tổng Hà Nội</option>
                <option value={2}>Kho CN Cầu Giấy</option>
                <option value={3}>Kho CN Hai Bà Trưng</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Kho đích (Nhận)</label>
              <select className="input text-xs" value={khoDich} onChange={e => setKhoDich(Number(e.target.value))}>
                <option value={1}>Kho Tổng Hà Nội</option>
                <option value={2}>Kho CN Cầu Giấy</option>
                <option value={3}>Kho CN Hai Bà Trưng</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Lý do điều chuyển</label>
            <textarea rows={2} className="input text-xs" value={lyDo} onChange={e => setLyDo(e.target.value)} />
          </div>

          <div className="pt-3 border-t border-slate-200 space-y-2">
            <div className="text-xs font-bold text-slate-700">Chọn lô khả dụng tại Kho nguồn</div>
            <select className="input text-xs" value={selectedLoId} onChange={e => setSelectedLoId(e.target.value)}>
              {sourceBatches.map(b => (
                <option key={b.lo_id} value={b.lo_id}>
                  {b.ten_thuoc} — Lô {b.so_lo} (HSD {b.han_dung}, Khả dụng: {b.kha_dung})
                </option>
              ))}
            </select>
            <div className="flex items-center gap-2">
              <input type="number" min={1} className="input text-xs w-28" value={qty} onChange={e => setQty(Number(e.target.value))} />
              <button type="button" onClick={addLine} className="btn-secondary text-xs flex-1">
                <Plus className="w-4 h-4" /> Thêm lô vào phiếu
              </button>
            </div>
          </div>
        </div>

        <div className="col-span-12 lg:col-span-7 card p-4 flex flex-col justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-900 mb-3">Danh sách lô yêu cầu điều chuyển</h2>
            {!lines.length ? (
              <div className="py-12 text-center text-xs text-slate-400 border border-dashed border-slate-200 rounded-lg">
                Chưa có lô nào được chọn. Chọn lô từ kho nguồn bên trái và bấm "Thêm lô vào phiếu".
              </div>
            ) : (
              <table className="w-full text-xs text-left">
                <thead>
                  <tr className="bg-slate-100 text-slate-600 uppercase text-[11px]">
                    <th className="p-2">Thuốc</th>
                    <th className="p-2">Số lô</th>
                    <th className="p-2">HSD</th>
                    <th className="p-2 text-right">Khả dụng</th>
                    <th className="p-2 text-right">SL Yêu cầu</th>
                    <th className="p-2"></th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {lines.map((l, idx) => (
                    <tr key={l.lo_id}>
                      <td className="p-2 font-semibold">{l.ten_thuoc}</td>
                      <td className="p-2 font-mono">{l.so_lo}</td>
                      <td className="p-2">{l.han_dung}</td>
                      <td className="p-2 text-right text-slate-500">{l.kha_dung}</td>
                      <td className="p-2 text-right font-bold text-emerald-700">{l.so_luong_yeu_cau}</td>
                      <td className="p-2 text-right">
                        <button onClick={() => setLines(lines.filter((_, i) => i !== idx))} className="text-slate-400 hover:text-rose-600">
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          <div className="mt-4 pt-3 border-t border-slate-200 flex justify-end">
            <button onClick={submitTransfer} disabled={!lines.length} className="btn-primary">
              <Send className="w-4 h-4" /> Gửi duyệt & Giữ chỗ tồn kho nguồn
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
