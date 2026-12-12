export async function submit(url: string, data: unknown, method = "POST") {
  const result = await fetch(url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (
    !result.ok ||
    !result.headers.get("content-type")?.includes("application/json")
  ) {
    if (result.status === 409)
      throw new Error("This step has changed. Refresh to see the current run.");
    if (result.status === 422)
      throw new Error(
        "Check the fields, including the date range and title count.",
      );
    throw new Error(
      "Could not save. Refresh the page and check your connection.",
    );
  }
  return result.json();
}
