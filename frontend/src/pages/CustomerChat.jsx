import { useState, useEffect, useRef } from "react";
import {
  Plus,
  MessageSquare,
  Inbox,
  Settings2,
  CalendarDays,
  SendHorizontal,
  Sparkles,
  PanelLeft,
  X,
} from "lucide-react";
import { api, time, money, label } from "../api";
import ChatMessage from "../components/ChatMessage";
import ProductCard from "../components/ProductCard";
const examples = [
  "I need a coding laptop under ₹70,000",
  "Compare with the MacBook Air M2",
  "Can I get a discount?",
  "I'm undecided. Remind me tomorrow.",
];
export default function CustomerChat() {
  const [profile, setProfile] = useState(null),
    [active, setActive] = useState(null),
    [messages, setMessages] = useState([]);
  const [text, setText] = useState(""),
    [busy, setBusy] = useState(true),
    [error, setError] = useState("");
  const [panel, setPanel] = useState(""),
    [product, setProduct] = useState(null),
    [inbox, setInbox] = useState([]);
  const [retry, setRetry] = useState(null),
    [mobile, setMobile] = useState(false);
  const scroll = useRef(null);
  const closed = ["CONVERTED", "LOST"].includes(active?.stage);
  async function load(lead) {
    setBusy(true);
    setError("");
    setMobile(false);
    setRetry(null);
    setText("");
    try {
      const data = await api.get("/customers/me");
      setProfile(data);
      const next = lead || data.leads[0];
      setActive(next);
      const items = next
        ? await api.get("/conversations/" + next.conversation_id + "/messages")
        : [];
      setMessages(items);
      if (items.at(-1)?.response?.retryable)
        setRetry({
          conversation_id: next.conversation_id,
          request_id: items.at(-1).request_id,
          message: items.at(-2).content,
        });
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  useEffect(() => {
    load();
  }, []);
  useEffect(() => {
    scroll.current?.scrollIntoView({ block: "end" });
  }, [messages, busy]);
  async function newChat() {
    setBusy(true);
    try {
      await load(await api.post("/leads"));
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  }
  async function send(message, extra = {}, again = null) {
    if (!message.trim() || busy) return;
    setBusy(true);
    setError("");
    setText("");
    setPanel("");
    setRetry(null);
    let request;
    try {
      const lead = active || (await api.post("/leads"));
      setActive(lead);
      request = again || {
        conversation_id: lead.conversation_id,
        request_id: crypto.randomUUID(),
        message,
        ...extra,
      };
      const requestId = request.request_id;
      setMessages((old) => [
        ...old.filter((m) => m.request_id !== requestId),
        { role: "customer", content: message, request_id: requestId },
      ]);
      const response = await api.post("/chat", request);
      setMessages((old) => [
        ...old,
        {
          role: "assistant",
          content: response.reply,
          response,
          request_id: requestId,
        },
      ]);
      setActive({ ...lead, stage: response.lead_stage });
      if (response.retryable) setRetry(request);
      request = null;
      setProfile(await api.get("/customers/me"));
    } catch (e) {
      setError(e.message);
      if (request) setRetry(request);
    } finally {
      setBusy(false);
    }
  }
  async function save(event) {
    event.preventDefault();
    const form = event.currentTarget;
    try {
      const data = await api.patch("/customers/me/preferences", {
        consent: form.consent.checked,
        preferred_channel: form.channel.value,
      });
      setProfile({ ...profile, ...data });
      setPanel("");
    } catch (e) {
      setError(e.message);
    }
  }
  async function openInbox() {
    setMobile(false);
    try {
      setInbox(await api.get("/customers/me/inbox"));
      setPanel("Inbox");
    } catch (e) {
      setError(e.message);
    }
  }
  function review(item) {
    setProduct(item);
    setPanel("Confirm simulated order");
  }
  return (
    <div className="workspace">
      <aside className={mobile ? "open" : ""}>
        <button disabled={busy} className="primary" onClick={newChat}>
          <Plus size={18} />
          New conversation
        </button>
        <h4>Conversations</h4>
        <nav>
          {profile?.leads.map((l) => (
            <button
              disabled={busy}
              key={l.id}
              onClick={() => load(l)}
              className={l.id === active?.id ? "selected" : ""}
            >
              <MessageSquare size={16} />
              <span className="capitalize">
                {l.usage || "Enquiry"} #{l.id}
              </span>
            </button>
          ))}
        </nav>
        <div className="bottom">
          <button onClick={openInbox}>
            <Inbox size={18} />
            Inbox
          </button>
          <button
            onClick={() => {
              setMobile(false);
              setPanel("Preferences");
            }}
          >
            <Settings2 size={18} />
            Preferences
          </button>
          <small>
            Follow-ups{" "}
            {profile?.consent ? "on · " + profile.preferred_channel : "off"}
          </small>
        </div>
      </aside>
      <main className="conversation">
        <div className="toolbar">
          <button
            aria-label="Menu"
            className="mobile"
            onClick={() => setMobile(!mobile)}
          >
            <PanelLeft size={20} />
          </button>
          <b>{active ? "Enquiry #" + active.id : "New conversation"}</b>
          {active && <span className="badge">{label(active.stage)}</span>}
          <button
            className="secondary ml-auto"
            disabled={closed || busy}
            onClick={() => setPanel("Book a consultation")}
          >
            <CalendarDays size={17} />
            Consultation
          </button>
        </div>
        <div className="thread">
          <div className="inner">
            {!messages.length && !busy && (
              <div className="intro">
                <div className="icon">
                  <Sparkles />
                </div>
                <h1>Hi {profile?.name}, what do you need in a laptop?</h1>
                <p>
                  Tell me your budget and what you’ll use it for. I’ll help you
                  narrow down the Dell range.
                </p>
                <div className="suggestions">
                  {examples.map((s) => (
                    <button key={s} onClick={() => send(s)}>
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            )}
            {messages.map((m, i) => (
              <ChatMessage
                key={i}
                message={m}
                onOrder={closed || busy ? null : review}
              />
            ))}
            {busy && (
              <p className="pulse" role="status">
                Working…
              </p>
            )}
            <div ref={scroll} />
          </div>
        </div>
        <div className="composer inner">
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          {retry && (
            <button
              className="secondary"
              onClick={() => send(retry.message, {}, retry)}
            >
              Retry last message
            </button>
          )}
          {closed ? (
            <button onClick={newChat} className="primary">
              Start another enquiry
            </button>
          ) : (
            <>
              {messages.length > 0 && (
                <div className="flex gap-3 mb-2 flex-wrap">
                  {[
                    "Compare with Apple",
                    "Remind me tomorrow",
                    "Talk to a person",
                  ].map((s) => (
                    <button
                      disabled={busy}
                      key={s}
                      className="chip"
                      onClick={() => send(s)}
                    >
                      {s}
                    </button>
                  ))}
                </div>
              )}
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  send(text);
                }}
              >
                <input
                  maxLength="2000"
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  aria-label="Message"
                  placeholder="Ask about a laptop…"
                />
                <button
                  aria-label="Send"
                  className="primary"
                  disabled={busy || !text.trim()}
                >
                  <SendHorizontal size={20} />
                </button>
              </form>
            </>
          )}
          <small>
            AI can make mistakes. All prices, stock, orders and appointments are
            simulated.
          </small>
        </div>
      </main>
      {panel && (
        <div className="overlay">
          <section
            className="dialog"
            role="dialog"
            aria-modal="true"
            aria-label={panel}
          >
            <div className="flex justify-between items-center mb-5">
              <h2>{panel}</h2>
              <button aria-label="Close" onClick={() => setPanel("")}>
                <X />
              </button>
            </div>
            {panel === "Preferences" && (
              <form className="grid gap-5" onSubmit={save}>
                <label className="flex gap-2">
                  <input
                    type="checkbox"
                    name="consent"
                    defaultChecked={profile?.consent}
                  />
                  Allow follow-up messages
                </label>
                <label>
                  Preferred channel
                  <select
                    name="channel"
                    defaultValue={profile?.preferred_channel}
                  >
                    <option value="inbox">In-app inbox</option>
                    <option value="email">Sandbox email</option>
                  </select>
                </label>
                <p>
                  Turning off permission cancels pending reminders across all
                  conversations.
                </p>
                <button className="primary">Save preferences</button>
              </form>
            )}
            {panel === "Inbox" &&
              (!inbox.length ? (
                <p>No reminders delivered yet.</p>
              ) : (
                inbox.map((job) => (
                  <article className="box" key={job.id}>
                    <small>{time(job.sent_at)}</small>
                    <p>{job.content}</p>
                  </article>
                ))
              ))}
            {panel === "Confirm simulated order" && (
              <>
                <ProductCard product={product} />
                <p className="my-4">No payment or shipment will occur.</p>
                <button
                  className="primary w-full"
                  onClick={() =>
                    send(
                      "Confirm " +
                        product.name +
                        " at " +
                        money(product.price_inr),
                      {
                        confirmation: "order",
                        product_id: product.id,
                        price_inr: product.price_inr,
                      },
                    )
                  }
                >
                  Confirm {money(product.price_inr)} order
                </button>
              </>
            )}
            {panel === "Book a consultation" && (
              <form
                className="grid gap-5"
                onSubmit={(e) => {
                  e.preventDefault();
                  const scheduled_at = new Date(
                    e.currentTarget.slot.value,
                  ).toISOString();
                  send(
                    "Book a simulated consultation for " + time(scheduled_at),
                    { confirmation: "consultation", scheduled_at },
                  );
                }}
              >
                <label>
                  Local date and time
                  <input name="slot" type="datetime-local" required />
                </label>
                <p>This is a simulated appointment. No call will be made.</p>
                <button className="primary">Confirm consultation</button>
              </form>
            )}
            {error && <p className="error">{error}</p>}
          </section>
        </div>
      )}
    </div>
  );
}
