"use client";

import { useEffect, useState } from "react";

import { ApiClientError, fetchBackendHealth, getApiBaseUrl } from "@/lib/api/client";
import type { HealthResponse } from "@/lib/api/types";

type HealthCheckState =
  | { kind: "loading" }
  | { kind: "ok"; data: HealthResponse }
  | { kind: "error"; message: string };

export function HealthStatusCard() {
  const [state, setState] = useState<HealthCheckState>({ kind: "loading" });
  const apiUrl = getApiBaseUrl();

  useEffect(() => {
    const controller = new AbortController();
    fetchBackendHealth(controller.signal)
      .then((data) => {
        setState({ kind: "ok", data });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) {
          return;
        }
        if (error instanceof ApiClientError) {
          setState({ kind: "error", message: `${error.code}: ${error.message}` });
          return;
        }
        setState({
          kind: "error",
          message: error instanceof Error ? error.message : "Backend unreachable.",
        });
      });

    return () => controller.abort();
  }, []);

  return (
    <section className="rounded-lg border border-slate-800 bg-slate-900 p-6">
      <div className="flex items-center justify-between gap-4">
        <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-400">
          Backend Health Check
        </h2>
        <span className="text-xs font-mono text-slate-500">{apiUrl}/health</span>
      </div>

      <div className="mt-4 text-sm">
        {state.kind === "loading" && (
          <p className="text-slate-300">Checking live backend liveness endpoint...</p>
        )}
        {state.kind === "ok" && (
          <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div>
              <dt className="text-xs text-slate-500">Status</dt>
              <dd className="font-mono text-emerald-400">{state.data.status}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Service</dt>
              <dd className="font-mono text-slate-200">{state.data.service}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Version</dt>
              <dd className="font-mono text-slate-200">{state.data.version}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Environment</dt>
              <dd className="font-mono text-slate-200">{state.data.environment}</dd>
            </div>
          </dl>
        )}
        {state.kind === "error" && (
          <p className="font-mono text-amber-400">Unavailable — {state.message}</p>
        )}
      </div>
    </section>
  );
}
