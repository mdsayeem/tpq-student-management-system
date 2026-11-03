export default function StudentSelector({ students, value, onChange, required = true }) {
  return <select name="student_id" value={value} onChange={onChange} required={required}>
    <option value="">Select a student</option>
    {students.map((student) => <option key={student.id} value={student.id}>{student.full_name} ({student.student_code})</option>)}
  </select>;
}
