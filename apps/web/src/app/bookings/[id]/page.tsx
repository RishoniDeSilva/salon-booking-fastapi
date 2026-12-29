import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { getBooking } from "@/api/bookings";
import { getSalon } from "@/api/salon";
import { getService } from "@/api/services";
import { cancelAction } from "@/app/bookings/[id]/cancelAction";
import { dayIn } from "@/lib/dayIn";
import { formatDay } from "@/lib/formatDay";
import { formatTime } from "@/lib/formatTime";

export default function BookingPage({ params, searchParams }: PageProps<"/bookings/[id]">) {
  return (
    <main>
      <Suspense fallback={<p className="muted">Loading booking…</p>}>
        <BookingDetails params={params} searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function BookingDetails({ params, searchParams }: PageProps<"/bookings/[id]">) {
  const [{ id }, query] = await Promise.all([params, searchParams]);
  const [booking, salon] = await Promise.all([getBooking(id), getSalon()]);
  if (!booking) notFound();

  const service = await getService(String(booking.service_id));
  const tz = salon.timezone;
  const day = dayIn(tz, new Date(booking.starts_at));

  return (
    <>
      {query.new === "1" && booking.status === "booked" && (
        <p className="success" role="status">
          Your booking is saved.
        </p>
      )}
      <h1>Booking #{booking.id}</h1>
      <dl className="details">
        <dt>Service</dt>
        <dd>{service?.name ?? `Service ${booking.service_id}`}</dd>
        <dt>Day</dt>
        <dd>{formatDay(day)}</dd>
        <dt>Time</dt>
        <dd>
          {formatTime(booking.starts_at, tz)}–{formatTime(booking.ends_at, tz)} ({tz})
        </dd>
        <dt>Name</dt>
        <dd>{booking.customer_name}</dd>
        <dt>Phone</dt>
        <dd>{booking.customer_phone}</dd>
        <dt>Status</dt>
        <dd>
          <span className={`status status-${booking.status}`}>{booking.status}</span>
        </dd>
      </dl>

      {booking.status === "booked" ? (
        <form action={cancelAction}>
          <input type="hidden" name="booking_id" value={booking.id} />
          <p>
            <button type="submit" className="danger">
              Cancel booking
            </button>
          </p>
        </form>
      ) : (
        <p>
          <Link href={`/services/${booking.service_id}?day=${day}`}>Book another time</Link>
        </p>
      )}
      <p>
        <Link href={`/bookings?day=${day}`}>All bookings on this day</Link>
      </p>
    </>
  );
}
