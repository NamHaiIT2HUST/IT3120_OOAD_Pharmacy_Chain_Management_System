import React, { useEffect, useState } from 'react'
import { CheckCircle2, XCircle, Truck, PackageCheck, Flame } from 'lucide-react'
import { api } from '../api'

export default function TransferManagePage({ onNotify }) {
  const [transfers, setTransfers] = useState([])
  const [disposals, setDisposals] = useState([])
  const [tab, setTab] = useState('transfers')

  async function load() {
    try {
      const [tList, dList] = await Promise.all([
        api('/api/v1/inventory/transfers'),
        api('/api/v1/inventory/disposals'),
      ])
      setTransfers(tList)
      setDisposals(dList)
    } catch (e) { onNotify(e.message, 'error') }
  }

  useEffect(() => { load() }, [])

  async function approve(id, decision) {
    try {
      await api(`/api/v1/inventory/transfers/${id}/approve`, {
        method: 'PATCH',
        body: { quyet_dinh: decision, ly_do_tu_choi: decision === 'TU_CHOI' ? 'Kho nguồn cần giữ hàng' : null },
      })
      onNotify(`Phiếu điều chuyển #${id} → ${decision}.`, 'ok')
      load()
    } catch (e) { onNotify(e.message, 'error') }
  }

  async function dispatch(id) {
    try {
      await api(`/api/v1/inventory/transfers/${id}/dispatch`, { method: 'PATCH' })
      onNotify(`Đã xác nhận XUẤT kho nguồn cho phiếu #${id} (Đầu 1 — BR18).`, 'ok')
      load()
    } catch (e) { onNotify(e.message, 'error') }
  }

  async function receive(t, mismatch = false) {
    try {
      const lines = t.lines.map(l => ({
        lo_id: l.lo_id,
        so_luong_nhan: mismatch ? Math.max(0, (l.so_luong_xuat || l.so_luong_yeu_cau) - 2) : (l.so_luong_xuat || l.so_luong_yeu_cau),
      }))
      await api(`/api/v1/inventory/transfers/${t.id}/receive`, {
        method: 'PATCH',
        body: {
          lines,
          bien_ban_doi_soat: mismatch ? 'Vỡ 2 đơn vị trong quá trình vận chuyển — đã lập biên bản đối soát' : null,
        },
      })
      onNotify(`Đã xác nhận NHẬN hàng tại kho đích cho ${t.ma_phieu} (Đầu 2 — BR18).`, 'ok')
      load()
    } catch (e) { onNotify(e.message, 'error') }
  }

  async function handleDisposal(id, action) {
    try {
      await api(`/api/v1/inventory/disposals/${id}/approve?action=${action}`, { method: 'PATCH' })
      onNotify(`Đã thực hiện ${action} cho phiếu hủy #${id}.`, 'ok')
      load()
    } catch (e) { onNotify(e.message, 'error') }
  }

  const badgeFor = st => ({
    CHO_DUYET: 'badge-warn',
    DA_DUYET: 'badge-info',
    DA_XUAT: 'badge-info',
    DA_NHAN: 'badge-ok',
    TU_CHOI: 'badge-danger',
    DA_HUY: 'badge-danger',
  }[st] || 'badge-info')

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-bold text-slate-900">Duyệt, Xác nhận Điều chuyển 2 đầu & Tiêu hủy (UC304–UC305)</h1>
          <p className="text-xs text-slate-500">Quy trình 4 bước: Chờ duyệt → Đã duyệt → Xuất kho nguồn → Nhận kho đích (đối soát lệch nếu có — BR18).</p>
        </div>
        <div className="flex items-center gap-1 bg-slate-200/70 p-1 rounded-lg">
          <button onClick={() => setTab('transfers')} className={`px-3 py-1.5 rounded-md text-xs font-semibold ${tab === 'transfers' ? 'bg-white text-emerald-700 shadow-sm' : 'text-slate-600'}`}>
            Điều chuyển 2 đầu ({transfers.length})
          </button>
          <button onClick={() => setTab('disposals')} className={`px-3 py-1.5 rounded-md text-xs font-semibold ${tab === 'disposals' ? 'bg-white text-rose-700 shadow-sm' : 'text-slate-600'}`}>
            Phiếu Tiêu hủy ({disposals.length})
          </button>
        </div>
      </div>

      {tab === 'transfers' ? (
        <div className="space-y-3">
          {transfers.map(t => (
            <div key={t.id} className="card p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-sm text-slate-900">{t.ma_phieu}</span>
                    <span className={badgeFor(t.trang_thai)}>{t.trang_thai}</span>
                  </div>
                  <div className="text-xs text-slate-600 mt-1">
                    <strong>{t.ten_kho_nguon}</strong> → <strong>{t.ten_kho_dich}</strong> • Lý do: {t.ly_do_dieu_chuyen || 'Điều phối tồn kho'}
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {t.trang_thai === 'CHO_DUYET' && (
                    <>
                      <button onClick={() => approve(t.id, 'DA_DUYET')} className="btn-primary py-1.5 text-xs">
                        <CheckCircle2 className="w-3.5 h-3.5" /> Phê duyệt
                      </button>
                      <button onClick={() => approve(t.id, 'TU_CHOI')} className="btn-danger py-1.5 text-xs">
                        <XCircle className="w-3.5 h-3.5" /> Từ chối (Nhả giữ chỗ)
                      </button>
                    </>
                  )}
                  {t.trang_thai === 'DA_DUYET' && (
                    <button onClick={() => dispatch(t.id)} className="btn-primary py-1.5 text-xs bg-sky-600 hover:bg-sky-700">
                      <Truck className="w-3.5 h-3.5" /> Xác nhận Xuất kho nguồn (Đầu 1)
                    </button>
                  )}
                  {t.trang_thai === 'DA_XUAT' && (
                    <>
                      <button onClick={() => receive(t, false)} className="btn-primary py-1.5 text-xs">
                        <PackageCheck className="w-3.5 h-3.5" /> Xác nhận Nhận đủ (Đầu 2)
                      </button>
                      <button onClick={() => receive(t, true)} className="btn-secondary py-1.5 text-xs">
                        Nhận lệch + Đối soát
                      </button>
                    </>
                  )}
                </div>
              </div>

              <div className="mt-3 overflow-x-auto">
                <table className="w-full text-xs text-left">
                  <thead>
                    <tr className="bg-slate-50 text-slate-500 text-[11px]">
                      <th className="p-2">Thuốc</th>
                      <th className="p-2">Số lô</th>
                      <th className="p-2 text-right">SL Yêu cầu</th>
                      <th className="p-2 text-right">SL Đã xuất</th>
                      <th className="p-2 text-right">SL Thực nhận</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {t.lines.map((l, i) => (
                      <tr key={i}>
                        <td className="p-2 font-medium">{l.ten_thuoc}</td>
                        <td className="p-2 font-mono">{l.so_lo}</td>
                        <td className="p-2 text-right">{l.so_luong_yeu_cau}</td>
                        <td className="p-2 text-right">{l.so_luong_xuat ?? '—'}</td>
                        <td className="p-2 text-right font-semibold text-emerald-700">{l.so_luong_nhan ?? '—'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {t.bien_ban_doi_soat && (
                <div className="mt-2 text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded px-3 py-1.5">
                  Biên bản đối soát: {t.bien_ban_doi_soat}
                </div>
              )}
            </div>
          ))}
        </div>
      ) : (
        <div className="card p-4 space-y-3">
          <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
            <Flame className="w-4 h-4 text-rose-600" /> Phiếu Tiêu hủy thuốc hết hạn / hư hỏng (UC305 / BR19)
          </div>
          {disposals.length === 0 ? (
            <div className="text-xs text-slate-400">Chưa có phiếu tiêu hủy nào.</div>
          ) : disposals.map(d => (
            <div key={d.id} className="p-3 rounded-lg border border-slate-200 flex items-center justify-between">
              <div className="text-xs">
                <span className="font-bold">{d.ma_phieu}</span> • {d.lines.map(l => `${l.ten_thuoc} (${l.so_lo}: ${l.so_luong})`).join(', ')}
              </div>
              <div className="flex items-center gap-2">
                <span className={badgeFor(d.trang_thai)}>{d.trang_thai}</span>
                {d.trang_thai === 'CHO_DUYET' && <button onClick={() => handleDisposal(d.id, 'APPROVE')} className="btn-primary py-1 text-xs">Duyệt hủy</button>}
                {d.trang_thai === 'DA_DUYET' && <button onClick={() => handleDisposal(d.id, 'EXECUTE')} className="btn-danger py-1 text-xs">Thực hiện tiêu hủy</button>}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
