export default function Home() {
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
      <section aria-label="Stream status">
        <p>
          <span aria-hidden="true">●</span> Market stream: connecting
        </p>
      </section>
    </main>
  );
}