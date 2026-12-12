CREATE TABLE IF NOT EXISTS runs (
    id uuid PRIMARY KEY,
    owner text NOT NULL,
    request jsonb NOT NULL,
    status text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued','running','waiting','completed','failed')),
    pause jsonb,
    reply jsonb,
    brief jsonb,
    error text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS runs_by_user ON runs (owner, created_at DESC);
CREATE INDEX IF NOT EXISTS pending_runs ON runs (updated_at) WHERE status IN ('queued','running');

CREATE TABLE IF NOT EXISTS run_postings (
    run_id uuid REFERENCES runs(id) ON DELETE CASCADE,
    posting_id text,
    data jsonb NOT NULL,
    PRIMARY KEY (run_id, posting_id)
);
