import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../../auth/AuthContext";
import apiClient, { getApiError } from "../../api/client";
import Icon from "../../components/Icon";
import "./teacher-dashboard.css";

const modules = [
  ["Kehadiran", "Catat kehadiran harian", "/teacher/attendance", "attendance", "blue"],
  ["Baca Iqra’", "Perbarui kemampuan membaca Iqra’", "/teacher/iqra", "iqra", "gold"],
  ["Baca Al-Qur’an", "Catat perkembangan bacaan", "/teacher/quran", "quran", "green"],
  ["Hafalan Surah", "Pantau hafalan santri", "/teacher/memorization", "memorization", "purple"],
  ["Catatan Perkembangan", "Tulis catatan untuk santri", "/teacher/notes", "notes", "pink"],
];

export default function TeacherOverview() {
  const { user } = useAuth();
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  useEffect(() => {
    let cancelled = false;
    apiClient.get("/students")
      .then(({ data }) => { if (!cancelled) setStudents(Array.isArray(data) ? data : []); })
      .catch(e => { if (!cancelled) setError(getApiError(e, "Data santri belum dapat dimuat.")); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, []);
  const active = students.filter(s => String(s.status).toLowerCase() === "active").length;
  const inactive = students.length - active;
  return <section className="tpq-teacher-dashboard">
    <header className="tpq-teacher-heading"><div><span className="tpq-teacher-eyebrow">TPQ DARUSSALAM PALANGKI</span><h1>Dashboard Ustadz/Ustadzah</h1><p>Assalamu’alaikum, {user?.name || "Ustadz/Ustadzah"}! Semangat mendampingi santri hari ini.</p></div><span className="tpq-teacher-label">✦ Ruang Guru</span></header>
    {error && <div className="tpq-teacher-error" role="alert">{error}</div>}
    <div className="tpq-teacher-stats">
      <div className="tpq-teacher-stat blue"><span className="stat-symbol">👥</span><div><strong>{loading ? "…" : students.length}</strong><span>Santri Binaan</span></div></div>
      <div className="tpq-teacher-stat gold"><span className="stat-symbol">✓</span><div><strong>{loading ? "…" : active}</strong><span>Santri Aktif</span></div></div>
      <div className="tpq-teacher-stat green"><span className="stat-symbol">📖</span><div><strong>5</strong><span>Modul Pencatatan</span></div></div>
      <div className="tpq-teacher-stat purple"><span className="stat-symbol">◷</span><div><strong>{loading ? "…" : inactive}</strong><span>Santri Nonaktif</span></div></div>
    </div>
    <div className="tpq-teacher-columns">
      <article className="tpq-teacher-panel"><h2>📚 Pencatatan Perkembangan Santri</h2><p className="tpq-teacher-muted">Pilih aspek pembelajaran yang ingin dicatat.</p><div className="tpq-teacher-modules">{modules.map(([title, desc, path, icon, tone]) => <Link to={path} className={`tpq-teacher-module ${tone}`} key={path}><span className="tpq-teacher-module-icon"><Icon name={icon} size={28}/></span><strong>{title}</strong><small>{desc}</small><span className="tpq-teacher-module-arrow">Buka →</span></Link>)}</div></article>
      <article className="tpq-teacher-panel"><h2>⚡ Aksi Cepat</h2><div className="tpq-teacher-actions"><Link to="/teacher/attendance">📅 Catat Kehadiran</Link><Link to="/teacher/iqra">📘 Catat Baca Iqra’</Link><Link to="/teacher/quran">📖 Catat Baca Al-Qur’an</Link><Link to="/teacher/memorization">⭐ Catat Hafalan</Link><Link to="/teacher/notes">📝 Tambah Catatan</Link></div><div className="tpq-teacher-info"><strong>Informasi</strong><p>Data pada halaman ini berasal dari santri yang dapat Anda akses. Belum ada perhitungan persentase kelengkapan catatan.</p></div></article>
    </div>
    <article className="tpq-teacher-panel tpq-teacher-students"><div className="tpq-teacher-panel-head"><h2>👥 Santri Binaan</h2><Link to="/teacher/students">Lihat Semua →</Link></div>{loading ? <p>Memuat data santri...</p> : students.length ? <div className="tpq-teacher-list">{students.slice(0,6).map(s => <div className="tpq-teacher-student" key={s.id}><span className="tpq-teacher-avatar">{(s.full_name || "S").charAt(0).toUpperCase()}</span><div><strong>{s.full_name || "Santri"}</strong><small>{s.student_code || ""}</small></div><span className={`tpq-teacher-status ${String(s.status).toLowerCase() === "active" ? "active" : ""}`}>{String(s.status).toLowerCase() === "active" ? "Aktif" : "Nonaktif"}</span></div>)}</div> : <p>Belum ada santri yang ditampilkan.</p>}</article>
  </section>;
}
