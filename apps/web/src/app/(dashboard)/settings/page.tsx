import Link from "next/link";
import { scout } from "@/server/scout-client";
import { Preferences } from "@/features/preferences/form";

export default async function Settings() {
  const response = await scout("/me/preferences");
  if (!response.ok) throw new Error("Cannot read preferences");
  return (
    <div className="narrow">
      <Link href="/runs">← All searches</Link>
      <h1>Preferences</h1>
      <Preferences currency={(await response.json()).currency} />
    </div>
  );
}
