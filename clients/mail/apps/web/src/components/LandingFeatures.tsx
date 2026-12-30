export default function LandingFeatures() {
  const FEATURES: { title: string; body: string }[] = [
    { title: "Your mail, your server" , 
    body: "Email is stored on infrastructure you or your organization control. Your provider is not in the data business." },
    { title: "Built for speed" , 
    body: "The inbox stays fast even with tens of thousands of messages — only the rows you can see are drawn." },
    { title: "Standards-based" , 
    body: "Talks to your mail server over JMAP, a modern internet-standard protocol. No proprietary lock-in." },
    { title: "Web, iOS, and Android" , 
    body: "One account and one mailbox across a fast web app and native mobile clients." }
  ];
  
  return (
    <section id="features" className="mx-auto w-full max-w-5xl px-6 py-20">
      <h2 className="text-center text-3xl font-semibold tracking-[-0.02em] text-[var(--bm-fg)]">
        Why Bastionary Mail
      </h2>
      <div className="mt-12 grid gap-6 sm:grid-cols-2">
        {FEATURES.map((feature) => (
          <article key={feature.title} className="rounded-xl border border-[var(--bm-border)] bg-[var(--bm-surface)] p-6">
            <h3 className="text-base font-semibold text-[var(--bm-fg)]">{feature.title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-[var(--bm-fg-muted)]">{feature.body}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
