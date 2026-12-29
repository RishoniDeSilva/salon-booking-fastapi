"use server";

import { redirect } from "next/navigation";

import { ApiError } from "@/api/ApiError";
import { type Booking, createBooking } from "@/api/bookings";

/** Runs on the server when the booking form is sent. */
export async function bookAction(formData: FormData) {
  const serviceId = Number(formData.get("service_id"));
  const day = String(formData.get("day") ?? "");

  let booking: Booking;
  try {
    booking = await createBooking({
      service_id: serviceId,
      customer_name: String(formData.get("customer_name") ?? ""),
      customer_phone: String(formData.get("customer_phone") ?? ""),
      // The exact text the API sent in free-times, so the API gets back the same moment.
      starts_at: String(formData.get("starts_at") ?? ""),
    });
  } catch (error) {
    if (error instanceof ApiError && (error.status === 409 || error.status === 422)) {
      const code = error.status === 409 ? "taken" : "invalid";
      redirect(`/services/${serviceId}?day=${encodeURIComponent(day)}&error=${code}`);
    }
    throw error;
  }
  redirect(`/bookings/${booking.id}?new=1`);
}
