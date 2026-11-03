import { useState } from "react";
import { useNavigate } from "react-router-dom";
import apiClient, { getApiError } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import Message from "../components/Message";
export default function ChangePasswordPage(){
 const {logout}=useAuth(); const navigate=useNavigate();
 const [form,setForm]=useState({current_password:"",new_password:"",confirm_password:""}); const[error,setError]=useState(""); const[submitting,setSubmitting]=useState(false);
 const change=(e)=>setForm(v=>({...v,[e.target.name]:e.target.value}));
 const submit=async(e)=>{e.preventDefault();setError("");if(form.new_password!==form.confirm_password){setError("New passwords do not match.");return;}setSubmitting(true);try{await apiClient.post("/auth/change-password",form);logout();navigate("/login",{replace:true,state:{message:"Password changed. Sign in with your new password."}});}catch(err){setError(getApiError(err,"Unable to change password."));}finally{setSubmitting(false);}};
 return <main className="login-shell password-page"><section className="login-panel"><div className="login-card"><div className="login-heading"><span className="login-kicker">Account security</span><h2>Change your password</h2><p>{"Enter your current password, then create a new password with at least 8 characters."}</p></div><form className="management-form" onSubmit={submit}><label>Current password<input name="current_password" type="password" value={form.current_password} onChange={change} required minLength="6"/></label><label>New password<input name="new_password" type="password" value={form.new_password} onChange={change} required minLength="8" maxLength="72"/></label><label>Confirm new password<input name="confirm_password" type="password" value={form.confirm_password} onChange={change} required minLength="8" maxLength="72"/></label><Message>{error}</Message><button className="primary-button" disabled={submitting}>{submitting?"Changing password...":"Change password"}</button></form></div></section></main>;
}
