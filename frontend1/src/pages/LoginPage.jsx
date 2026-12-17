import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { getApiError } from "../api/client";
import Icon from "../components/Icon";

export default function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState(""); const [password, setPassword] = useState(""); const [showPassword, setShowPassword] = useState(false); const [error, setError] = useState(""); const [submitting, setSubmitting] = useState(false);
  if (user) return <Navigate to={`/${user.role}`} replace />;
  const submit = async (event) => { event.preventDefault(); setError(""); setSubmitting(true); try { const current = await login(email.trim().toLowerCase(), password); navigate(`/${current.role}`, { replace: true }); } catch (e) { setError(getApiError(e, "Unable to sign in. Check your credentials.")); } finally { setSubmitting(false); } };

  return <main className="login-shell">
    <div className="login-orb orb-one"/><div className="login-orb orb-two"/><div className="login-pattern"/>
    <section className="login-showcase">
      <div className="login-brand"><span>TPQ</span><div><strong>Darussalam</strong><small>Student Management System</small></div></div>
      <div className="showcase-copy"><h1>Space to learn,<br/><em>grow and thrive.</em></h1><p>One connected experience for administrators, teachers, parents, and every student journey.</p></div>
      <div className="showcase-metrics"><div><strong>3</strong><span>Connected roles</span></div><div><strong>7</strong><span>Learning modules</span></div><div><strong>24/7</strong><span>Secure access</span></div></div>
    </section>
    <section className="login-panel"><div className="login-card">
      <div className="login-mobile-brand"><span>TPQ</span><strong>Darussalam</strong></div>
      <div className="login-heading"><span className="login-kicker">Welcome back</span><h2>Sign in to continue</h2><p>Enter your account details to open your workspace.</p></div>
      <form className="management-form login-form" onSubmit={submit}>
        <label>Email address<div className="input-shell"><input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="name@example.com" autoComplete="email" required /></div></label>
        <label>Password<div className="input-shell password-shell"><input type={showPassword ? "text" : "password"} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Enter your password" minLength="6" autoComplete="current-password" required/><button type="button" onClick={() => setShowPassword((v) => !v)}>{showPassword ? "Hide" : "Show"}</button></div></label>
        {error && <p className="form-message form-error">{error}</p>}
        <button className="primary-button login-button" disabled={submitting}>{submitting ? "Signing you in..." : <><span>Sign in securely</span><Icon name="arrow" size={18}/></>}</button>
      </form>
      <div className="login-security"><Icon name="shield" size={17}/><span>Your session is protected with secure token authentication.</span></div>
    </div></section>
  </main>;
}
