import type { Brief } from "./types";
import { Download } from "lucide-react";

export function Report({ id, brief: b }: { id: string; brief: Brief }) {
  const m = b.metrics;
  const money = (v: number) =>
    v.toLocaleString("en-US", { maximumFractionDigits: 0 });
  return (
    <>
      <div className="card summary">
        <div className="row">
          <h2>Market brief</h2>
          {["json", "md"].map((fmt) => (
            <a key={fmt} href={`/api/runs/${id}/export?format=${fmt}`}>
              <Download size={16} />
              {fmt === "md" ? "Markdown" : "JSON"}
            </a>
          ))}
        </div>
        <p>{b.summary.join(" ")}</p>
        <strong>{b.outlook}</strong> · {b.reason}
      </div>
      <div className="grid metrics">
        <div className="card">
          Relevant jobs<b>{m.postings}</b>
          <small>{m.recent_7d} posted in the last 7 days</small>
        </div>
        <div className="card">
          Annual median
          <b>{m.median ? b.currency + " " + money(m.median) : "Unavailable"}</b>
          <small>{m.salary_count} comparable salaries</small>
        </div>
        <div className="card">
          Pay disclosure
          <b>{m.disclosure_pct == null ? "—" : m.disclosure_pct + "%"}</b>
          <small>Across matching listings</small>
        </div>
      </div>
      <div className="grid two">
        {[
          ["Requested skills", m.skills],
          ["Top employers", m.employers],
        ].map(([title, values]) => (
          <section className="card" key={String(title)}>
            <h2>{String(title)}</h2>
            {Object.entries(values as Record<string, number>)
              .sort((a, b) => b[1] - a[1])
              .map(([label, count]) => (
                <div className="bar" key={label}>
                  <span>{label}</span>
                  <meter min="0" max={m.postings} value={count} />
                  {count}
                </div>
              ))}
            {!Object.keys(values).length && <p>Insufficient data</p>}
          </section>
        ))}
      </div>
      <div className="card">
        <h2>Recommended job ad</h2>
        <h3>{b.suggested_title}</h3>
        <p>
          Annual band ·{" "}
          {b.salary_band
            ? b.currency + " " + b.salary_band.map(money).join(" – ")
            : "Insufficient salary data"}
        </p>
        <p>
          Lead skills · {b.top_skills.join(", ") || "Insufficient skill data"}
        </p>
        <details>
          <summary>Evidence and confidence</summary>
          {b.insights.map((item, i) => (
            <details key={i}>
              <summary>
                {item.text} · {item.confidence} · n={item.count}
              </summary>
              {b.sources
                .filter((s) => item.evidence_ids.includes(s.id))
                .map((s) => (
                  <div key={s.id}>
                    {s.url ? (
                      <a href={s.url} target="_blank" rel="noopener noreferrer">
                        {s.title}
                      </a>
                    ) : (
                      s.title
                    )}{" "}
                    · {s.company} · {s.posted}
                  </div>
                ))}
            </details>
          ))}
        </details>
        <details>
          <summary>Run notes</summary>
          <ul>
            {b.run_notes.map((v, i) => (
              <li key={i}>{v}</li>
            ))}
          </ul>
        </details>
      </div>
    </>
  );
}
