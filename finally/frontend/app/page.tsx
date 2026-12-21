"use client";

import { useCallback, useEffect, useState } from "react";

type ConnectionStatus = "connecting" | "connected" | "error";

interface HealthResponse {
  status?: string;
}

export default function Home() {
  const [status, setStatus] = useState<ConnectionStatus>("connecting");

  const checkHealth = useCallback(async (): Promise<void> => {
    setStatus("connecting");
    try {
      const response = await fetch("/api/health", {
        headers: { Accept: "application/json" },
        cache: "no-store",
      });
      if (!response.ok) {
        setStatus("error");
        return;
      }
      const payload = (await response.json()) as HealthResponse;
      setStatus(payload.status === "ok" ? "connected" : "error");
    } catch {
      setStatus("error");
    }
  }, []);

  useEffect(() => {
    void checkHealth();
  }, [checkHealth]);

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
        <button
          type="button"
          onClick={() => void checkHealth()}
          aria-label="Check backend connection"
        >
          Check connection
        </button>
      </section>
    </main>
  );
}