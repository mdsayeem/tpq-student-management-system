export default function UserAvatar({ user, className = "" }) {
  const initial = user?.name?.charAt(0)?.toUpperCase() || "U";
  return <span className={`avatar-photo ${className}`}>{user?.photo_data ? <img src={user.photo_data} alt={`${user.name} profile`} /> : initial}</span>;
}
