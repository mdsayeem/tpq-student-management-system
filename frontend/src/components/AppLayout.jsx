import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

const links = {
  admin: [
    ["Overview", "/admin"], ["Users", "/admin/users"], ["Students", "/admin/students"],
  ],
  teacher: [
    ["Overview", "/teacher"], ["Students", "/teacher/students"], ["Attendance", "/teacher/attendance"],
    ["Iqra Progress", "/teacher/iqra"], ["Quran Progress", "/teacher/quran"],
    ["Memorization", "/teacher/memorization"], ["Teacher Notes", "/teacher/notes"],
  ],
  parent: [["Overview", "/parent"]],
};

export default function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const basePath = `/${user?.role}`;

  const handleLogout = () => { logout(); navigate("/login", { replace: true }); };

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="sidebar-brand"><span>TPQ</span><div><strong>Darussalam</strong><small>Management System</small></div></div>
        <nav className="sidebar-nav">
          {(links[user?.role] || []).map(([label, path]) => (
            <NavLink key={path} end={path === basePath} to={path}>{label}</NavLink>
          ))}
        </nav>
        <div className="sidebar-user"><div className="avatar">{user?.name?.charAt(0) || "U"}</div><div><strong>{user?.name}</strong><small>{user?.email}</small></div></div>
        <button className="logout-button" onClick={handleLogout}>Logout</button>
      </aside>
      <main className="app-main"><Outlet /></main>
    </div>
  );
}
