"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { Run } from "./types";
import { submit } from "./submit";

export function Progress({ run }: { run: Run }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const pause = run.pause;
  useEffect(() => {
    if (run.status === "queued" || run.status === "running") {
      const timer = setInterval(() => router.refresh(), 1800);
      return () => clearInterval(timer);
    }
  }, [run.status, router]);
  if (run.error)
    return (
      <div className="card" role="alert">
        {run.error}
      </div>
    );
  if (!pause)
    return (
      <div className="card row">
        <div className="spinner" />
        Processing your search…
      </div>
    );
  return (
    <form
      className="card"
      onSubmit={async (event) => {
        event.preventDefault();
        const values = new FormData(event.currentTarget);
        const data =
          pause.kind === "clarify"
            ? { answers: values.getAll("answer") }
            : {
                plan: {
                  titles: String(values.get("titles"))
                    .split(",")
                    .map((v) => v.trim())
                    .filter(Boolean),
                  location: values.get("location"),
                  days: Number(values.get("days")),
                  max_days: Number(values.get("max_days")),
                  target: Number(values.get("target")),
                },
              };
        setBusy(true);
        try {
          await submit("/api/runs/" + run.id + "/resume", {
            pause_id: pause.id,
            ...data,
          });
          router.refresh();
        } catch (e) {
          setError(String(e));
          setBusy(false);
        }
      }}
    >
      {pause.kind === "clarify" ? (
        <>
          <h2>Clarify your search</h2>
          {pause.questions.map((q, i) => (
            <label key={i}>
              {q}
              <input name="answer" maxLength={160} required />
            </label>
          ))}
        </>
      ) : (
        <>
          <h2>Review search plan</h2>
          <p>Check the search terms and limits before gathering listings.</p>
          <label>
            Job titles · up to four, separated by commas
            <input
              name="titles"
              required
              defaultValue={pause.plan.titles.join(", ")}
            />
          </label>
          <label>
            Location within {pause.request.country.toUpperCase()}
            <input
              name="location"
              required
              maxLength={160}
              defaultValue={pause.plan.location}
            />
          </label>
          <div className="grid">
            <label>
              Days to search
              <input
                type="number"
                required
                name="days"
                min={1}
                max={90}
                defaultValue={pause.plan.days}
              />
            </label>
            <label>
              Expand up to (days)
              <input
                type="number"
                required
                name="max_days"
                min={1}
                max={90}
                defaultValue={pause.plan.max_days}
              />
            </label>
            <label>
              Target listings
              <input
                type="number"
                required
                name="target"
                min={1}
                max={500}
                defaultValue={pause.plan.target}
              />
            </label>
          </div>
        </>
      )}
      {error && <p role="alert">{error}</p>}
      <button disabled={busy}>
        {busy
          ? "Saving…"
          : pause.kind === "plan"
            ? "Approve and search"
            : "Continue"}
      </button>
    </form>
  );
}
