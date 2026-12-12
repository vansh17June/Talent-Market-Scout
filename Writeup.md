# Talent Market Scout · Design decisions

## Why use a graph?

The agent makes two decisions a recruiter should be able to inspect. Is the request specific enough to search? Is the evidence sufficient to write a brief? A LangGraph StateGraph makes both decisions explicit. The typed state carries the normalized request, answers, approved plan, search attempt, posting IDs, batch results, notes and final brief. PostgreSQL holds listing snapshots so checkpoints stay small.

Next.js handles sign-in and review screens. FastAPI verifies a short-lived signed account identity, checks ownership and queues work. A worker executes one run at a time. Multiple workers can share the database because a PostgreSQL advisory lock coordinates execution per run. Each worker bounds parallel model calls.

## Two human decisions

“Engineer in Texas” needs a discipline and a geographic scope. The clarification node raises an interrupt. The worker saves the pending prompt and releases its execution slot. A response must match the owner and current pause. The worker passes the answer to Command on the original thread. A separate pause lets the recruiter edit titles, location, time windows and target before fetching. A PostgreSQL-backed LangGraph Store remembers currency across threads. A one-run override leaves that preference intact.

## Evidence and limits

In live mode Groq chooses approved search calls through a LangChain tool. The graph can widen the query twice. After deduplication, Send dispatches small batches and a reducer merges them by batch ID. Python computes counts and pay statistics over individual observations. Pydantic validates narrative fields and the complete brief before both exports.

Some ads omit salaries or use inconsistent periods. Missing comparable pay suppresses band recommendations. A failed extraction batch reduces skill coverage, and a small or skewed search weakens conclusions. Posting volume also leaves candidate supply unknown. The included examples demonstrate workflow behavior using fictional data.

## Next iteration

Compare relevance decisions against recruiter-reviewed searches, calibrate confidence thresholds by market and measure how often the recommended band changes as more listings arrive. For sustained traffic, add a shared provider quota and retention rules for completed runs.
