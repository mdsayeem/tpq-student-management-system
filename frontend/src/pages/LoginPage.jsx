import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { getApiError } from "../api/client";

export default function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  if (user) return <Navigate to={`/${user.role}`} replace />;

  const submit = async (event) => {
    event.preventDefault(); setError(""); setSubmitting(true);
    try { const authenticated = await login(email.trim().toLowerCase(), password); navigate(`/${authenticated.role}`, { replace: true }); }
    catch (requestError) { setError(getApiError(requestError, "Login failed.")); }
    finally { setSubmitting(false); }
  };

  return <main className="login-shell"><section className="login-card">
    <div className="brand-mark">TPQ</div><p className="eyebrow">TPQ Darussalam</p><h1>Welcome back</h1>
    <p className="description">Sign in to access the Student Management System.</p>
    <form className="management-form" onSubmit={submit}>
      <label>Email<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required /></label>
      <label>Password<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} minLength="6" autoComplete="current-password" required /></label>
      {error && <p className="form-message form-error">{error}</p>}
      <button className="primary-button" disabled={submitting}>{submitting ? "Signing in..." : "Sign in"}</button>
    </form>
  </section></main>;
}
