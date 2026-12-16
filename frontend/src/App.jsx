import React, { useState, Suspense, lazy } from "react";
import { createRoot } from "react-dom/client";
import { ArrowRight, Layers, LogOut, ShieldCheck } from "lucide-react";
import "@fontsource-variable/dm-sans";
import "./style.css";
import { api } from "./api";
import CustomerChat from "./pages/CustomerChat";
const AdminDashboard = lazy(() => import("./pages/AdminDashboard"));

function Brand() {
  return (
    <div className="brand">
      <span>
        <Layers size={23} />
      </span>
      Atlas
    </div>
  );
}
function Login({ login }) {
  const [signup, setSignup] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const body = Object.fromEntries(new FormData(event.currentTarget));
    try {
      login(await api.post(signup ? "/auth/register" : "/auth/login", body));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="login">
      <section className="welcome">
        <Brand />
        <div className="auth">
          <div className="overline">Dell laptop advisor</div>
          <h1>{signup ? "Create an account" : "Welcome back"}</h1>
          <p>
            {signup
              ? "Save your shortlist and pick up where you left off."
              : "Sign in to your customer or manager workspace."}
          </p>
          <div className="switch">
            {["Register", "Sign in"].map((name, i) => (
              <button
                key={name}
                className={signup === (i === 0) ? "active" : ""}
                onClick={() => {
                  setSignup(i === 0);
                  setError("");
                }}
              >
                {name}
              </button>
            ))}
          </div>
          <form onSubmit={submit} className="grid gap-4">
            {signup && (
              <label>
                First name
                <input
                  name="name"
                  required
                  maxLength="80"
                  placeholder="Maya"
                  autoComplete="given-name"
                />
              </label>
            )}
            <label>
              Email address
              <input
                name="email"
                required
                type="email"
                placeholder="maya@example.test"
                autoComplete="email"
              />
            </label>
            <label>
              Password
              <input
                name="password"
                required
                type="password"
                minLength="8"
                maxLength="128"
                autoComplete={signup ? "new-password" : "current-password"}
                placeholder="At least 8 characters"
              />
            </label>
            {error && (
              <p className="error" role="alert">
                {error}
              </p>
            )}
            <button className="primary" disabled={busy}>
              {busy ? "Please wait…" : signup ? "Create account" : "Sign in"}
              <ArrowRight size={17} />
            </button>
          </form>
          <small className="flex items-center gap-2 mt-5">
            <ShieldCheck size={17} />
            Synthetic data only. Use a fictional email.
          </small>
        </div>
        <small>Independent demonstration · No affiliation with Dell</small>
      </section>
      <section className="poster">
        <span className="tag">Shopping assistant</span>
        <h2>
          Find the right fit
          <br />
          for how you work.
        </h2>
        <p>
          Compare Dell laptops, explore trade-offs and plan your next purchase
          in one conversation.
        </p>
        <img
          src="/studio.svg"
          alt="Illustration of an open laptop with a blue wave wallpaper"
        />
        <div className="posterFoot">
          <span>ATLAS &nbsp; / &nbsp; LAPTOP STUDIO</span>
          <span>DELL RANGE</span>
        </div>
      </section>
    </main>
  );
}
export default function App() {
  const [session, setSession] = useState(
    JSON.parse(sessionStorage.getItem("session")),
  );
  function login(value) {
    sessionStorage.setItem("session", JSON.stringify(value));
    setSession(value);
  }
  if (!session) return <Login login={login} />;
  const Page = session.role === "admin" ? AdminDashboard : CustomerChat;
  return (
    <div className="shell">
      <header>
        <Brand />
        <span className="divider" />
        <strong>
          {session.role === "admin" ? "Sales overview" : "Dell laptop advisor"}
        </strong>
        <span className="badge ml-auto">Synthetic demo</span>
        <button
          aria-label="Sign out"
          title="Sign out"
          onClick={() => {
            sessionStorage.removeItem("session");
            setSession(null);
          }}
        >
          <LogOut size={19} />
        </button>
      </header>
      <Suspense fallback={<p className="p-6">Loading…</p>}>
        <Page />
      </Suspense>
    </div>
  );
}
const root = document.getElementById("root");
if (root) createRoot(root).render(<App />);
