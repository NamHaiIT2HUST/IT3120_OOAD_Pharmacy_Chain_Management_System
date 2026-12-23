import React, { useEffect, useMemo, useState } from 'react'
import {
  Pill, ShoppingCart, PackageCheck, Boxes, ClipboardCheck,
  ArrowLeftRight, Truck, BarChart3, Shield, LogOut, CheckCircle2, AlertCircle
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
    group: 'Bán hàng',
    items: [
      { id: 'pos', label: 'Bán hàng POS', icon: ShoppingCart, perms: ['POS_SELL'] },
    ],
  },
  {
    group: 'Mua hàng',
    items: [
      { id: 'procurement', label: 'Đơn mua & Nhập lô', icon: PackageCheck, perms: ['PO_CREATE', 'PO_APPROVE', 'RECEIPT_CREATE'] },
    ],
  },
  {
    group: 'Kho dược',
    items: [
      { id: 'batches', label: 'Tồn kho theo Lô', icon: Boxes, perms: ['INVENTORY_VIEW'] },
      { id: 'audit', label: 'Kiểm kê kho', icon: ClipboardCheck, perms: ['AUDIT_CREATE', 'AUDIT_APPROVE'] },
      { id: 'transfer-create', label: 'Lập Điều chuyển', icon: ArrowLeftRight, perms: ['TRANSFER_CREATE'] },
      { id: 'transfer-manage', label: 'Duyệt ĐC & Tiêu hủy', icon: Truck, perms: ['TRANSFER_APPROVE', 'DISPOSAL_MANAGE'] },
    ],
  },
  {
    group: 'Quản trị',
    items: [
      { id: 'reports', label: 'Báo cáo & HSD', icon: BarChart3, perms: ['REPORT_VIEW'] },
      { id: 'rbac', label: 'Tài khoản & RBAC', icon: Shield, perms: ['ADMIN_RBAC'] },
    ],
  },
]

const ROLE_LABELS = {
  ADMIN: 'Quản trị viên',
  QUAN_LY: 'Quản lý chi nhánh',
  DUOC_SI: 'Dược sĩ',
  NHAN_VIEN_KHO: 'Nhân viên kho',
  MUA_HANG: 'NV Mua hàng',
}

function getAllowedGroups(user) {
  if (!user) return []
  const isAdmin = (user.roles || []).includes('ADMIN')
  const userPerms = new Set(user.permissions || [])
  return NAV_GROUPS.map(g => ({
    ...g,
    items: g.items.filter(it => isAdmin || it.perms.some(p => userPerms.has(p))),
  })).filter(g => g.items.length > 0)
}

export default function App() {
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(true)
  const [page, setPage] = useState('pos')
  const [toast, setToast] = useState(null)

  function notify(msg, type = 'ok') {
    setToast({ msg, type })
    setTimeout(() => setToast(null), 4000)
  }

  const allowedGroups = useMemo(() => getAllowedGroups(user), [user])
  const allowedItems = useMemo(() => allowedGroups.flatMap(g => g.items), [allowedGroups])

  useEffect(() => {
    async function boot() {
      if (!getToken()) { setChecking(false); return }
      try {
        const me = await api('/api/v1/auth/me')
        setUser(me)
        const first = getAllowedGroups(me).flatMap(g => g.items)[0]
        if (first) setPage(first.id)
      } catch {
        setToken('')
      } finally {
        setChecking(false)
      }
    }
    boot()
  }, [])

  function handleLogin(u) {
    setUser(u)
    const first = getAllowedGroups(u).flatMap(g => g.items)[0]
    setPage(first ? first.id : 'pos')
  }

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
    return <LoginPage onLogin={handleLogin} />
  }

  const currentNav = allowedItems.find(i => i.id === page) || allowedItems[0]
  const roleLabel = (user.roles || []).map(r => ROLE_LABELS[r] || r).join(', ')

  return (
    <div className="min-h-screen flex bg-slate-100/80">
      {/* Sidebar */}
      <aside className="w-56 bg-slate-900 text-slate-200 flex flex-col shrink-0 border-r border-slate-800">
        <div className="h-14 px-4 border-b border-slate-800 flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-500 to-teal-600 flex items-center justify-center text-white shadow-sm">
            <Pill className="w-4 h-4" />
          </div>
          <div>
            <div className="font-bold text-sm text-white leading-tight">PCMS</div>
            <div className="text-[10px] text-emerald-400 font-medium">Quản lý Nhà thuốc</div>
          </div>
        </div>

        <nav className="flex-1 px-2.5 py-3 space-y-4 overflow-y-auto">
          {allowedGroups.map(section => (
            <div key={section.group}>
              <div className="px-2.5 mb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                {section.group}
              </div>
              <div className="space-y-0.5">
                {section.items.map(item => {
                  const Icon = item.icon
                  const active = page === item.id
                  return (
                    <button
                      key={item.id}
                      onClick={() => setPage(item.id)}
                      className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-left text-xs font-medium transition ${
                        active
                          ? 'bg-emerald-600 text-white shadow-sm'
                          : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                      }`}
                    >
                      <Icon className="w-4 h-4 shrink-0" />
                      <span className="truncate">{item.label}</span>
                    </button>
                  )
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="p-3 border-t border-slate-800 bg-slate-950/40">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-full bg-emerald-600/20 border border-emerald-500/40 text-emerald-300 flex items-center justify-center text-xs font-bold shrink-0">
              {(user.ho_ten || 'U').trim().split(' ').slice(-1)[0][0]}
            </div>
            <div className="min-w-0">
              <div className="text-xs font-semibold text-white truncate">{user.ho_ten}</div>
              <div className="text-[10px] text-slate-400 truncate">{roleLabel}</div>
            </div>
          </div>
          <button
            onClick={logout}
            className="mt-2.5 w-full flex items-center justify-center gap-1.5 rounded-lg bg-slate-800 hover:bg-rose-600 text-slate-200 py-1.5 text-xs font-medium transition"
          >
            <LogOut className="w-3.5 h-3.5" /> Đăng xuất
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 h-screen overflow-hidden">
        <header className="h-14 bg-white border-b border-slate-200/80 px-6 flex items-center justify-between shrink-0">
          <h1 className="text-base font-bold text-slate-900 truncate">{currentNav?.label}</h1>
          <span className="inline-flex items-center rounded-full bg-emerald-50 border border-emerald-200 px-3 py-1 text-xs font-semibold text-emerald-700">
            {roleLabel}
          </span>
        </header>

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

        <main className="flex-1 p-5 overflow-y-auto">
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
