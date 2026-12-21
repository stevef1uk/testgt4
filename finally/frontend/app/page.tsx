"use client";

import { useEffect, useState } from "react";

type ConnectionStatus = "connecting" | "connected" | "error";

interface HealthResponse {
  status?: string;
}

export default function Home() {
  const [status, setStatus] = useState<ConnectionStatus>("connecting");

  useEffect(() => {
    let cancelled = false;

    async function checkHealth(): Promise<void> {
      try {
        const response = await fetch("/api/health", {
          headers: { Accept: "application/json" },
          cache: "no-store",
        });
        if (cancelled) return;
        if (!response.ok) {
          setStatus("error");
          return;
        }
        const payload = (await response.json()) as HealthResponse;
        if (cancelled) return;
        setStatus(payload.status === "ok" ? "connected" : "error");
      } catch {
        if (!cancelled) setStatus("error");
      }
    }

    checkHealth();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <main>
      <header>
        <h1>FinAlly</h1>
      </header>
      <section aria-label="Account summary">
        <p>
          Cash: <strong>$10,000</strong>
        </p>
      </section>
      <section aria-label="Backend connection status">
        <p>
          <span aria-hidden="true">●</span> Backend connection: {status}
        </p>
      </section>
    </main>
  );
}