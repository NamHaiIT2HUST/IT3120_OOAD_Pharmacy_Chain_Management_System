import React, { useState } from 'react'
import { ShieldCheck, Lock, User, Pill, ArrowRight, CheckCircle2 } from 'lucide-react'
import { api, setToken } from '../api'

export default function LoginPage({ onLogin }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await api('/api/v1/auth/login', {
        method: 'POST',
        body: { ten_dang_nhap: username.trim(), mat_khau: password, thiet_bi: 'PCMS Web Desktop' },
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
      <div className="w-full max-w-3xl grid grid-cols-1 md:grid-cols-5 bg-white rounded-2xl shadow-2xl overflow-hidden">
        <div className="md:col-span-2 bg-emerald-700 text-white p-8 flex flex-col justify-between">
          <div>
            <div className="inline-flex items-center gap-2 bg-white/15 px-3 py-1.5 rounded-full text-xs font-semibold mb-6">
              <Pill className="w-4 h-4" /> PCMS v2.0 • GPP
            </div>
            <h1 className="text-2xl font-bold leading-snug">
              Hệ thống Quản lý Chuỗi Nhà thuốc
            </h1>
            <p className="text-emerald-100 text-sm mt-3 leading-relaxed">
              Quản trị bán lẻ POS theo lô FEFO, kiểm soát thuốc kê đơn Rx, cảnh báo dị ứng hoạt chất, điều chuyển 2 đầu và phân quyền RBAC.
            </p>
          </div>
          <div className="space-y-2 text-xs text-emerald-100 border-t border-white/20 pt-4 mt-8">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 shrink-0" /> Bảo mật phiên đăng nhập đơn
            </div>
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 shrink-0" /> Tuân thủ Thông tư 02/2018/TT-BYT
            </div>
          </div>
        </div>

        <div className="md:col-span-3 p-8 md:p-10 flex flex-col justify-center">
          <h2 className="text-2xl font-bold text-slate-900">Đăng nhập hệ thống</h2>
          <p className="text-sm text-slate-500 mt-1">
            Vui lòng nhập tài khoản nhân viên được cấp để tiếp tục.
          </p>

          <form onSubmit={submit} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1.5">Tên đăng nhập</label>
              <div className="relative">
                <User className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                <input
                  className="input pl-10"
                  placeholder="Nhập tên đăng nhập"
                  autoComplete="username"
                  value={username}
                  onChange={e => setUsername(e.target.value)}
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1.5">Mật khẩu</label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
                <input
                  type="password"
                  className="input pl-10"
                  placeholder="Nhập mật khẩu"
                  autoComplete="current-password"
                  value={password}
                  onChange={e => setPassword(e.target.value)}
                  required
                />
              </div>
            </div>

            {error && (
              <div className="rounded-lg bg-rose-50 border border-rose-200 px-3 py-2 text-xs text-rose-700 font-medium">
                {error}
              </div>
            )}

            <button type="submit" disabled={loading} className="btn-primary w-full py-2.5 mt-2">
              {loading ? 'Đang xác thực...' : 'Đăng nhập'} <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <div className="mt-6 pt-4 border-t border-slate-100 text-[11px] text-slate-400 text-center">
            Liên hệ Quản trị viên hệ thống nếu bạn quên mật khẩu hoặc cần cấp quyền truy cập.
          </div>
        </div>
      </div>
    </div>
  )
}
