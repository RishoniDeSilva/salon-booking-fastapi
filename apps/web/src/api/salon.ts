import { apiFetch } from "@/api/apiFetch";
import type { components } from "@/api/schema";

export type Salon = components["schemas"]["SalonRead"];

export function getSalon(): Promise<Salon> {
  return apiFetch<Salon>("/salon");
}
