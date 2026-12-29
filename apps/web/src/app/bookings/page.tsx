import Form from "next/form";
import Link from "next/link";
import { Suspense } from "react";

import { getBookings } from "@/api/bookings";
import { getSalon } from "@/api/salon";
import { getServices } from "@/api/services";
import { dayIn } from "@/lib/dayIn";
import { formatDay } from "@/lib/formatDay";
import { formatTime } from "@/lib/formatTime";
import { isDay } from "@/lib/isDay";

export default function BookingsPage({ searchParams }: PageProps<"/bookings">) {
  return (
    <main>
      <h1>Bookings</h1>
      <Suspense fallback={<p className="muted">Loading bookings…</p>}>
        <BookingList searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function BookingList({ searchParams }: Pick<PageProps<"/bookings">, "searchParams">) {
  const [query, salon, services] = await Promise.all([searchParams, getSalon(), getServices()]);
  const tz = salon.timezone;
  const day = isDay(query.day) ? query.day : dayIn(tz);
  const bookings = await getBookings(day);
  const serviceNames = new Map(services.map((service) => [service.id, service.name]));

  return (
    <>
      <Form action="/bookings" className="day-picker">
        <label>
          Day
          <input type="date" name="day" defaultValue={day} required />
        </label>
        <button type="submit">Show bookings</button>
      </Form>

      <h2>{formatDay(day)}</h2>
      {bookings.length === 0 ? (
        <p className="muted">No bookings on this day.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Time ({tz})</th>
              <th>Service</th>
              <th>Customer</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {bookings.map((booking) => (
              <tr key={booking.id}>
                <td>
                  <Link href={`/bookings/${booking.id}`}>
                    {formatTime(booking.starts_at, tz)}–{formatTime(booking.ends_at, tz)}
                  </Link>
                </td>
                <td>{serviceNames.get(booking.service_id) ?? `Service ${booking.service_id}`}</td>
                <td>{booking.customer_name}</td>
                <td>
                  <span className={`status status-${booking.status}`}>{booking.status}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
