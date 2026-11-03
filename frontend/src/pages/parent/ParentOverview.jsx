import { useEffect, useState } from "react";
import apiClient, { getApiError } from "../../api/client";
import PageHeader from "../../components/PageHeader";
import Message from "../../components/Message";

export default function ParentOverview() {
  const [data, setData] = useState(null); const [error, setError] = useState("");
  useEffect(() => { apiClient.get("/dashboard/parent").then((r) => setData(r.data)).catch((e) => setError(getApiError(e, "Unable to load dashboard."))); }, []);
  return <section><PageHeader eyebrow="Family" title="Parent Dashboard" description="Review attendance, learning progress, memorization, and teacher notes."/><Message>{error}</Message>{!data && !error && <div className="panel">Loading dashboard...</div>}{data && <div className="cards-grid">{data.children.map((item) => <article className="student-dashboard-card panel" key={item.student.id}><div className="card-heading"><div><span className={`status-pill ${item.student.status}`}>{item.student.status}</span><h2>{item.student.full_name}</h2><p>{item.student.student_code}</p></div><div className="attendance-ring">{item.attendance_summary.attendance_percentage}%<small>Attendance</small></div></div><div className="metric-grid"><div><span>Iqra</span><strong>{item.latest_iqra_progress ? `Level ${item.latest_iqra_progress.iqra_level}, page ${item.latest_iqra_progress.page_number}` : "No record"}</strong></div><div><span>Quran</span><strong>{item.latest_quran_progress?.surah_name || "No record"}</strong></div><div><span>Memorization</span><strong>{item.latest_memorization?.surah_name || "No record"}</strong></div></div><div className="notes-block"><h3>Latest notes</h3>{item.teacher_notes.map((n) => <p key={n.id}><strong>{n.category}:</strong> {n.note}</p>)}{item.teacher_notes.length === 0 && <p>No parent-visible notes yet.</p>}</div></article>)}{data.children.length === 0 && <article className="panel"><p>No children are assigned to this account.</p></article>}</div>}</section>;
}
