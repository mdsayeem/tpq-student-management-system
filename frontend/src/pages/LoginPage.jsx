import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { getApiError } from "../api/client";
import Icon from "../components/Icon";
export default function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  if (user) return <Navigate to={`/${user.role}`} replace />;
  const submit = async (event) => {
    event.preventDefault(); setError(""); setSubmitting(true);
    try {
      const current = await login(email.trim().toLowerCase(), password);
      navigate(`/${current.role}`, { replace: true });
    } catch (e) { setError(getApiError(e, "Email atau kata sandi salah.")); }
    finally { setSubmitting(false); }
  };
  return <main className="reference-auth">
    <div className="auth-decoration auth-decoration-top" aria-hidden="true" />
    <div className="auth-decoration auth-decoration-bottom" aria-hidden="true" />
    <div className="auth-mosque" aria-hidden="true">☪</div>
    <section className="reference-login-card">
      <div className="reference-emblem" aria-hidden="true"><Icon name="quran" size={43}/></div>
      <div className="reference-heading"><h1>Sistem Monitoring<br/>Perkembangan Belajar Santri</h1><span className="gold-rule"/><p>TPQ Darussalam Palangki</p></div>
      <form className="reference-login-form" onSubmit={submit}>
        <label htmlFor="login-email">Email</label>
        <input id="login-email" type="email" autoComplete="email" placeholder="Alamat email" value={email} onChange={e=>setEmail(e.target.value)} required/>
        <label htmlFor="login-password">Kata sandi</label>
        <div className="reference-password"><input id="login-password" type={showPassword?"text":"password"} autoComplete="current-password" placeholder="Kata sandi" value={password} onChange={e=>setPassword(e.target.value)} minLength={6} required/><button type="button" onClick={()=>setShowPassword(v=>!v)} aria-label={showPassword?"Sembunyikan kata sandi":"Tampilkan kata sandi"}>{showPassword?"Sembunyikan":"Lihat"}</button></div>
        {error && <p className="form-message form-error" role="alert">{error}</p>}
        <button className="reference-submit" disabled={submitting} type="submit"><Icon name="arrow" size={18}/>{submitting?"Sedang masuk...":"Masuk"}</button>
      </form>
      <p className="reference-help">Akun dibuat dan dikelola oleh administrator TPQ.</p>
    </section>
  </main>;
}
