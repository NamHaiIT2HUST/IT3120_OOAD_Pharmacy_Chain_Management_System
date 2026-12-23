import React, { useState } from 'react'
import { ShieldCheck, Lock, User, Pill, ArrowRight } from 'lucide-react'
import { api, setToken } from '../api'

const DEMO_ACCOUNTS = [
  { u: 'admin', label: 'Quản trị viên (Admin)', desc: 'Toàn quyền hệ thống, RBAC, Báo cáo' },
  { u: 'duocsi_cg', label: 'Dược sĩ (Cầu Giấy)', desc: 'Bán hàng POS, Đơn Rx, Ca làm việc' },
  { u: 'quanly_cg', label: 'Quản lý CN (Cầu Giấy)', desc: 'Duyệt PO, Điều chuyển, Kiểm kê, Tiêu hủy' },
  { u: 'kho_cg', label: 'Thủ kho (Cầu Giấy)', desc: 'Tiếp nhận lô QC, Kiểm kê, Lập điều chuyển' },
  { u: 'muahang_tk', label: 'NV Mua hàng (Kho Tổng)', desc: 'Lập đơn đặt hàng PO & NCC' },
]

export default function LoginPage({ onLogin }) {
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('123456')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(e, u = username, p = password) {
    if (e) e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await api('/api/v1/auth/login', {
        method: 'POST',
        body: { ten_dang_nhap: u, mat_khau: p, thiet_bi: 'PCMS Web Desktop' },
      })
      setToken(res.access_token)
      onLogin(res.user)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-emerald-950 via-teal-900 to-slate-900 flex items-center justify-center p-6">
      <div className="w-full max-w-4xl grid grid-cols-1 md:grid-cols-5 bg-white rounded-2xl shadow-2xl overflow-hidden">
        <div className="md:col-span-2 bg-emerald-700 text-white p-8 flex flex-col justify-between">
          <div>
            <div className="inline-flex items-center gap-2.5 bg-white/15 px-3 py-1.5 rounded-full text-xs font-semibold mb-6">
              <Pill className="w-4 h-4" /> PCMS v2.0 • GPP Compliant
            </div>
            <h1 className="text-2xl font-bold leading-snug">
              Hệ thống Quản lý Chuỗi Nhà thuốc
            </h1>
            <p className="text-emerald-100 text-sm mt-3 leading-relaxed">
              Quản trị bán lẻ POS theo lô FEFO, kiểm soát thuốc kê đơn Rx, cảnh báo dị ứng hoạt chất, điều chuyển 2 đầu & phân quyền RBAC.
            </p>
          </div>
          <div className="space-y-2 text-xs text-emerald-100 border-t border-white/20 pt-4">
            <div className="flex items-center gap-2"><ShieldCheck className="w-4 h-4" /> Bảo mật phiên đơn (Single Session — BR20)</div>
            <div>SOICT - HUST • Nhóm 15 • PTTK Hệ thống</div>
          </div>
        </div>

        <div className="md:col-span-3 p-8">
          <h2 className="text-xl font-bold text-slate-900">Đăng nhập hệ thống (UC401)</h2>
          <p className="text-sm text-slate-500 mt-1">Chọn tài khoản demo bên dưới hoặc nhập thông tin đăng nhập.</p>

          <form onSubmit={submit} className="mt-5 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Tên đăng nhập</label>
              <div className="relative">
                <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                <input className="input pl-10" value={username} onChange={e => setUsername(e.target.value)} required />
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Mật khẩu</label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                <input type="password" className="input pl-10" value={password} onChange={e => setPassword(e.target.value)} required />
              </div>
            </div>
            {error && (
              <div className="rounded-lg bg-rose-50 border border-rose-200 px-3 py-2 text-xs text-rose-700 font-medium">
                {error}
              </div>
            )}
            <button type="submit" disabled={loading} className="btn-primary w-full py-2.5">
              {loading ? 'Đang xác thực...' : 'Đăng nhập'} <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <div className="mt-6 pt-5 border-t border-slate-200">
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-400 mb-2.5">
              Đăng nhập nhanh theo vai trò (Mật khẩu: 123456)
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {DEMO_ACCOUNTS.map((acc, idx) => (
                <button
                  key={acc.u}
                  type="button"
                  onClick={() => { setUsername(acc.u); setPassword('123456'); submit(null, acc.u, '123456') }}
                  className={`text-left p-2.5 rounded-lg border border-slate-200 hover:border-emerald-500 hover:bg-emerald-50/60 transition ${
                    idx === DEMO_ACCOUNTS.length - 1 ? 'sm:col-span-2' : ''
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-bold text-slate-800">{acc.label}</span>
                    <span className="text-[10px] font-mono text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded">@{acc.u}</span>
                  </div>
                  <div className="text-[11px] text-slate-500 mt-0.5">{acc.desc}</div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
