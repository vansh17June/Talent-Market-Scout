import Link from "next/link";
import { notFound } from "next/navigation";
import { scout } from "@/server/scout-client";
import { Progress } from "@/features/runs/progress";
import { Report } from "@/features/runs/report";
import type { Run } from "@/features/runs/types";

export default async function RunPage({
  params,
}: {
  params: Promise<{ runId: string }>;
}) {
  const { runId } = await params;
  if (!/^[a-f0-9-]{36}$/.test(runId)) notFound();
  const response = await scout("/runs/" + runId);
  if (response.status === 404) notFound();
  if (!response.ok) throw new Error("Could not open that search");
  const run: Run = await response.json();
  return (
    <div className={run.brief ? "" : "narrow"}>
      <Link href="/runs">← All searches</Link>
      <h1>{run.brief?.suggested_title || run.request.role}</h1>
      <p className="sub">
        {run.brief?.location || run.request.location} ·{" "}
        {run.request.country.toUpperCase()} · {run.request.currency}
      </p>
      {run.brief ? (
        <Report id={runId} brief={run.brief} />
      ) : (
        <Progress key={run.pause?.id || run.status} run={run} />
      )}
    </div>
  );
}
