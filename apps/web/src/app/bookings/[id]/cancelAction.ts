"use server";

import { redirect } from "next/navigation";

import { cancelBooking } from "@/api/bookings";

/** Runs on the server when "Cancel booking" is pressed. */
export async function cancelAction(formData: FormData) {
  const id = Number(formData.get("booking_id"));
  await cancelBooking(id);
  redirect(`/bookings/${id}`);
}
