import React, { useEffect, useState } from 'react'
import { ClipboardCheck, CheckCircle2, Plus } from 'lucide-react'
import { api } from '../api'

export default function AuditPage({ onNotify }) {
  const [khoId, setKhoId] = useState(2)
  const [batches, setBatches] = useState([])
  const [counts, setCounts] = useState({})
  const [reasons, setReasons] = useState({})
  const [audits, setAudits] = useState([])

  async function load() {
    try {
      const [bList, aList] = await Promise.all([
        api(`/api/v1/inventory/batches?kho_id=${khoId}`),
        api('/api/v1/inventory/audits'),
      ])
      setBatches(bList.slice(0, 8))
      const initC = {}
      bList.slice(0, 8).forEach(b => { initC[b.lo_id] = b.so_luong })
      setCounts(initC)
      setAudits(aList)
    } catch (e) { onNotify(e.message, 'error') }
  }

  useEffect(() => { load() }, [khoId])

  async function submitAudit() {
    const lines = batches.map(b => ({
      lo_id: b.lo_id,
      so_thuc_te: Number(counts[b.lo_id] ?? b.so_luong),
      ly_do: reasons[b.lo_id] || null,
    }))
    try {
      const res = await api('/api/v1/inventory/audits', {
        method: 'POST',
        body: { kho_id: Number(khoId), lines },
      })
      onNotify(`Đã lập biên bản kiểm kê ${res.ma_bb} (Chờ duyệt).`, 'ok')
      load()
    } catch (e) { onNotify(e.message, 'error') }
  }

  async function approveAudit(id) {
    try {
      await api(`/api/v1/inventory/audits/${id}/approve`, { method: 'PATCH' })
      onNotify(`Đã duyệt biên bản kiểm kê #${id} và cập nhật tồn kho.`, 'ok')
      load()
    } catch (e) { onNotify(e.message, 'error') }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Kiểm kê kho theo Lô & Đối soát Chênh lệch (UC302 / UI302)</h1>
          <p className="text-xs text-slate-500">Tự động tính chênh lệch (Thực tế − Hệ thống). Dòng có chênh lệch bắt buộc nhập lý do (BR16).</p>
        </div>
        <select className="input w-48 text-xs" value={khoId} onChange={e => setKhoId(Number(e.target.value))}>
          <option value={1}>Kho Tổng Hà Nội</option>
          <option value={2}>Kho CN Cầu Giấy</option>
          <option value={3}>Kho CN Hai Bà Trưng</option>
        </select>
      </div>

      <div className="card p-4">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <ClipboardCheck className="w-4 h-4 text-emerald-600" /> Bảng nhập số liệu kiểm kê thực tế
          </h2>
          <button onClick={submitAudit} className="btn-primary text-xs">
            <Plus className="w-4 h-4" /> Gửi biên bản kiểm kê
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead>
              <tr className="bg-slate-100 text-slate-600 uppercase text-[11px]">
                <th className="p-2.5">Thuốc</th>
                <th className="p-2.5">Số lô</th>
                <th className="p-2.5 text-right">Tồn hệ thống</th>
                <th className="p-2.5 text-center w-28">Số thực tế</th>
                <th className="p-2.5 text-right">Chênh lệch</th>
                <th className="p-2.5">Lý do chênh lệch (Bắt buộc nếu ≠ 0)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {batches.map(b => {
                const actual = Number(counts[b.lo_id] ?? b.so_luong)
                const diff = actual - b.so_luong
                return (
                  <tr key={b.lo_id} className={diff !== 0 ? 'bg-amber-50/60' : ''}>
                    <td className="p-2.5 font-semibold text-slate-900">{b.ten_thuoc}</td>
                    <td className="p-2.5 font-mono">{b.so_lo}</td>
                    <td className="p-2.5 text-right font-semibold">{b.so_luong}</td>
                    <td className="p-2.5 text-center">
                      <input
                        type="number"
                        min={0}
                        className="input py-1 text-xs text-center w-24"
                        value={actual}
                        onChange={e => setCounts({ ...counts, [b.lo_id]: Number(e.target.value) })}
                      />
                    </td>
                    <td className={`p-2.5 text-right font-bold ${diff < 0 ? 'text-rose-600' : diff > 0 ? 'text-emerald-600' : 'text-slate-400'}`}>
                      {diff > 0 ? `+${diff}` : diff}
                    </td>
                    <td className="p-2.5">
                      <input
                        className={`input py-1 text-xs ${diff !== 0 && !reasons[b.lo_id] ? 'border-rose-400 bg-rose-50/40' : ''}`}
                        placeholder={diff !== 0 ? 'Bắt buộc nhập lý do (BR16)...' : 'Không chênh lệch'}
                        value={reasons[b.lo_id] || ''}
                        onChange={e => setReasons({ ...reasons, [b.lo_id]: e.target.value })}
                      />
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card p-4">
        <h2 className="text-sm font-bold text-slate-900 mb-3">Danh sách Biên bản kiểm kê</h2>
        <div className="space-y-2">
          {audits.length === 0 ? (
            <div className="text-xs text-slate-400">Chưa có biên bản kiểm kê nào. Hãy điều chỉnh số thực tế ở trên và nhấn "Gửi biên bản kiểm kê".</div>
          ) : audits.map(a => (
            <div key={a.id} className="p-3 rounded-lg border border-slate-200 flex flex-wrap items-center justify-between gap-2">
              <div className="text-xs">
                <span className="font-bold text-slate-900">{a.ma_bb}</span> • Kho #{a.kho_id} • {a.lines.length} lô kiểm kê
              </div>
              <div className="flex items-center gap-2">
                <span className={a.trang_thai === 'DA_DUYET' ? 'badge-ok' : 'badge-warn'}>{a.trang_thai}</span>
                {a.trang_thai === 'CHO_DUYET' && (
                  <button onClick={() => approveAudit(a.id)} className="btn-primary py-1 text-xs">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Duyệt điều chỉnh tồn
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
