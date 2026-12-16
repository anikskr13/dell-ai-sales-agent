import { time, money, label } from "../api";
import ChatMessage from "../components/ChatMessage";
export default function LeadDetails({ details, back }) {
  const {
    lead,
    summary,
    orders,
    appointments,
    followups,
    escalations,
    interactions,
    messages,
  } = details;
  return (
    <>
      <button className="secondary mb-4" onClick={back}>
        ← All leads
      </button>
      <div className="box">
        <h2>
          {lead.name} · #{lead.id}
        </h2>
        <p>
          {lead.stage} · {lead.usage || "Use unknown"} ·{" "}
          {lead.budget ? money(lead.budget) : "No budget"}
        </p>
        <p>{summary || "No messages yet."}</p>
        <p>
          {lead.qualification_reason} {lead.lost_reason}
        </p>
        {orders.map((o) => (
          <b key={o.product_id}>
            Simulated order · Product #{o.product_id} · {money(o.amount)}
          </b>
        ))}
        {appointments.map((a) => (
          <b key={a.scheduled_at}>Consultation · {time(a.scheduled_at)}</b>
        ))}
        {[...followups, ...escalations].map((item, i) => (
          <p key={i}>
            {item.status} · {item.reason}
          </p>
        ))}
      </div>
      <div className="box mt-4">
        {messages.map((message, i) => (
          <div key={i}>
            <ChatMessage message={message} />
            {message.role === "assistant" && (
              <small>{time(message.created_at)}</small>
            )}
          </div>
        ))}
        <h3>Interaction log</h3>
        {interactions.map((item, i) => (
          <p key={i}>
            {label(item.intent)} · {item.disposition} · {item.latency_ms} ms ·{" "}
            {item.actions.join(", ")} {item.objections.join(", ")} {item.error}
          </p>
        ))}
      </div>
    </>
  );
}
