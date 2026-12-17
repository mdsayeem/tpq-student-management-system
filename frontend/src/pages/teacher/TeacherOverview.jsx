import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import apiClient, { getApiError } from "../../api/client";
import PageHeader from "../../components/PageHeader";
import Message from "../../components/Message";
import Icon from "../../components/Icon";
export default function TeacherOverview() {
  const [students,setStudents]=useState([]); const [error,setError]=useState("");
  useEffect(()=>{apiClient.get("/students").then((r)=>setStudents(r.data)).catch((e)=>setError(getApiError(e)));},[]);
  const active=useMemo(()=>students.filter((s)=>s.status==="active").length,[students]);
  return <section><PageHeader eyebrow="Teacher workspace" title="Dashboard Ustadz / Ustadzah" description="Record progress, celebrate growth, and stay connected with your assigned students."/><Message>{error}</Message>
    <div className="teacher-hero"><div><span className="banner-kicker">Today's classroom</span><h2>{active} active learner{active===1?"":"s"} ready to grow.</h2><p>Choose a learning module below to add a new record in just a few moments.</p></div><div className="teacher-hero-icon"><Icon name="quran" size={64}/></div></div>
    <div className="module-grid">{[["Attendance","Mark daily presence","/teacher/attendance","attendance","violet"],["Iqra Progress","Track level and page","/teacher/iqra","iqra","blue"],["Quran Progress","Record recitation growth","/teacher/quran","quran","green"],["Memorization","Review hifz progress","/teacher/memorization","memorization","amber"],["Teacher Notes","Share meaningful updates","/teacher/notes","notes","rose"]].map(([title,desc,path,icon,tone])=><Link className={`module-card tone-${tone}`} to={path} key={path}><span className="module-icon"><Icon name={icon}/></span><div><strong>{title}</strong><small>{desc}</small></div><Icon name="arrow" size={17}/></Link>)}</div>
    <article className="panel elevated-panel top-gap"><div className="panel-title-row"><div><span className="section-kicker">My classroom</span><h2>Santri yang dibimbing</h2></div><Link to="/teacher/students">View all <Icon name="arrow" size={15}/></Link></div><div className="student-card-grid">{students.slice(0,6).map((s)=><div className="mini-student-card" key={s.id}><span className="student-avatar large">{s.full_name.charAt(0)}</span><div><strong>{s.full_name}</strong><small>{s.student_code}</small></div><span className={`status-dot ${s.status}`} title={s.status}/></div>)}{students.length===0&&<div className="empty-state"><Icon name="students" size={32}/><p>No students assigned yet.</p></div>}</div></article>
  </section>;
}
