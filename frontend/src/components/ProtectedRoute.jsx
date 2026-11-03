import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
export default function ProtectedRoute({ allowedRoles, allowPasswordChange = false }) {
  const { user, loading } = useAuth(); const location=useLocation();
  if (loading) return <div className="page-message">Loading session...</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (user.must_change_password && !allowPasswordChange) return <Navigate to="/change-password" replace state={{from:location.pathname}}/>;
  if (!user.must_change_password && location.pathname==="/change-password") return <Navigate to={`/${user.role}`} replace/>;
  if (allowedRoles && !allowedRoles.includes(user.role)) return <Navigate to={`/${user.role}`} replace/>;
  return <Outlet/>;
}
