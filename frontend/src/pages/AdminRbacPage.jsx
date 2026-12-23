import React, { useEffect, useState } from 'react'
import { Shield, Users, Lock, Unlock, Save } from 'lucide-react'
import { api } from '../api'

export default function AdminRbacPage({ onNotify }) {
  const [users, setUsers] = useState([])
  const [roles, setRoles] = useState([])
  const [allPerms, setAllPerms] = useState([])
  const [selectedRoleId, setSelectedRoleId] = useState(null)
  const [checkedPerms, setCheckedPerms] = useState(new Set())

  async function load() {
    try {
      const [uList, rData] = await Promise.all([
        api('/api/v1/admin/users'),
        api('/api/v1/admin/roles'),
      ])
      setUsers(uList)
      setRoles(rData.roles)
      setAllPerms(rData.all_permissions)
      if (!selectedRoleId && rData.roles.length) {
        const first = rData.roles[1] || rData.roles[0]
        setSelectedRoleId(first.id)
        setCheckedPerms(new Set(first.permissions))
      }
    } catch (e) { onNotify(e.message, 'error') }
  }

  useEffect(() => { load() }, [])

  function selectRole(r) {
    setSelectedRoleId(r.id)
    setCheckedPerms(new Set(r.permissions))
  }

  function togglePerm(code) {
    const next = new Set(checkedPerms)
    if (next.has(code)) next.delete(code)
    else next.add(code)
    setCheckedPerms(next)
  }

  async function savePerms() {
    try {
      await api(`/api/v1/admin/roles/${selectedRoleId}/permissions`, {
        method: 'PUT',
        body: { permission_codes: Array.from(checkedPerms) },
      })
      onNotify('Đã lưu ma trận phân quyền RBAC thành công (UC403).', 'ok')
      load()
    } catch (e) { onNotify(e.message, 'error') }
  }

  async function toggleUserLock(u) {
    try {
      const res = await api(`/api/v1/admin/users/${u.id}/lock`, { method: 'PATCH' })
      onNotify(`Đã chuyển trạng thái tài khoản ${u.ten_dang_nhap} → ${res.trang_thai}.`, 'ok')
      load()
    } catch (e) { onNotify(e.message, 'error') }
  }

  const activeRole = roles.find(r => r.id === selectedRoleId)

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-bold text-slate-900">Quản trị Tài khoản & Phân quyền RBAC (UC402–UC403 / UI402–UI403)</h1>
        <p className="text-xs text-slate-500">Quản lý tài khoản nhân viên toàn chuỗi, bảo vệ quản trị viên cuối cùng (BR23) và cấu hình ma trận Quyền × Vai trò.</p>
      </div>

      <div className="grid grid-cols-12 gap-4">
        {/* Left: Users Table */}
        <div className="col-span-12 lg:col-span-6 card p-4">
          <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2 mb-3">
            <Users className="w-4 h-4 text-emerald-600" /> Danh sách Tài khoản Nhân viên (UC402)
          </h2>
          <table className="w-full text-xs text-left">
            <thead>
              <tr className="bg-slate-100 text-slate-600 uppercase text-[11px]">
                <th className="p-2">Tài khoản</th>
                <th className="p-2">Họ tên</th>
                <th className="p-2">Vai trò</th>
                <th className="p-2 text-center">Trạng thái</th>
                <th className="p-2 text-right">Thao tác</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map(u => (
                <tr key={u.id}>
                  <td className="p-2 font-mono font-semibold text-slate-900">{u.ten_dang_nhap}</td>
                  <td className="p-2">{u.ho_ten}</td>
                  <td className="p-2"><span className="badge-info">{(u.roles || []).join(', ')}</span></td>
                  <td className="p-2 text-center">
                    <span className={u.trang_thai === 'HOAT_DONG' ? 'badge-ok' : 'badge-danger'}>{u.trang_thai}</span>
                  </td>
                  <td className="p-2 text-right">
                    <button onClick={() => toggleUserLock(u)} className="btn-secondary py-1 px-2 text-[11px]">
                      {u.trang_thai === 'HOAT_DONG' ? <><Lock className="w-3 h-3" /> Khóa</> : <><Unlock className="w-3 h-3" /> Mở</>}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Right: RBAC Matrix */}
        <div className="col-span-12 lg:col-span-6 card p-4">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
              <Shield className="w-4 h-4 text-emerald-600" /> Ma trận Phân quyền RBAC (UC403)
            </h2>
            <button onClick={savePerms} className="btn-primary py-1.5 text-xs">
              <Save className="w-3.5 h-3.5" /> Lưu cấu hình quyền
            </button>
          </div>

          <div className="flex flex-wrap gap-1.5 mb-3">
            {roles.map(r => (
              <button
                key={r.id}
                onClick={() => selectRole(r)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${selectedRoleId === r.id ? 'bg-emerald-600 text-white border-emerald-600' : 'bg-white text-slate-700 border-slate-200 hover:border-emerald-400'}`}
              >
                {r.ten} ({r.permissions.length})
              </button>
            ))}
          </div>

          {activeRole && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 max-h-[340px] overflow-y-auto pr-1">
              {allPerms.map(p => {
                const on = checkedPerms.has(p.ma_quyen)
                return (
                  <label key={p.ma_quyen} className={`flex items-start gap-2.5 p-2.5 rounded-lg border cursor-pointer transition ${on ? 'border-emerald-300 bg-emerald-50/50' : 'border-slate-200 hover:bg-slate-50'}`}>
                    <input
                      type="checkbox"
                      className="mt-0.5 accent-emerald-600"
                      checked={on}
                      onChange={() => togglePerm(p.ma_quyen)}
                    />
                    <div className="text-xs">
                      <div className="font-mono font-bold text-slate-800">{p.ma_quyen}</div>
                      <div className="text-[11px] text-slate-500">{p.ten_quyen} ({p.phan_he})</div>
                    </div>
                  </label>
                )
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
