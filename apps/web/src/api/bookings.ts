import { ApiError } from "@/api/ApiError";
import { apiFetch } from "@/api/apiFetch";
import type { components } from "@/api/schema";

export type Booking = components["schemas"]["BookingRead"];
export type BookingCreate = components["schemas"]["BookingCreate"];

export function getBookings(day: string): Promise<Booking[]> {
  return apiFetch<Booking[]>(`/bookings?day=${encodeURIComponent(day)}`);
}

/** Returns null when the booking does not exist. */
export async function getBooking(id: string): Promise<Booking | null> {
  try {
    return await apiFetch<Booking>(`/bookings/${encodeURIComponent(id)}`);
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 422)) return null;
    throw error;
  }
}

export function createBooking(body: BookingCreate): Promise<Booking> {
  return apiFetch<Booking>("/bookings", { method: "POST", body: JSON.stringify(body) });
}

export function cancelBooking(id: number): Promise<Booking> {
  return apiFetch<Booking>(`/bookings/${id}/cancel`, { method: "POST" });
}
