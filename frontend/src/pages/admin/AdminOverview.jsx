import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import apiClient, { getApiError } from "../../api/client";
import PageHeader from "../../components/PageHeader";
import Message from "../../components/Message";
import Icon from "../../components/Icon";

export default function AdminOverview() {
  const [users, setUsers] = useState([]); const [students, setStudents] = useState([]); const [error, setError] = useState(""); const [loading, setLoading] = useState(true);
  useEffect(() => { Promise.all([apiClient.get("/users"), apiClient.get("/students")]).then(([u,s]) => { setUsers(u.data); setStudents(s.data); }).catch((e) => setError(getApiError(e))).finally(() => setLoading(false)); }, []);
  const stats = useMemo(() => ({ users: users.length, students: students.length, active: students.filter((s) => s.status === "active").length, inactive: students.filter((s) => s.status === "inactive").length }), [users, students]);
  return <section><PageHeader eyebrow="Administration" title="Good day, Administrator" description="Here is a clear view of your learning community today."/><Message>{error}</Message>
    {loading ? <div className="skeleton-grid">{[1,2,3,4].map((x) => <div className="skeleton-card" key={x}/>)}</div> : <>
      <div className="stats-grid modern-stats">
        <article className="stat-card stat-violet"><div className="stat-icon"><Icon name="users"/></div><div><span>Total users</span><strong>{stats.users}</strong><small>Across all roles</small></div><span className="stat-trend">Live</span></article>
        <article className="stat-card stat-blue"><div className="stat-icon"><Icon name="students"/></div><div><span>Total students</span><strong>{stats.students}</strong><small>Registered learners</small></div><span className="stat-trend">All</span></article>
        <article className="stat-card stat-green"><div className="stat-icon"><Icon name="shield"/></div><div><span>Active students</span><strong>{stats.active}</strong><small>Currently learning</small></div><span className="stat-trend">Active</span></article>
        <article className="stat-card stat-amber"><div className="stat-icon"><Icon name="notes"/></div><div><span>Inactive students</span><strong>{stats.inactive}</strong><small>Records preserved</small></div><span className="stat-trend">Archive</span></article>
      </div>
      <section className="welcome-banner"><div><span className="banner-kicker">Quick start</span><h2>Keep your school community moving forward.</h2><p>Create accounts, assign students, and keep every learning record organized from one place.</p><div className="banner-actions"><Link className="button-light" to="/admin/students">Manage students <Icon name="arrow" size={17}/></Link><Link className="button-ghost" to="/admin/users">View users</Link></div></div><div className="banner-art"><div className="art-ring ring-a"/><div className="art-ring ring-b"/><Icon name="students" size={72}/></div></section>
      <div className="overview-grid"><article className="panel elevated-panel"><div className="panel-title-row"><div><span className="section-kicker">Recently added</span><h2>Student activity</h2></div><Link to="/admin/students">View all <Icon name="arrow" size={15}/></Link></div><div className="simple-list modern-list">{students.slice(-5).reverse().map((s) => <div className="list-row" key={s.id}><div className="student-identity"><span className="student-avatar">{s.full_name.charAt(0)}</span><div><strong>{s.full_name}</strong><small>{s.student_code}</small></div></div><span className={`status-pill ${s.status}`}>{s.status}</span></div>)}{students.length === 0 && <div className="empty-state"><Icon name="students" size={32}/><p>No students added yet.</p></div>}</div></article>
      <article className="panel elevated-panel"><div className="panel-title-row"><div><span className="section-kicker">Community</span><h2>Role distribution</h2></div></div><div className="role-chart">{[["admin","Administrators","#7c3aed"],["teacher","Teachers","#0ea5e9"],["parent","Parents","#10b981"]].map(([role,label,color]) => { const count=users.filter((u)=>u.role===role).length; const pct=users.length ? Math.max(8,(count/users.length)*100) : 8; return <div className="role-bar" key={role}><div><span>{label}</span><strong>{count}</strong></div><div className="bar-track"><span style={{width:`${pct}%`,background:color}}/></div></div>; })}</div></article></div>
    </>}
  </section>;
}
