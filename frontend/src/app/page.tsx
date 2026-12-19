import { HealthStatusCard } from "@/components/health-status-card";

export default function FoundationPage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col justify-center gap-8 px-6 py-16">
      <header className="space-y-3">
        <p className="text-xs font-semibold uppercase tracking-widest text-sky-400">
          Module M1 — Application Foundation
        </p>
        <h1 className="text-3xl font-semibold tracking-tight text-white">KIZUNA</h1>
        <p className="text-sm leading-relaxed text-slate-400">
          Multilingual, evidence-grounded technical research platform. This shell verifies the
          Next.js 15, React 19, TypeScript, and Tailwind CSS foundation and checks the FastAPI
          liveness endpoint. Feature modules (M2–M17) have not been implemented yet.
        </p>
      </header>

      <HealthStatusCard />

      <footer className="border-t border-slate-800 pt-4 text-xs text-slate-500">
        Foundation scope only: no authentication, document ingestion, retrieval, chat, or graph
        features are active in M1.
      </footer>
    </main>
  );
}
