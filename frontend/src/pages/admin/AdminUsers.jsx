import { useEffect, useMemo, useState } from "react";
import apiClient, { getApiError } from "../../api/client";
import PageHeader from "../../components/PageHeader";
import Message from "../../components/Message";

const emptyForm = { name: "", email: "", password: "", role: "teacher" };
export default function AdminUsers() {
  const [users, setUsers] = useState([]); const [form, setForm] = useState(emptyForm); const [search, setSearch] = useState(""); const [error, setError] = useState(""); const [success, setSuccess] = useState(""); const [submitting, setSubmitting] = useState(false);
  useEffect(() => { apiClient.get("/users").then((r) => setUsers(r.data)).catch((e) => setError(getApiError(e))); }, []);
  const filtered = useMemo(() => users.filter((u) => `${u.name} ${u.email} ${u.role}`.toLowerCase().includes(search.toLowerCase())), [users, search]);
  const change = (e) => setForm((v) => ({ ...v, [e.target.name]: e.target.value }));
  const submit = async (e) => { e.preventDefault(); setSubmitting(true); setError(""); setSuccess(""); try { const r = await apiClient.post("/users", { ...form, name: form.name.trim(), email: form.email.trim().toLowerCase() }); setUsers((v) => [...v, r.data]); setForm(emptyForm); setSuccess(`${r.data.name} created successfully.`); } catch (err) { setError(getApiError(err, "Unable to create user.")); } finally { setSubmitting(false); } };
  return <section><PageHeader eyebrow="Administration" title="Users" description="Create teacher and parent accounts and review system access." /><div className="management-grid">
    <article className="panel sticky-panel"><h2>Create user</h2><form className="management-form" onSubmit={submit}>
      <label>Full name<input name="name" value={form.name} onChange={change} minLength="2" maxLength="100" required /></label>
      <label>Email<input name="email" type="email" value={form.email} onChange={change} required /></label>
      <label>Temporary password<input name="password" type="password" value={form.password} onChange={change} minLength="6" maxLength="72" required /></label>
      <label>Role<select name="role" value={form.role} onChange={change}><option value="teacher">Teacher</option><option value="parent">Parent</option></select></label>
      <Message>{error}</Message><Message type="success">{success}</Message><button className="primary-button" disabled={submitting}>{submitting ? "Creating..." : "Create user"}</button>
    </form></article>
    <article className="panel"><div className="list-heading"><div><h2>User accounts</h2><p>{users.length} registered</p></div><input className="search-input" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search users" /></div>
      <div className="table-wrap"><table><thead><tr><th>Name</th><th>Email</th><th>Role</th></tr></thead><tbody>{filtered.map((u) => <tr key={u.id}><td>{u.name}</td><td>{u.email}</td><td><span className="role-badge">{u.role}</span></td></tr>)}{filtered.length === 0 && <tr><td colSpan="3" className="empty-table">No users found.</td></tr>}</tbody></table></div>
    </article></div></section>;
}
