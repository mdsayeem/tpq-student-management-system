import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import Icon from "./Icon";
import UserAvatar from "./UserAvatar";

const links = {
  admin: [["Dashboard", "/admin", "overview"], ["Data Ustadz/Ustadzah", "/admin/users", "users"], ["Data Santri", "/admin/students", "students"], ["Persetujuan Akun", "/admin/registration-requests", "shield"]],
  teacher: [["Dashboard", "/teacher", "overview"], ["Data Santri", "/teacher/students", "students"], ["Kehadiran", "/teacher/attendance", "attendance"], ["Baca Iqra", "/teacher/iqra", "iqra"], ["Baca Al-Qur’an", "/teacher/quran", "quran"], ["Hafalan Surah", "/teacher/memorization", "memorization"], ["Catatan", "/teacher/notes", "notes"]],
  parent: [["Dashboard", "/parent", "overview"]],
};

export default function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const basePath = `/${user?.role}`;
  const roleName = user?.role ? user.role.charAt(0).toUpperCase() + user.role.slice(1) : "User";
  const handleLogout = () => { logout(); navigate("/login", { replace: true }); };

  return <div className="app-layout">
    <button className="mobile-menu" onClick={() => setOpen(true)} aria-label="Open navigation"><Icon name="menu" /></button>
    {open && <button className="sidebar-backdrop" onClick={() => setOpen(false)} aria-label="Close navigation" />}
    <aside className={`sidebar ${open ? "sidebar-open" : ""}`}>
      <div className="sidebar-top">
        <div className="sidebar-brand"><span className="brand-glyph">TPQ</span><div><strong>Darussalam</strong><small>Learning Center</small></div></div>
        <button className="sidebar-close" onClick={() => setOpen(false)} aria-label="Close navigation"><Icon name="close" /></button>
      </div>
      <div className="role-chip"><Icon name="shield" size={16}/><span>{roleName} workspace</span></div>
      <nav className="sidebar-nav">
        <p className="nav-label">Menu Utama</p>
        {(links[user?.role] || []).map(([label, path, icon]) => <NavLink key={path} end={path === basePath} to={path} onClick={() => setOpen(false)}><Icon name={icon} size={19}/><span>{label}</span></NavLink>)}
      </nav>
      <div className="sidebar-footer"><NavLink className="change-password-link" to="/change-password"><Icon name="shield" size={17}/><span>Ubah Kata Sandi</span></NavLink>
        <div className="sidebar-user"><UserAvatar user={user} className="sidebar-avatar"/><div><strong>{user?.name}</strong><small>{user?.email}</small></div></div>
        <button className="logout-button" onClick={handleLogout}><Icon name="logout" size={18}/><span>Keluar</span></button>
      </div>
    </aside>
    <main className="app-main"><div className="page-container"><Outlet /></div></main>
  </div>;
}
