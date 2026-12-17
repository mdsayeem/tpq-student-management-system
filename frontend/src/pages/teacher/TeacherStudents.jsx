import { useEffect, useState } from "react";
import apiClient, { getApiError } from "../../api/client";
import PageHeader from "../../components/PageHeader";
import Message from "../../components/Message";
export default function TeacherStudents() { const [students, setStudents] = useState([]); const [error, setError] = useState(""); useEffect(() => { apiClient.get("/students").then((r) => setStudents(r.data)).catch((e) => setError(getApiError(e))); }, []); return <section><PageHeader eyebrow="Teaching" title="Data Santri" description="View students currently assigned to you."/><Message>{error}</Message><div className="cards-grid">{students.map((s) => <article className="panel" key={s.id}><span className={`status-pill ${s.status}`}>{s.status}</span><h2>{s.full_name}</h2><p>{s.student_code}</p><p>Date of birth: {s.date_of_birth}</p><p>{s.address || "No address provided"}</p></article>)}</div></section>; }
