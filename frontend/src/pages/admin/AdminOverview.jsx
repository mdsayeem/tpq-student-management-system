import { useEffect, useMemo, useState } from "react";
import apiClient, { getApiError } from "../../api/client";
import PageHeader from "../../components/PageHeader";
import Message from "../../components/Message";

export default function AdminOverview() {
  const [users, setUsers] = useState([]); const [students, setStudents] = useState([]); const [error, setError] = useState(""); const [loading, setLoading] = useState(true);
  useEffect(() => { Promise.all([apiClient.get("/users"), apiClient.get("/students")]).then(([u, s]) => { setUsers(u.data); setStudents(s.data); }).catch((e) => setError(getApiError(e))).finally(() => setLoading(false)); }, []);
  const stats = useMemo(() => ({ users: users.length, students: students.length, active: students.filter((s) => s.status === "active").length, inactive: students.filter((s) => s.status === "inactive").length }), [users, students]);
  return <section><PageHeader eyebrow="Administration" title="Overview" description="Monitor users and student enrollment from one place." /><Message>{error}</Message>
    {loading ? <div className="panel">Loading dashboard...</div> : <><div className="stats-grid">
      <article className="stat-card"><span>Total users</span><strong>{stats.users}</strong><small>All system accounts</small></article>
      <article className="stat-card"><span>Total students</span><strong>{stats.students}</strong><small>Registered students</small></article>
      <article className="stat-card accent"><span>Active students</span><strong>{stats.active}</strong><small>Currently enrolled</small></article>
      <article className="stat-card warning"><span>Inactive students</span><strong>{stats.inactive}</strong><small>History preserved</small></article>
    </div><div className="overview-grid"><article className="panel"><h2>Recent students</h2><div className="simple-list">{students.slice(-5).reverse().map((s) => <div className="list-row" key={s.id}><div><strong>{s.full_name}</strong><small>{s.student_code}</small></div><span className={`status-pill ${s.status}`}>{s.status}</span></div>)}</div></article><article className="panel"><h2>User roles</h2>{["admin", "teacher", "parent"].map((role) => <div className="role-row" key={role}><span>{role}</span><strong>{users.filter((u) => u.role === role).length}</strong></div>)}</article></div></>}
  </section>;
}
