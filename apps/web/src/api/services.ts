import { ApiError } from "@/api/ApiError";
import { apiFetch } from "@/api/apiFetch";
import type { components } from "@/api/schema";

// The types come from the API's OpenAPI schema (pnpm types), so they can't drift from the API.
export type Service = components["schemas"]["ServiceRead"];
export type ServiceCreate = components["schemas"]["ServiceCreate"];
export type FreeTimes = components["schemas"]["FreeTimesRead"];

export function getServices(): Promise<Service[]> {
  return apiFetch<Service[]>("/services");
}

/** Returns null when the service does not exist. */
export async function getService(id: string): Promise<Service | null> {
  try {
    return await apiFetch<Service>(`/services/${encodeURIComponent(id)}`);
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 422)) return null;
    throw error;
  }
}

export function getFreeTimes(serviceId: number, day: string): Promise<FreeTimes> {
  return apiFetch<FreeTimes>(`/services/${serviceId}/free-times?day=${encodeURIComponent(day)}`);
}

export function createService(body: ServiceCreate): Promise<Service> {
  return apiFetch<Service>("/services", { method: "POST", body: JSON.stringify(body) });
}
