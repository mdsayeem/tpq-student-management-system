import ResetPasswordPage from "./pages/ResetPasswordPage";
import RegistrationRequests from "./pages/admin/RegistrationRequests";
import LandingPage from "./pages/LandingPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import RegisterPage from "./pages/RegisterPage";
import { Navigate, Route, Routes } from "react-router-dom";
import AppLayout from "./components/AppLayout";
import ProtectedRoute from "./components/ProtectedRoute";
import LoginPage from "./pages/LoginPage";
import AdminOverview from "./pages/admin/AdminOverview";
import AdminUsers from "./pages/admin/AdminUsers";
import AdminStudents from "./pages/admin/AdminStudents";
import TeacherOverview from "./pages/teacher/TeacherOverview";
import TeacherStudents from "./pages/teacher/TeacherStudents";
import AttendancePage from "./pages/teacher/AttendancePage";
import IqraProgressPage from "./pages/teacher/IqraProgressPage";
import QuranProgressPage from "./pages/teacher/QuranProgressPage";
import MemorizationPage from "./pages/teacher/MemorizationPage";
import TeacherNotesPage from "./pages/teacher/TeacherNotesPage";
import ParentOverview from "./pages/parent/ParentOverview";
import ChangePasswordPage from "./pages/ChangePasswordPage";
import "./App.css";

export default function App() {
  return <Routes>
      <Route path="/" element={<LandingPage/>}/>
      <Route path="/forgot-password" element={<ForgotPasswordPage/>}/>
      <Route path="/register" element={<RegisterPage/>}/>
      <Route path="/reset-password" element={<ResetPasswordPage/>}/>
    <Route path="/login" element={<LoginPage />} />
    <Route element={<ProtectedRoute allowedRoles={["admin","teacher","parent"]} allowPasswordChange />}><Route path="/change-password" element={<ChangePasswordPage />} /></Route>
    <Route element={<ProtectedRoute allowedRoles={["admin"]} />}><Route path="/admin" element={<AppLayout />}><Route index element={<AdminOverview />} /><Route path="users" element={<AdminUsers />} /><Route path="registration-requests" element={<RegistrationRequests />} /><Route path="students" element={<AdminStudents />} /></Route></Route>
    <Route element={<ProtectedRoute allowedRoles={["teacher"]} />}><Route path="/teacher" element={<AppLayout />}><Route index element={<TeacherOverview />} /><Route path="students" element={<TeacherStudents />} /><Route path="attendance" element={<AttendancePage />} /><Route path="iqra" element={<IqraProgressPage />} /><Route path="quran" element={<QuranProgressPage />} /><Route path="memorization" element={<MemorizationPage />} /><Route path="notes" element={<TeacherNotesPage />} /></Route></Route>
    <Route element={<ProtectedRoute allowedRoles={["parent"]} />}><Route path="/parent" element={<AppLayout />}><Route index element={<ParentOverview />} /></Route></Route>
    <Route path="*" element={<Navigate to="/login" replace />} />
  </Routes>;
}
