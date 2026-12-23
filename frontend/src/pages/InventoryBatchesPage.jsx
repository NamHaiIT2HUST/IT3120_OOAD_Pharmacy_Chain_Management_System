import React, { useEffect, useState } from 'react'
import { Boxes, Search, Filter } from 'lucide-react'
import { api, fmtVND } from '../api'

export default function InventoryBatchesPage({ onNotify }) {
  const [batches, setBatches] = useState([])
  const [khoId, setKhoId] = useState('')
  const [maxDays, setMaxDays] = useState('')
  const [q, setQ] = useState('')

  async function load() {
    try {
      const params = new URLSearchParams()
      if (khoId) params.set('kho_id', khoId)
      if (maxDays) params.set('max_days', maxDays)
      if (q.trim()) params.set('q', q.trim())
      const data = await api(`/api/v1/inventory/batches?${params.toString()}`)
      setBatches(data)
    } catch (e) { onNotify(e.message, 'error') }
  }

  useEffect(() => { load() }, [khoId, maxDays, q])

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Tra cứu Tồn kho theo Lô & Hạn sử dụng (UC301 / UI301)</h1>
        <p className="text-xs text-slate-500">Theo dõi chi tiết Thực tế, Giữ chỗ (Reserve điều chuyển) và Tồn khả dụng theo từng lô trên toàn chuỗi.</p>
      </div>

      <div className="card p-4">
        <div className="flex flex-wrap items-center gap-3 mb-4">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
            <input className="input pl-10 text-xs" placeholder="Tìm theo tên thuốc hoặc số lô..." value={q} onChange={e => setQ(e.target.value)} />
          </div>
          <div className="flex items-center gap-2">
            <Filter className="w-4 h-4 text-slate-400" />
            <select className="input w-44 text-xs" value={khoId} onChange={e => setKhoId(e.target.value)}>
              <option value="">Tất cả kho chuỗi</option>
              <option value="1">Kho Tổng Hà Nội</option>
              <option value="2">Kho CN Cầu Giấy</option>
              <option value="3">Kho CN Hai Bà Trưng</option>
            </select>
            <select className="input w-44 text-xs" value={maxDays} onChange={e => setMaxDays(e.target.value)}>
              <option value="">Mọi hạn sử dụng</option>
              <option value="30">Cận hạn ≤ 30 ngày</option>
              <option value="60">Cận hạn ≤ 60 ngày</option>
              <option value="90">Cận hạn ≤ 90 ngày</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left border-collapse">
            <thead>
              <tr className="bg-slate-100 text-slate-600 uppercase text-[11px]">
                <th className="p-2.5 rounded-tl-lg">Kho / Chi nhánh</th>
                <th className="p-2.5">Thuốc</th>
                <th className="p-2.5">Số lô</th>
                <th className="p-2.5">Hạn dùng (HSD)</th>
                <th className="p-2.5 text-right">Thực tế</th>
                <th className="p-2.5 text-right">Giữ chỗ</th>
                <th className="p-2.5 text-right">Khả dụng</th>
                <th className="p-2.5 text-right">Giá vốn</th>
                <th className="p-2.5 rounded-tr-lg text-center">Trạng thái lô</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {batches.map((b, idx) => {
                const statusBadge = b.trang_thai_lo === 'HET_HAN' || b.so_ngay_con_lai <= 0
                  ? 'badge-danger'
                  : b.trang_thai_lo === 'CACH_LY'
                    ? 'badge-warn'
                    : b.so_ngay_con_lai <= 30
                      ? 'badge-warn'
                      : 'badge-ok'
                return (
                  <tr key={`${b.kho_id}-${b.lo_id}-${idx}`} className="hover:bg-slate-50">
                    <td className="p-2.5 font-medium text-slate-700">{b.ten_kho}</td>
                    <td className="p-2.5 font-semibold text-slate-900">{b.ten_thuoc}</td>
                    <td className="p-2.5 font-mono text-slate-700">{b.so_lo}</td>
                    <td className="p-2.5">
                      <div>{b.han_dung}</div>
                      <div className={`text-[10px] font-semibold ${b.so_ngay_con_lai <= 0 ? 'text-rose-600' : b.so_ngay_con_lai <= 30 ? 'text-amber-600' : 'text-slate-400'}`}>
                        {b.so_ngay_con_lai <= 0 ? `Quá hạn ${Math.abs(b.so_ngay_con_lai)} ngày` : `Còn ${b.so_ngay_con_lai} ngày`}
                      </div>
                    </td>
                    <td className="p-2.5 text-right font-semibold">{b.so_luong} {b.don_vi_co_so}</td>
                    <td className="p-2.5 text-right text-amber-700 font-semibold">{b.giu_cho}</td>
                    <td className="p-2.5 text-right font-bold text-emerald-700">{b.kha_dung}</td>
                    <td className="p-2.5 text-right text-slate-600">{fmtVND(b.gia_von)}</td>
                    <td className="p-2.5 text-center">
                      <span className={statusBadge}>{b.trang_thai_lo}</span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
