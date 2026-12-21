"use client";

import { useState } from "react";

type ConnectionStatus = "connecting" | "connected" | "error";

interface HealthResponse {
  status?: string;
}

export default function Home() {
  const [cash] = useState<string>("10,000");
  const [status, setStatus] = useState<ConnectionStatus>("connecting");
  const [detail, setDetail] = useState<string>("");

  async function checkHealth(): Promise<void> {
    setStatus("connecting");
    setDetail("Contacting /api/health…");
    try {
      const response = await fetch("/api/health", {
        headers: { Accept: "application/json" },
        cache: "no-store",
      });
      if (!response.ok) {
        setStatus("error");
        setDetail(`Health check failed with HTTP ${response.status}.`);
        return;
      }
      const payload = (await response.json()) as HealthResponse;
      if (payload.status === "ok") {
        setStatus("connected");
        setDetail("Backend reported {\"status\": \"ok\"}.");
      } else {
        setStatus("error");
        setDetail(`Unexpected health payload: ${JSON.stringify(payload)}`);
      }
    } catch (error) {
      setStatus("error");
      setDetail(
        error instanceof Error
          ? `Health check error: ${error.message}`
          : "Health check error.",
      );
    }
  }

  return (
    <main>
      <header>
        <h1>FinAlly</h1>
      </header>
      <section aria-label="Account summary">
        <p>
          Cash: <strong>${cash}</strong>
        </p>
      </section>
      <section aria-label="Stream status">
        <p>
          <span aria-hidden="true">●</span> Market stream: {status}
        </p>
        <button type="button" onClick={checkHealth}>
          Check backend health
        </button>
        {detail ? <p role="status">{detail}</p> : null}
      </section>
    </main>
  );
}