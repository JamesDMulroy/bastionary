import type { Metadata } from "next";
import LandingHero from "@/components/LandingHero";
import LandingFeatures from "@/components/LandingFeatures";

export const metadata: Metadata = {
  title: "Welcome",
  description: "Bastionary Mail — a modern, privacy-focused, self-hosted email client suite for web, iOS, and Android.",
  alternates: { canonical: "/welcome" },
};

export default function WelcomePage() { 
  return (
    <main>
      <LandingHero />
      <LandingFeatures />
      <footer className="mx-auto w-full max-w-5xl border-t border-[var(--bm-border)] px-6 py-10 text-sm text-[var(--bm-fg-muted)]">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <span>Bastionary Mail — part of the open-source Bastionary platform</span>
          <div className="flex gap-6">
            <a href="/login" className="transition hover:text-[var(--bm-fg)]">Sign in</a>
          </div>
        </div>
      </footer>
    </main>
  );
}
