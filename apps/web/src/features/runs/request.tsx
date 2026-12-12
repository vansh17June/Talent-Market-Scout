"use client";
import {
  ArrowRight,
  BriefcaseBusiness,
  MapPin,
  SlidersHorizontal,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { countries, currencies } from "./types";
import { submit } from "./submit";

export function RequestForm({ currency }: { currency: string | null }) {
  const router = useRouter();
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  return (
    <form
      className="card request"
      onSubmit={async (event) => {
        event.preventDefault();
        setPending(true);
        setError("");
        const data = Object.fromEntries(new FormData(event.currentTarget));
        try {
          const result = await submit("/api/runs", {
            ...data,
            currency: data.currency || null,
          });
          router.push("/runs/" + result.id);
        } catch (e) {
          setError(String(e));
          setPending(false);
        }
      }}
    >
      <div className="fields">
        <label>
          Job title
          <div className="input">
            <BriefcaseBusiness />
            <input
              name="role"
              placeholder="e.g. Data Analyst"
              required
              maxLength={160}
            />
          </div>
        </label>
        <label>
          Location
          <div className="input">
            <MapPin />
            <input
              name="location"
              placeholder="e.g. Bangalore"
              required
              maxLength={160}
            />
          </div>
        </label>
        <label>
          Country
          <select name="country">
            {Object.entries(countries).map(([id, name]) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <button disabled={pending}>
          {pending ? "Starting…" : "Start search"} <ArrowRight size={17} />
        </button>
      </div>
      <details>
        <summary>
          <SlidersHorizontal size={16} />
          Search options
        </summary>
        <div className="grid">
          <label>
            Seniority
            <select name="seniority">
              {["Any", "Junior", "Mid", "Senior"].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <label>
            Work mode
            <select name="work_mode">
              {["Any", "Remote", "Hybrid", "On-site"].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <label>
            Report currency
            <select name="currency">
              <option value="">
                {currency ? currency + " (saved)" : "Local currency"}
              </option>
              {currencies.map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
        </div>
      </details>
      {error && <p role="alert">{error}</p>}
    </form>
  );
}
