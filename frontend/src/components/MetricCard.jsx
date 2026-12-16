export default function MetricCard({ title, value, detail }) {
  return (
    <article className="box metric">
      <p>{title}</p>
      <h2>{value ?? "N/A"}</h2>
      <small>{detail}</small>
    </article>
  );
}
