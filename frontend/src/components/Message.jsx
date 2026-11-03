export default function Message({ type = "error", children }) {
  if (!children) return null;
  return <p className={`form-message form-${type}`}>{children}</p>;
}
