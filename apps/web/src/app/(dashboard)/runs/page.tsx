import {
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  MapPin,
  Search,
} from "lucide-react";
import Link from "next/link";
import { scout } from "@/server/scout-client";
import { Scope } from "@/app/brand";
import { RequestForm } from "@/features/runs/request";
import type { Run } from "@/features/runs/types";

export default async function Runs({
  searchParams,
}: {
  searchParams: Promise<{ page?: string }>;
}) {
  const page = Math.max(1, Math.floor(Number((await searchParams).page) || 1));
  const [history, preferences] = await Promise.all([
    scout("/runs?offset=" + (page - 1) * 20),
    scout("/me/preferences"),
  ]);
  if (!history.ok || !preferences.ok) throw new Error("Service unavailable");
  const runs: Run[] = await history.json();
  const currency = (await preferences.json()).currency;
  return (
    <>
      <div className="hero">
        <Scope />
        <div className="eyebrow">
          <Search size={15} />
          Market research
        </div>
        <h1>Explore a hiring market</h1>
        <p>
          Compare demand, salaries and skills for a role in your target
          location.
        </p>
      </div>
      <RequestForm currency={currency} />
      <div className="row title">
        <h2>Recent searches</h2>
        <div className="row">
          {page > 1 && (
            <Link href={"/runs?page=" + (page - 1)}>
              <ChevronLeft />
              Newer
            </Link>
          )}
          {runs.length === 20 && (
            <Link href={"/runs?page=" + (page + 1)}>
              Older
              <ChevronRight />
            </Link>
          )}
        </div>
      </div>
      <section className="card history">
        {runs.map((run) => (
          <Link className="record" key={run.id} href={"/runs/" + run.id}>
            <strong>{run.request.role}</strong>
            <span>
              <MapPin size={16} /> {run.request.location}
            </span>
            <small>
              {new Date(run.created_at).toLocaleDateString("en-GB", {
                day: "numeric",
                month: "short",
                year: "numeric",
              })}
            </small>
            <small className={run.status + " badge"}>
              {run.status === "waiting" ? "Review needed" : run.status}
            </small>
            <ArrowUpRight size={18} />
          </Link>
        ))}
        {!runs.length && (
          <div className="empty">
            <Search />
            <strong>No searches here yet</strong>
            <p>Start a search above to save your first market brief.</p>
          </div>
        )}
      </section>
    </>
  );
}
