import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import {
  LayoutDashboard,
  Users,
  CalendarClock,
  Headphones,
  FileText,
  Activity,
  RefreshCw,
  PanelLeft,
} from "lucide-react";
import { api, label, time, money } from "../api";
import MetricCard from "../components/MetricCard";
import LeadDetails from "./LeadDetails";
import Reports from "./Reports";
const tabs = [
  ["Overview", "metrics", LayoutDashboard],
  ["Leads", "leads", Users],
  ["Follow-ups", "followups", CalendarClock],
  ["Escalations", "escalations", Headphones],
  ["Reports", "reports", FileText],
  ["AI evaluation", "evaluations", Activity],
];
const pct = (x) => (x == null ? "N/A" : (x * 100).toFixed(1) + "%");
const cost = (x) => (x == null ? "N/A" : "$" + Number(x).toFixed(6));
function Chart({ title, values }) {
  const data = Object.entries(values).map(([name, count]) => ({ name, count }));
  return (
    <div className="box min-w-0">
      <h3>{title}</h3>
      {!data.length ? (
        <p>No activity yet.</p>
      ) : (
        <ResponsiveContainer width="100%" height={235}>
          <BarChart data={data} layout="vertical" margin={{ right: 20 }}>
            <CartesianGrid horizontal={false} stroke="#edf2f7" />
            <XAxis
              type="number"
              allowDecimals={false}
              tick={{ fontSize: 11 }}
            />
            <YAxis
              type="category"
              dataKey="name"
              width={104}
              axisLine={false}
              tickLine={false}
              tick={{ fontSize: 10 }}
            />
            <Tooltip />
            <Bar
              dataKey="count"
              fill="#2563eb"
              radius={[0, 5, 5, 0]}
              maxBarSize={22}
            />
          </BarChart>
        </ResponsiveContainer>
      )}
    </div>
  );
}
function Overview({ m }) {
  return (
    <>
      <p>
        Leads created {m.start} – {m.end} · {m.timezone}
      </p>
      <div className="kpis">
        <MetricCard
          title="Total leads"
          value={m.total}
          detail={m.interactions + " chat attempts"}
        />
        <MetricCard
          title="Qualified"
          value={pct(m.qualified_rate)}
          detail={m.qualified + " of " + m.total}
        />
        <MetricCard
          title="Converted"
          value={pct(m.conversion_rate)}
          detail={
            m.converted +
            " of " +
            m.total +
            " · " +
            m.orders +
            " orders · " +
            m.consultations +
            " consultations"
          }
        />
        <MetricCard
          title="Reminders delivered"
          value={pct(m.completion_rate)}
          detail={m.sent + " of " + m.followups}
        />
      </div>
      <div className="charts">
        <Chart title="Current funnel stage" values={m.funnel} />
        <Chart title="Product demand · card impressions" values={m.demand} />
      </div>
      <div className="kpis">
        <MetricCard
          title="Median latency"
          value={m.p50_ms == null ? "N/A" : m.p50_ms + " ms"}
          detail={"p95 · " + (m.p95_ms ?? "N/A") + " ms"}
        />
        <MetricCard
          title="Error rate"
          value={pct(m.error_rate)}
          detail={m.tokens_in + " input / " + m.tokens_out + " output tokens"}
        />
        <MetricCard
          title="Estimated AI cost"
          value={cost(m.cost_usd)}
          detail={cost(m.cost_per_interaction) + " per interaction"}
        />
        <MetricCard
          title="AI cost per conversion"
          value={cost(m.cost_per_conversion)}
          detail="USD · chat only"
        />
      </div>
      <div className="charts">
        {[
          ["Intents", m.intents],
          ["Objections", m.objections],
          ["Lost reasons", m.lost_reasons],
          ["Next steps", m.recommendations],
        ].map(([title, data]) => (
          <div className="box" key={title}>
            <h3>{title}</h3>
            {!Object.keys(data).length ? (
              <p>No activity yet.</p>
            ) : (
              Object.entries(data).map(([key, value]) => (
                <p className="row" key={key}>
                  {Array.isArray(data) ? (
                    value
                  ) : (
                    <>
                      {key}
                      <b>{value}</b>
                    </>
                  )}
                </p>
              ))
            )}
          </div>
        ))}
      </div>
    </>
  );
}
export default function AdminDashboard() {
  const [tab, setTab] = useState(0),
    [data, setData] = useState(null),
    [error, setError] = useState("");
  const [filters, setFilters] = useState({}),
    [demo, setDemo] = useState(false),
    [detail, setDetail] = useState(null),
    [open, setOpen] = useState(false);
  const [title, path] = tabs[tab];
  const [version, setVersion] = useState(0);
  function refresh() {
    setVersion((v) => v + 1);
  }
  useEffect(() => {
    api
      .get("/health")
      .then((h) => setDemo(h.demo))
      .catch((e) => setError(e.message));
  }, []);
  useEffect(() => {
    let active = true;
    setData(null);
    setError("");
    api
      .get("/admin/" + path, { params: filters })
      .then((d) => {
        if (active) setData(d);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [path, filters, version]);
  async function act(method, url) {
    setError("");
    try {
      const result = await api[method]("/admin/" + url);
      if (method === "get") setDetail(result);
      else refresh();
    } catch (e) {
      setError(e.message);
    }
  }
  function filter(event) {
    const next = { ...filters, [event.target.name]: event.target.value };
    if (!event.target.value) delete next[event.target.name];
    setFilters(next);
  }
  return (
    <div className="workspace">
      <aside className={open ? "open" : ""}>
        <h4>Workspace</h4>
        <nav>
          {tabs.map(([name, key, Icon], i) => (
            <button
              key={name}
              className={tab === i ? "selected" : ""}
              onClick={() => {
                setTab(i);
                setDetail(null);
                setData(null);
                setFilters({});
                setOpen(false);
              }}
            >
              <Icon size={18} />
              {name}
            </button>
          ))}
        </nav>
      </aside>
      <main className="dashboard">
        <div className="flex gap-4 items-center mb-5">
          <button
            aria-label="Menu"
            className="mobile"
            onClick={() => setOpen(!open)}
          >
            <PanelLeft />
          </button>
          <h1>{title}</h1>
          <button
            className="secondary ml-auto"
            onClick={() =>
              detail ? act("get", "leads/" + detail.lead.id) : refresh()
            }
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>
        {!detail && tab < 2 && (
          <div className="filters">
            {["start", "end"].map((field) => (
              <label key={field}>
                {field === "start" ? "From" : "Through"}
                <input
                  type="date"
                  name={field}
                  value={filters[field] || ""}
                  onChange={filter}
                />
              </label>
            ))}
            {tab === 1 && (
              <label>
                Stage
                <select
                  name="stage"
                  value={filters.stage || ""}
                  onChange={filter}
                >
                  <option value="">All stages</option>
                  {[
                    "NEW",
                    "ENGAGED",
                    "QUALIFIED",
                    "RECOMMENDED",
                    "CONVERTED",
                    "LOST",
                  ].map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </label>
            )}
          </div>
        )}
        {error && <p className="error">{error}</p>}
        {!data && !error && <p>Loading…</p>}
        {detail ? (
          <LeadDetails details={detail} back={() => setDetail(null)} />
        ) : (
          data && (
            <>
              {data.length === 0 && (
                <p className="box mb-4">No results for this view.</p>
              )}
              {tab === 0 && <Overview m={data} />}
              {tab === 1 &&
                data.map((lead) => (
                  <button
                    className="box row w-full mb-2"
                    key={lead.id}
                    onClick={() => act("get", "leads/" + lead.id)}
                  >
                    <strong>
                      #{lead.id} · {lead.name}
                    </strong>
                    <span>
                      {lead.usage} {lead.budget && money(lead.budget)}
                    </span>
                    <span className="badge">{label(lead.stage)}</span>
                    <small>{time(lead.created_at)} ↗</small>
                  </button>
                ))}
              {(tab === 2 || tab === 3) &&
                data.map((item) => (
                  <article className="box mb-3" key={item.id}>
                    <div className="row">
                      <button
                        onClick={() => act("get", "leads/" + item.lead_id)}
                      >
                        Lead #{item.lead_id} ↗
                      </button>
                      <span className="badge">{item.status}</span>
                    </div>
                    <p>{item.reason}</p>
                    {item.channel && (
                      <p>
                        {item.channel} · {time(item.due_at)} · {item.attempts}{" "}
                        attempts
                      </p>
                    )}
                    {demo && item.status === "pending" && (
                      <button
                        className="secondary mt-3"
                        onClick={() => act("post", "demo/due/" + item.id)}
                      >
                        Demo · Make due now
                      </button>
                    )}
                    {item.status === "open" && (
                      <button
                        className="secondary mt-3"
                        onClick={() => act("patch", "escalations/" + item.id)}
                      >
                        Resolve
                      </button>
                    )}
                  </article>
                ))}
              {tab === 4 && (
                <Reports
                  reports={data}
                  demo={demo}
                  generate={() => act("post", "demo/report")}
                />
              )}
              {tab === 5 &&
                data.map((r) => (
                  <article className="box mb-4" key={r.id}>
                    <h3>
                      {r.model} · prompt {r.prompt_version}
                    </h3>
                    <small>{time(r.created_at)}</small>
                    {Object.entries(r.metrics)
                      .filter(([, v]) => typeof v !== "object")
                      .map(([key, v]) => (
                        <div className="row capitalize" key={key}>
                          {label(key)}
                          <b>{v}</b>
                        </div>
                      ))}
                    <details>
                      <summary>Failure examples</summary>
                      <pre>
                        {JSON.stringify(r.metrics.failures || [], null, 2)}
                      </pre>
                    </details>
                  </article>
                ))}
            </>
          )
        )}
      </main>
    </div>
  );
}
