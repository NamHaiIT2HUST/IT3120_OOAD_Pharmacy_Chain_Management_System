import React, { useEffect, useState } from 'react'
import { BarChart3, TrendingUp, AlertTriangle, Activity, DollarSign } from 'lucide-react'
import { api, fmtVND } from '../api'

export default function ReportsPage({ onNotify }) {
  const [rev, setRev] = useState(null)
  const [alerts, setAlerts] = useState([])
  const [logs, setLogs] = useState([])
  const [threshold, setThreshold] = useState(90)

  async function load() {
    try {
      const [r, a, l] = await Promise.all([
        api('/api/v1/reports/revenue'),
        api('/api/v1/reports/expiry-alerts'),
        api('/api/v1/reports/audit-logs?limit=15'),
      ])
      setRev(r)
      setAlerts(a)
      setLogs(l)
    } catch (e) { onNotify(e.message, 'error') }
  }

  useEffect(() => { load() }, [])

  const filteredAlerts = alerts.filter(it => it.so_ngay_con_lai <= threshold)
  const expiredCount = alerts.filter(it => it.so_ngay_con_lai <= 0).length
  const marginPct = rev?.tong_doanh_thu ? ((rev.tong_lai_gop / rev.tong_doanh_thu) * 100).toFixed(1) : '0.0'

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Báo cáo Doanh thu, Lãi gộp, Cảnh báo HSD & Nhật ký Hệ thống (UC404–UC405)</h1>
        <p className="text-xs text-slate-500">Tổng hợp doanh thu, giá vốn theo lô FEFO, biên lợi nhuận gộp toàn chuỗi và cảnh báo lô cận hạn 30/60/90 ngày.</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="card p-4">
          <div className="text-xs font-semibold text-slate-500 flex items-center justify-between">
            Tổng doanh thu chuỗi <DollarSign className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="text-2xl font-extrabold text-slate-900 mt-1">{fmtVND(rev?.tong_doanh_thu)}</div>
          <div className="text-[11px] text-emerald-700 mt-1">{rev?.tong_hoa_don || 0} hóa đơn đã thanh toán</div>
        </div>
        <div className="card p-4">
          <div className="text-xs font-semibold text-slate-500 flex items-center justify-between">
            Tổng giá vốn (COGS) <BarChart3 className="w-4 h-4 text-sky-600" />
          </div>
          <div className="text-2xl font-extrabold text-slate-900 mt-1">{fmtVND(rev?.tong_gia_von)}</div>
          <div className="text-[11px] text-slate-500 mt-1">Tính chính xác theo từng lô FEFO</div>
        </div>
        <div className="card p-4">
          <div className="text-xs font-semibold text-slate-500 flex items-center justify-between">
            Lợi nhuận gộp <TrendingUp className="w-4 h-4 text-teal-600" />
          </div>
          <div className="text-2xl font-extrabold text-emerald-700 mt-1">{fmtVND(rev?.tong_lai_gop)}</div>
          <div className="text-[11px] text-teal-700 font-semibold mt-1">Biên lãi gộp: {marginPct}%</div>
        </div>
        <div className="card p-4">
          <div className="text-xs font-semibold text-slate-500 flex items-center justify-between">
            Cảnh báo lô HSD (≤ {threshold} ngày) <AlertTriangle className="w-4 h-4 text-amber-600" />
          </div>
          <div className="text-2xl font-extrabold text-amber-600 mt-1">{filteredAlerts.length} lô</div>
          <div className="text-[11px] text-rose-600 font-semibold mt-1">Đã quá hạn: {expiredCount} lô cần tiêu hủy</div>
        </div>
      </div>

      <div className="grid grid-cols-12 gap-4">
        <div className="col-span-12 lg:col-span-7 space-y-4">
          <div className="card p-4">
            <h2 className="text-sm font-bold text-slate-900 mb-3">Hiệu quả kinh doanh theo Chi nhánh (UC404)</h2>
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="bg-slate-100 text-slate-600 uppercase text-[11px]">
                  <th className="p-2">Chi nhánh</th>
                  <th className="p-2 text-right">Số HĐ</th>
                  <th className="p-2 text-right">Doanh thu</th>
                  <th className="p-2 text-right">Giá vốn</th>
                  <th className="p-2 text-right">Lãi gộp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(rev?.theo_chi_nhanh || []).map((b, i) => (
                  <tr key={i}>
                    <td className="p-2 font-semibold text-slate-900">{b.ten_chi_nhanh}</td>
                    <td className="p-2 text-right">{b.so_hoa_don}</td>
                    <td className="p-2 text-right font-semibold">{fmtVND(b.doanh_thu)}</td>
                    <td className="p-2 text-right text-slate-500">{fmtVND(b.gia_von)}</td>
                    <td className="p-2 text-right font-bold text-emerald-700">{fmtVND(b.lai_gop)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card p-4">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-500" /> Cảnh báo Hạn sử dụng (UC405)
              </h2>
              <div className="flex items-center gap-1">
                {[30, 60, 90].map(d => (
                  <button key={d} onClick={() => setThreshold(d)} className={`px-2.5 py-1 rounded text-xs font-semibold ${threshold === d ? 'bg-amber-600 text-white' : 'bg-slate-100 text-slate-600'}`}>
                    ≤ {d} ngày
                  </button>
                ))}
              </div>
            </div>
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="bg-slate-100 text-slate-600 uppercase text-[11px]">
                  <th className="p-2">Kho</th>
                  <th className="p-2">Thuốc</th>
                  <th className="p-2">Số lô</th>
                  <th className="p-2">HSD</th>
                  <th className="p-2 text-right">Tồn</th>
                  <th className="p-2 text-center">Mức cảnh báo</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredAlerts.map((it, i) => (
                  <tr key={i}>
                    <td className="p-2">{it.kho}</td>
                    <td className="p-2 font-semibold">{it.thuoc}</td>
                    <td className="p-2 font-mono">{it.so_lo}</td>
                    <td className="p-2">{it.han_dung}</td>
                    <td className="p-2 text-right font-semibold">{it.so_luong}</td>
                    <td className="p-2 text-center">
                      <span className={it.muc_canh_bao === 'HET_HAN' || it.muc_canh_bao === 'CAN_30' ? 'badge-danger' : 'badge-warn'}>
                        {it.muc_canh_bao}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="col-span-12 lg:col-span-5 card p-4">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-3">
            <Activity className="w-4 h-4 text-emerald-600" /> Nhật ký Truy vết — Audit Log (BR22)
          </h2>
          <div className="space-y-2 max-h-[460px] overflow-y-auto pr-1">
            {logs.map(lg => (
              <div key={lg.id} className="p-2.5 rounded-lg border border-slate-200 bg-slate-50/70 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-slate-800">{lg.hanh_dong}</span>
                  <span className="text-[10px] text-slate-400 font-mono">{lg.thoi_gian?.slice(0, 19).replace('T', ' ')}</span>
                </div>
                <div className="text-slate-600 mt-0.5">
                  Tài khoản: <strong>{lg.tai_khoan}</strong> • Đối tượng: <span className="font-mono text-emerald-700">{lg.doi_tuong}#{lg.doi_tuong_id}</span>
                  {lg.trang_thai_sau && <span> → <strong>{lg.trang_thai_sau}</strong></span>}
                </div>
                {lg.ghi_chu && <div className="text-[11px] text-slate-500 mt-0.5">{lg.ghi_chu}</div>}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
