import {useEffect,useState} from "react";
import apiClient,{getApiError} from "../../api/client";
import PageHeader from "../../components/PageHeader";
export default function RegistrationRequests(){const [items,setItems]=useState([]),[error,setError]=useState(""),[busy,setBusy]=useState(null);
 const load=()=>apiClient.get("/admin/registration-requests").then(r=>setItems(r.data)).catch(e=>setError(getApiError(e)));
 useEffect(()=>{load()},[]);
 const act=async(id,action)=>{setBusy(id);setError("");try{await apiClient.post(`/admin/registration-requests/${id}/${action}`);await load()}catch(e){setError(getApiError(e))}finally{setBusy(null)}};
 return <section><PageHeader eyebrow="Administrasi" title="Persetujuan Pendaftaran" description="Setujui hanya identitas guru dan wali yang telah diverifikasi."/>{error&&<p className="form-message form-error">{error}</p>}<article className="panel"><div className="table-wrap"><table><thead><tr><th>Nama</th><th>Email</th><th>Peran</th><th>Status</th><th>Tindakan</th></tr></thead><tbody>{items.map(x=><tr key={x.id}><td>{x.name}</td><td>{x.email}</td><td>{x.role}</td><td>{x.status}</td><td>{x.status==="pending"&&<div className="action-group"><button className="table-button" disabled={busy===x.id} onClick={()=>act(x.id,"approve")}>Setujui</button><button className="table-button danger-button" disabled={busy===x.id} onClick={()=>act(x.id,"reject")}>Tolak</button></div>}</td></tr>)}{!items.length&&<tr><td colSpan="5">Belum ada permohonan.</td></tr>}</tbody></table></div></article></section>}
