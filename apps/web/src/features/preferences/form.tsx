"use client";
import { useState } from "react";
import { submit } from "../runs/submit";
import { currencies } from "../runs/types";
import { useRouter } from "next/navigation";

export function Preferences({ currency }: { currency: string | null }) {
  const [message, setMessage] = useState("");
  const router = useRouter();
  return (
    <form
      className="card"
      onSubmit={async (event) => {
        event.preventDefault();
        const value = new FormData(event.currentTarget).get("currency");
        try {
          await submit(
            "/api/preferences",
            { currency: value || null },
            "PATCH",
          );
          setMessage("Saved for future searches.");
          router.refresh();
        } catch (e) {
          setMessage(String(e));
        }
      }}
    >
      <h2>Report currency</h2>
      <p>
        Use this default for new searches. You can override it for any
        individual brief.
      </p>
      <select
        aria-label="Preferred currency"
        name="currency"
        defaultValue={currency || ""}
        onChange={() => setMessage("")}
      >
        <option value="">Use local currency</option>
        {currencies.map((v) => (
          <option key={v}>{v}</option>
        ))}
      </select>
      <div className="row">
        <button>Save preferences</button>
        <small role="status">{message}</small>
      </div>
    </form>
  );
}
