"use server";

import { redirect } from "next/navigation";

import { ApiError } from "@/api/ApiError";
import { createService } from "@/api/services";

/** Runs on the server when the "Add a service" form is sent. */
export async function createServiceAction(formData: FormData) {
  try {
    await createService({
      name: String(formData.get("name") ?? ""),
      duration_minutes: Number(formData.get("duration_minutes")),
      price: String(formData.get("price") ?? ""),
    });
  } catch (error) {
    // A short code in the URL, not the API's text: the page decides what to show.
    if (error instanceof ApiError && error.status === 409) redirect("/?error=duplicate");
    if (error instanceof ApiError && error.status === 422) redirect("/?error=invalid");
    throw error;
  }
  redirect("/");
}
