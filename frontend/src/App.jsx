import React, { useEffect, useState } from 'react'
import {
  Pill, ShoppingCart, PackageCheck, Boxes, ClipboardCheck,
  ArrowLeftRight, Truck, BarChart3, Shield, LogOut, CheckCircle2,
  AlertCircle, ShieldCheck, ExternalLink
} from 'lucide-react'
import { api, getToken, setToken } from './api'
import LoginPage from './pages/LoginPage'
import PosPage from './pages/PosPage'
import ProcurementPage from './pages/ProcurementPage'
import InventoryBatchesPage from './pages/InventoryBatchesPage'
import AuditPage from './pages/AuditPage'
import TransferCreatePage from './pages/TransferCreatePage'
import TransferManagePage from './pages/TransferManagePage'
import ReportsPage from './pages/ReportsPage'
import AdminRbacPage from './pages/AdminRbacPage'

const NAV_GROUPS = [
  {
    group: 'Bán hàng & Quầy thuốc',
    items: [
      { id: 'pos', label: 'Bán hàng POS', sub: 'FEFO • Đơn Rx • Dị ứng', icon: ShoppingCart },
    ],
  },
  {
    group: 'Mua hàng & Nhập lô',
    items: [
      { id: 'procurement', label: 'Đơn mua PO & QC', sub: 'Duyệt PO • Kiểm nghiệm lô', icon: PackageCheck },
    ],
  },
  {
    group: 'Kho dược & Điều chuyển',
    items: [
      { id: 'batches', label: 'Tồn kho theo Lô', sub: 'Thực tế • Giữ chỗ • HSD', icon: Boxes },
      { id: 'audit', label: 'Kiểm kê kho', sub: 'Đối soát & duyệt lệch', icon: ClipboardCheck },
      { id: 'transfer-create', label: 'Lập Điều chuyển', sub: 'Giữ chỗ kho nguồn', icon: ArrowLeftRight },
      { id: 'transfer-manage', label: 'Duyệt ĐC & Tiêu hủy', sub: 'Xuất–nhận 2 đầu • Hủy lô', icon: Truck },
    ],
  },
  {
    group: 'Quản trị & Báo cáo',
    items: [
      { id: 'reports', label: 'Báo cáo & HSD', sub: 'Lãi gộp COGS • Audit Log', icon: BarChart3 },
      { id: 'rbac', label: 'Tài khoản & RBAC', sub: 'Nhân viên • Phân quyền', icon: Shield },
    ],
  },
]

const ALL_NAV = NAV_GROUPS.flatMap(g => g.items)
const API_DOCS_URL = `${import.meta.env.VITE_API_BASE || 'http://localhost:8000'}/docs`

export default function App() {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(true)
  const [page, setPage] = useState('pos')
  const [toast, setToast] = useState(null)

  function notify(msg, type = 'ok') {
    setToast({ msg, type })
    setTimeout(() => setToast(null), 4500)
  }

  useEffect(() => {
    async function boot() {
      if (!getToken()) { setChecking(false); return }
      try {
        const me = await api('/api/v1/auth/me')
        setUser(me)
      } catch {
        setToken('')
      } finally {
        setChecking(false)
      }
    }
    boot()
  }, [])

  async function logout() {
    try { await api('/api/v1/auth/logout', { method: 'POST' }) } catch {}
    setToken('')
    setUser(null)
  }

  if (checking) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-3 bg-slate-50 text-slate-500">
        <div className="w-10 h-10 rounded-xl bg-emerald-600 text-white flex items-center justify-center shadow-md animate-pulse">
          <Pill className="w-5 h-5" />
        </div>
        <div className="text-sm font-medium">Đang khởi động PCMS...</div>
      </div>
    )
  }

  if (!user) {
    return <LoginPage onLogin={u => { setUser(u); setPage('pos') }} />
  }

  const currentNav = ALL_NAV.find(i => i.id === page) || ALL_NAV[0]

  return (
    <div className="min-h-screen flex bg-slate-100/90">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-900 text-slate-200 flex flex-col shrink-0 border-r border-slate-800">
        <div className="px-4 py-4 border-b border-slate-800 flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center text-white shadow-sm">
            <Pill className="w-5 h-5" />
          </div>
          <div>
            <div className="font-bold text-white tracking-tight leading-tight">PCMS v2.0</div>
            <div className="text-[11px] text-emerald-400 font-medium">Chuỗi Nhà thuốc GPP</div>
          </div>
        </div>

        <nav className="flex-1 px-3 py-3 space-y-4 overflow-y-auto">
          {NAV_GROUPS.map(section => (
            <div key={section.group}>
              <div className="px-3 mb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                {section.group}
              </div>
              <div className="space-y-1">
                {section.items.map(item => {
                  const Icon = item.icon
                  const active = page === item.id
                  return (
                    <button
                      key={item.id}
                      onClick={() => setPage(item.id)}
                      className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg text-left transition-all ${
                        active
                          ? 'bg-emerald-600 text-white shadow-sm ring-1 ring-emerald-500/40'
                          : 'text-slate-300 hover:bg-slate-800/90 hover:text-white'
                      }`}
                    >
                      <Icon className="w-4 h-4 shrink-0" />
                      <div className="min-w-0">
                        <div className="text-xs font-semibold truncate">{item.label}</div>
                        <div className={`text-[10px] truncate ${active ? 'text-emerald-100' : 'text-slate-500'}`}>{item.sub}</div>
                      </div>
                    </button>
                  )
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="p-3 border-t border-slate-800 bg-slate-950/50">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-full bg-emerald-600/20 border border-emerald-500/40 text-emerald-300 flex items-center justify-center text-xs font-bold shrink-0">
              {(user.ho_ten || 'U').trim().split(' ').slice(-1)[0][0]}
            </div>
            <div className="min-w-0">
              <div className="text-xs font-bold text-white truncate">{user.ho_ten}</div>
              <div className="text-[11px] text-emerald-400 truncate">
                {(user.roles || []).join(', ')} • @{user.ten_dang_nhap}
              </div>
            </div>
          </div>
          <button
            onClick={logout}
            className="mt-3 w-full flex items-center justify-center gap-1.5 rounded-lg bg-slate-800 hover:bg-rose-600 text-slate-200 py-1.5 text-xs font-medium transition"
          >
            <LogOut className="w-3.5 h-3.5" /> Đăng xuất phiên
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 h-screen overflow-hidden">
        {/* Top Bar */}
        <header className="h-14 bg-white border-b border-slate-200/90 px-6 flex items-center justify-between shrink-0">
          <div className="min-w-0">
            <h1 className="text-sm font-bold text-slate-900 truncate">{currentNav.label}</h1>
            <p className="text-[11px] text-slate-500 truncate">{currentNav.sub}</p>
          </div>
          <div className="flex items-center gap-2.5">
            <span className="hidden sm:inline-flex items-center gap-1.5 rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1 text-[11px] font-semibold text-emerald-700">
              <ShieldCheck className="w-3.5 h-3.5" /> GPP • FEFO • Single-Session
            </span>
            <a
              href={API_DOCS_URL}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 hover:bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-600 transition"
            >
              Swagger API <ExternalLink className="w-3 h-3" />
            </a>
          </div>
        </header>

        {/* Floating Toast */}
        {toast && (
          <div className={`fixed top-16 right-6 z-50 max-w-md rounded-xl px-4 py-3 text-xs font-semibold flex items-center gap-2 shadow-lg border ${
            toast.type === 'error'
              ? 'bg-rose-50 border-rose-200 text-rose-800'
              : 'bg-emerald-50 border-emerald-200 text-emerald-800'
          }`}>
            {toast.type === 'error' ? <AlertCircle className="w-4 h-4 shrink-0" /> : <CheckCircle2 className="w-4 h-4 shrink-0" />}
            <span>{toast.msg}</span>
          </div>
        )}

        <main className="flex-1 p-6 overflow-y-auto">
          {page === 'pos' && <PosPage user={user} onNotify={notify} />}
          {page === 'procurement' && <ProcurementPage user={user} onNotify={notify} />}
          {page === 'batches' && <InventoryBatchesPage onNotify={notify} />}
          {page === 'audit' && <AuditPage onNotify={notify} />}
          {page === 'transfer-create' && <TransferCreatePage onNotify={notify} onCreated={() => setPage('transfer-manage')} />}
          {page === 'transfer-manage' && <TransferManagePage onNotify={notify} />}
          {page === 'reports' && <ReportsPage onNotify={notify} />}
          {page === 'rbac' && <AdminRbacPage onNotify={notify} />}
        </main>
      </div>
    </div>
  )
}
