export default function Reports({ reports, demo, generate }) {
  return (
    <div className="grid gap-4">
      {demo && (
        <button onClick={generate} className="secondary justify-self-start">
          Demo · Generate today's snapshot
        </button>
      )}
      {reports.map((r) => (
        <details key={r.id} className="box" open={r.id === reports[0].id}>
          <summary>
            {r.report_date} · {r.delivery_status} · {r.attempts} delivery
            attempts
          </summary>
          <pre>{r.body}</pre>
        </details>
      ))}
    </div>
  );
}
