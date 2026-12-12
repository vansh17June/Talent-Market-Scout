export type Plan = {
  titles: string[];
  location: string;
  days: number;
  max_days: number;
  target: number;
};
export type Pause =
  | { id: string; kind: "clarify"; questions: string[] }
  | { id: string; kind: "plan"; plan: Plan; request: Run["request"] };
export type Run = {
  id: string;
  status: "queued" | "waiting" | "running" | "completed" | "failed";
  request: {
    role: string;
    location: string;
    country: string;
    currency: string;
    work_mode: string;
    seniority: string;
  };
  created_at: string;
  error?: string;
  pause?: Pause;
  brief?: Brief;
};
export type Brief = {
  location: string;
  summary: string[];
  outlook: string;
  reason: string;
  suggested_title: string;
  metrics: {
    postings: number;
    recent_7d: number;
    median: number | null;
    skills: Record<string, number>;
    employers: Record<string, number>;
    disclosure_pct: number | null;
    salary_count: number;
  };
  insights: {
    text: string;
    count: number;
    confidence: string;
    evidence_ids: string[];
  }[];
  currency: string;
  salary_band: number[] | null;
  top_skills: string[];
  run_notes: string[];
  sources: {
    id: string;
    title: string;
    company: string;
    url: string;
    posted: string;
  }[];
};
export const currencies = ["INR", "USD", "GBP", "EUR", "CAD", "AUD"];
export const countries = {
  in: "India",
  us: "United States",
  gb: "United Kingdom",
  ca: "Canada",
  au: "Australia",
  fr: "France",
  de: "Germany",
  nl: "Netherlands",
};
