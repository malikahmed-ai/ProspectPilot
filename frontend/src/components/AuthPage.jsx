
import { useState } from "react";
import { Sparkles, Mail, Lock, Eye, EyeOff, ArrowRight, ShieldCheck } from "lucide-react";
import { login, register } from "../services/api";

export default function AuthPage({ onAuthSuccess }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (mode === "register" && password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (mode === "register" && password.length < 12) {
      setError("Password must contain at least 12 characters.");
      return;
    }

    setLoading(true);

    try {
      if (mode === "register") {
        await register({ email: email.trim(), password });
      }

      const result = await login({
        email: email.trim(),
        password,
      });

      onAuthSuccess(result);
    } catch (err) {
      setError(err.message || "Authentication failed. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  const styles = {
    page: {
      minHeight: "100vh",
      display: "grid",
      placeItems: "center",
      padding: "24px",
      background: "radial-gradient(circle at 15% 15%, rgba(20,184,166,.15), transparent 35%), radial-gradient(circle at 85% 85%, rgba(59,130,246,.13), transparent 35%), #080d18",
      color: "#f8fafc",
      fontFamily: "Inter, ui-sans-serif, system-ui, sans-serif",
    },
    card: {
      width: "100%",
      maxWidth: "440px",
      padding: "38px",
      border: "1px solid rgba(148,163,184,.19)",
      borderRadius: "22px",
      background: "rgba(15,23,42,.88)",
      boxShadow: "0 25px 80px rgba(0,0,0,.35)",
    },
    inputWrap: {
      display: "flex",
      alignItems: "center",
      gap: "11px",
      padding: "0 14px",
      border: "1px solid rgba(148,163,184,.25)",
      borderRadius: "11px",
      background: "rgba(2,6,23,.45)",
      color: "#94a3b8",
    },
    input: {
      width: "100%",
      minWidth: 0,
      padding: "14px 0",
      border: "none",
      outline: "none",
      background: "transparent",
      color: "#f8fafc",
      fontSize: "14px",
    },
    label: {
      display: "block",
      marginBottom: "9px",
      color: "#cbd5e1",
      fontSize: "13px",
      fontWeight: 600,
    },
    submit: {
      width: "100%",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      gap: "9px",
      marginTop: "22px",
      padding: "14px",
      border: "none",
      borderRadius: "11px",
      background: "linear-gradient(110deg,#0d9488,#0f766e)",
      color: "white",
      fontSize: "14px",
      fontWeight: 700,
      cursor: loading ? "wait" : "pointer",
      opacity: loading ? .7 : 1,
    },
  };

  return (
    <main style={styles.page}>
      <section style={styles.card}>
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 34 }}>
          <div style={{ width: 45, height: 45, display: "grid", placeItems: "center", borderRadius: 13, background: "rgba(20,184,166,.15)", color: "#5eead4" }}>
            <Sparkles size={24} />
          </div>
          <div>
            <h1 style={{ margin: 0, fontSize: 21, letterSpacing: "-.5px" }}>ProspectPilot</h1>
            <span style={{ color: "#94a3b8", fontSize: 10, letterSpacing: "1.5px" }}>AI SALES INTELLIGENCE</span>
          </div>
        </div>

        <p style={{ margin: "0 0 8px", color: "#5eead4", fontSize: 11, fontWeight: 700, letterSpacing: "1.5px" }}>
          YOUR WORKSPACE
        </p>

        <h2 style={{ margin: "0 0 9px", fontSize: 27 }}>
          {mode === "login" ? "Welcome back" : "Create your account"}
        </h2>

        <p style={{ margin: "0 0 27px", color: "#94a3b8", fontSize: 13, lineHeight: 1.6 }}>
          {mode === "login"
            ? "Sign in to access your business research workspace."
            : "Create an account to securely save and manage your research."}
        </p>

        <form onSubmit={handleSubmit}>
          <div style={{ marginBottom: 19 }}>
            <label style={styles.label} htmlFor="auth-email">Email address</label>
            <div style={styles.inputWrap}>
              <Mail size={17} />
              <input
                id="auth-email"
                style={styles.input}
                type="email"
                autoComplete="email"
                required
                maxLength={255}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </div>
          </div>

          <div style={{ marginBottom: 19 }}>
            <label style={styles.label} htmlFor="auth-password">Password</label>
            <div style={styles.inputWrap}>
              <Lock size={17} />
              <input
                id="auth-password"
                style={styles.input}
                type={showPassword ? "text" : "password"}
                autoComplete={mode === "login" ? "current-password" : "new-password"}
                required
                maxLength={128}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder={mode === "register" ? "At least 12 characters" : "Enter your password"}
              />
              <button
                type="button"
                onClick={() => setShowPassword((value) => !value)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                style={{ border: 0, background: "transparent", color: "#94a3b8", cursor: "pointer" }}
              >
                {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
              </button>
            </div>
          </div>

          {mode === "register" && (
            <div style={{ marginBottom: 19 }}>
              <label style={styles.label} htmlFor="auth-confirm">Confirm password</label>
              <div style={styles.inputWrap}>
                <Lock size={17} />
                <input
                  id="auth-confirm"
                  style={styles.input}
                  type={showPassword ? "text" : "password"}
                  autoComplete="new-password"
                  required
                  maxLength={128}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Enter password again"
                />
              </div>
            </div>
          )}

          {error && (
            <div role="alert" style={{ padding: "12px", borderRadius: 9, background: "rgba(239,68,68,.12)", color: "#fca5a5", fontSize: 13, lineHeight: 1.5 }}>
              {error}
            </div>
          )}

          <button type="submit" disabled={loading} style={styles.submit}>
            {loading ? "Please wait..." : mode === "login" ? "Sign in" : "Create account"}
            {!loading && <ArrowRight size={17} />}
          </button>
        </form>

        <div style={{ marginTop: 24, textAlign: "center", color: "#94a3b8", fontSize: 13 }}>
          {mode === "login" ? "New to ProspectPilot? " : "Already have an account? "}
          <button
            type="button"
            onClick={() => {
              setMode(mode === "login" ? "register" : "login");
              setError("");
              setConfirmPassword("");
            }}
            style={{ border: 0, background: "transparent", color: "#5eead4", fontWeight: 700, cursor: "pointer" }}
          >
            {mode === "login" ? "Create account" : "Sign in"}
          </button>
        </div>

        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 8, marginTop: 28, color: "#64748b", fontSize: 11 }}>
          <ShieldCheck size={15} />
          Protected account access
        </div>
      </section>
    </main>
  );
}
