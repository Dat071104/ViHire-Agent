const statusCards = [
  {
    title: "Phase 0",
    status: "Complete",
    detail: "Product contract and machine-readable policy are in place.",
  },
  {
    title: "Phase 1",
    status: "In Progress",
    detail: "Repo skeleton is available for backend, frontend, and infrastructure.",
  },
  {
    title: "Future Gates",
    status: "Deferred",
    detail: "Upload, matching, ranking, AI actions, and LangGraph remain intentionally unimplemented.",
  },
];

export default function App() {
  return (
    <main className="app-shell">
      <section className="hero">
        <p className="eyebrow">ViHire-Agent / HR Workflow Skeleton</p>
        <h1>Controlled recruitment copilot foundation</h1>
        <p className="lede">
          This Phase 1 shell preserves product boundaries for future HR workflow work
          without implementing candidate processing, ranking, or AI execution yet.
        </p>
      </section>

      <section className="status-grid" aria-label="project status">
        {statusCards.map((card) => (
          <article className="status-card" key={card.title}>
            <p className="status-card__title">{card.title}</p>
            <h2>{card.status}</h2>
            <p>{card.detail}</p>
          </article>
        ))}
      </section>

      <section className="placeholder-panel">
        <div>
          <p className="eyebrow">Planned backend boundaries</p>
          <h2>Sessions, JD, candidates, actions, audit, scoring profiles, uploads, ranking, and workflow events</h2>
        </div>
        <p>
          The UI remains a placeholder shell until the Phase 2+ workflow and durable
          state contracts are implemented.
        </p>
      </section>
    </main>
  );
}
