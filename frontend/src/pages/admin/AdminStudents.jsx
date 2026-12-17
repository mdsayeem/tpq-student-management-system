import { useEffect, useMemo, useState } from "react";
import apiClient, { getApiError } from "../../api/client";
import PageHeader from "../../components/PageHeader";
import Message from "../../components/Message";

const emptyForm = { student_code: "", full_name: "", gender: "male", date_of_birth: "", address: "", parent_id: "", teacher_id: "", status: "active" };
export default function AdminStudents() {
  const [students, setStudents] = useState([]); const [users, setUsers] = useState([]); const [form, setForm] = useState(emptyForm); const [editingId, setEditingId] = useState(null); const [search, setSearch] = useState(""); const [error, setError] = useState(""); const [success, setSuccess] = useState(""); const [submitting, setSubmitting] = useState(false);
  const load = async () => { try { const [s, u] = await Promise.all([apiClient.get("/students"), apiClient.get("/users")]); setStudents(s.data); setUsers(u.data); } catch (e) { setError(getApiError(e)); } };
  useEffect(() => { load(); }, []);
  const teachers = users.filter((u) => u.role === "teacher"); const parents = users.filter((u) => u.role === "parent");
  const filtered = useMemo(() => students.filter((s) => `${s.full_name} ${s.student_code} ${s.status}`.toLowerCase().includes(search.toLowerCase())), [students, search]);
  const change = (e) => setForm((v) => ({ ...v, [e.target.name]: e.target.value }));
  const reset = () => { setForm(emptyForm); setEditingId(null); setError(""); };
  const edit = (s) => { setEditingId(s.id); setForm({ student_code: s.student_code, full_name: s.full_name, gender: s.gender, date_of_birth: s.date_of_birth, address: s.address || "", parent_id: String(s.parent_id), teacher_id: String(s.teacher_id), status: s.status }); window.scrollTo({ top: 0, behavior: "smooth" }); };
  const submit = async (e) => { e.preventDefault(); setSubmitting(true); setError(""); setSuccess(""); const body = { ...form, parent_id: Number(form.parent_id), teacher_id: Number(form.teacher_id), address: form.address || null }; try { if (editingId) { const { status, ...updateBody } = body; const r = await apiClient.put(`/students/${editingId}`, updateBody); setStudents((v) => v.map((s) => s.id === editingId ? r.data : s)); setSuccess("Student updated successfully."); } else { const r = await apiClient.post("/students", body); setStudents((v) => [...v, r.data]); setSuccess("Student created successfully."); } reset(); } catch (err) { setError(getApiError(err, "Unable to save student.")); } finally { setSubmitting(false); } };
  const toggleStatus = async (s) => { const next = s.status === "active" ? "inactive" : "active"; try { const r = await apiClient.patch(`/students/${s.id}/status`, { status: next }); setStudents((v) => v.map((item) => item.id === s.id ? r.data.student : item)); } catch (e) { setError(getApiError(e, "Unable to change status.")); } };
  const userName = (id) => users.find((u) => u.id === id)?.name || `ID ${id}`;
  return <section><PageHeader eyebrow="Administration" title="Data Santri" description="Tambah santris, assign teachers and parents, edit details, and control enrollment status." /><div className="management-grid">
    <article className="panel sticky-panel"><h2>{editingId ? "Edit data santri" : "Tambah santri"}</h2><form className="management-form" onSubmit={submit}>
      <label>NIS / Kode santri<input name="student_code" value={form.student_code} onChange={change} minLength="2" required /></label><label>Nama lengkap<input name="full_name" value={form.full_name} onChange={change} minLength="2" required /></label>
      <div className="form-row"><label>Gender<select name="gender" value={form.gender} onChange={change}><option value="male">Male</option><option value="female">Female</option></select></label><label>Date of birth<input name="date_of_birth" type="date" value={form.date_of_birth} onChange={change} required /></label></div>
      <label>Address<textarea name="address" value={form.address} onChange={change} rows="3" /></label>
      <label>Parent<select name="parent_id" value={form.parent_id} onChange={change} required><option value="">Select parent</option>{parents.map((u) => <option value={u.id} key={u.id}>{u.name}</option>)}</select></label>
      <label>Teacher<select name="teacher_id" value={form.teacher_id} onChange={change} required><option value="">Select teacher</option>{teachers.map((u) => <option value={u.id} key={u.id}>{u.name}</option>)}</select></label>
      <Message>{error}</Message><Message type="success">{success}</Message><button className="primary-button" disabled={submitting}>{submitting ? "Saving..." : editingId ? "Update student" : "Tambah santri"}</button>{editingId && <button type="button" className="secondary-button" onClick={reset}>Cancel edit</button>}
    </form></article>
    <article className="panel"><div className="list-heading"><div><h2>Daftar santri</h2><p>{students.length} registered</p></div><input className="search-input" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Cari santri" /></div><div className="table-wrap"><table><thead><tr><th>Student</th><th>Teacher</th><th>Parent</th><th>Status</th><th>Actions</th></tr></thead><tbody>{filtered.map((s) => <tr key={s.id}><td><strong>{s.full_name}</strong><br/><small>{s.student_code}</small></td><td>{userName(s.teacher_id)}</td><td>{userName(s.parent_id)}</td><td><span className={`status-pill ${s.status}`}>{s.status}</span></td><td><div className="action-group"><button className="table-button" onClick={() => edit(s)}>Edit</button><button className="table-button" onClick={() => toggleStatus(s)}>{s.status === "active" ? "Deactivate" : "Activate"}</button></div></td></tr>)}{filtered.length === 0 && <tr><td colSpan="5" className="empty-table">No students found.</td></tr>}</tbody></table></div></article>
  </div></section>;
}
