"use client";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <main>
      <h2>Workspace unavailable</h2>
      <p>Check the connection to the scouting service and try again.</p>
      <button onClick={reset}>Try again</button>
    </main>
  );
}
