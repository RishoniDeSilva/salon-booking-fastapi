import { ApiError } from "@/api/ApiError";

// Server-side only: pages and Server Actions call the API, the browser never does.
// So the API needs no CORS, and this address is never sent to the browser.
const API_URL = process.env.API_URL ?? "http://localhost:8000";

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "content-type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    throw new ApiError(response.status, await readDetail(response));
  }
  return (await response.json()) as T;
}

// FastAPI sends {"detail": "text"} for HTTPException and {"detail": [...]} for 422.
async function readDetail(response: Response): Promise<string> {
  const body = await response.json().catch(() => null);
  if (typeof body?.detail === "string") return body.detail;
  if (Array.isArray(body?.detail)) {
    return body.detail.map((error: { msg: string }) => error.msg).join("; ");
  }
  return response.statusText;
}
