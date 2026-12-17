import "./login-redesign.css";
import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { getApiError } from "../api/client";

export default function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (user) return <Navigate to={`/${user.role}`} replace />;

  async function submit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const current = await login(email.trim().toLowerCase(), password);
      navigate(`/${current.role}`, { replace: true });
    } catch (e) {
      setError(getApiError(e, "Email atau kata sandi salah. Silakan coba lagi."));
    } finally {
      setSubmitting(false);
    }
  }

  return <main className="tpq-login-page">
    <div className="tpq-login-top"><Link to="/">← Beranda</Link><strong>TPQ DARUSSALAM <span>PALANGKI</span></strong></div>
    <div className="tpq-login-layout">
      <section className="tpq-login-welcome">
        <div className="tpq-login-badge">✦ Sistem Monitoring Santri</div>
        <h1>Selamat Datang di <span>TPQ Darussalam Palangki</span></h1>
        <p>Pantau kehadiran, kemampuan membaca Iqra’ dan Al-Qur’an, hafalan surah, serta perkembangan belajar santri dalam satu sistem.</p>
        <div className="tpq-login-pill">📖 Belajar • Berkembang • Berakhlak</div>
      </section>
      <section className="tpq-login-form-card">
        <div className="tpq-login-icon">☪</div>
        <h2>Masuk ke Sistem</h2>
        <p>Silakan masuk menggunakan akun Anda.</p>
        <form onSubmit={submit}>
          <label htmlFor="login-email">Alamat Email</label>
          <input id="login-email" type="email" autoComplete="email" placeholder="nama@email.com" value={email} onChange={e=>setEmail(e.target.value)} required />
          <label htmlFor="login-password">Kata Sandi</label>
          <div className="tpq-login-password"><input id="login-password" type={showPassword ? "text" : "password"} autoComplete="current-password" placeholder="Masukkan kata sandi" value={password} onChange={e=>setPassword(e.target.value)} required /><button type="button" onClick={()=>setShowPassword(v=>!v)}>{showPassword ? "Sembunyikan" : "Lihat"}</button></div>
          <div className="tpq-login-forgot"><Link to="/forgot-password">Lupa Kata Sandi?</Link></div>
          {error && <p className="tpq-login-error" role="alert">{error}</p>}
          <button className="tpq-login-submit" disabled={submitting} type="submit">{submitting ? "Sedang masuk..." : "Masuk →"}</button>
        </form>
        <p className="tpq-login-register">Belum punya akun? <Link to="/register">Daftar Sekarang</Link></p>
        <p className="tpq-login-note">Pendaftaran guru dan wali santri memerlukan persetujuan Admin.</p>
      </section>
    </div>
  </main>;
}
