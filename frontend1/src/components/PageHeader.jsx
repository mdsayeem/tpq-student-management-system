import Icon from "./Icon";
export default function PageHeader({ eyebrow, title, description, action }) {
  const today = new Intl.DateTimeFormat("en", { weekday: "long", month: "long", day: "numeric" }).format(new Date());
  return <header className="page-header">
    <div><div className="eyebrow-row"><span className="eyebrow-icon"><Icon name="spark" size={14}/></span><p className="eyebrow">{eyebrow}</p></div><h1>{title}</h1><p>{description}</p></div>
    <div className="header-side">{action}<span className="date-pill">{today}</span></div>
  </header>;
}
