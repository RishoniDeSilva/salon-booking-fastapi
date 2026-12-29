import Form from "next/form";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { type Salon, getSalon } from "@/api/salon";
import { getFreeTimes, getService } from "@/api/services";
import { bookAction } from "@/app/services/[id]/bookAction";
import { dayIn } from "@/lib/dayIn";
import { formatDay } from "@/lib/formatDay";
import { formatTime } from "@/lib/formatTime";
import { isDay } from "@/lib/isDay";
import { weekdayIndex } from "@/lib/weekdayIndex";
import { weekdayName } from "@/lib/weekdayName";

const ERRORS: Record<string, string> = {
  taken: "Sorry, that time is not free any more. Please pick another time.",
  invalid: "Check your name and phone number (at least 6 characters).",
};

export default function ServicePage({ params, searchParams }: PageProps<"/services/[id]">) {
  return (
    <main>
      <p>
        <Link href="/">← All services</Link>
      </p>
      <Suspense fallback={<p className="muted">Loading free times…</p>}>
        <ServiceBooking params={params} searchParams={searchParams} />
      </Suspense>
    </main>
  );
}

async function ServiceBooking({ params, searchParams }: PageProps<"/services/[id]">) {
  const [{ id }, query] = await Promise.all([params, searchParams]);
  const [service, salon] = await Promise.all([getService(id), getSalon()]);
  if (!service) notFound();

  const today = dayIn(salon.timezone);
  const day = isDay(query.day) ? query.day : today;
  const { free_times: freeTimes, timezone } = await getFreeTimes(service.id, day);
  const error = typeof query.error === "string" ? ERRORS[query.error] : undefined;

  return (
    <>
      <h1>{service.name}</h1>
      <p className="muted">
        {service.duration_minutes} minutes · {service.price}
      </p>

      {/* A GET form: it only changes ?day= in the URL. No JavaScript state needed. */}
      <Form action={`/services/${service.id}`} className="day-picker">
        <label>
          Day
          <input type="date" name="day" defaultValue={day} min={today} required />
        </label>
        <button type="submit">Show free times</button>
      </Form>

      <h2>{formatDay(day)}</h2>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {freeTimes.length === 0 ? (
        <p className="muted">{whyNoFreeTimes(day, today, salon)}</p>
      ) : (
        <form action={bookAction} className="form">
          <input type="hidden" name="service_id" value={service.id} />
          <input type="hidden" name="day" value={day} />
          <fieldset className="times">
            <legend>Pick a time ({timezone})</legend>
            {freeTimes.map((startsAt) => (
              <label key={startsAt} className="time">
                <input type="radio" name="starts_at" value={startsAt} required />
                {formatTime(startsAt, timezone)}
              </label>
            ))}
          </fieldset>
          <label>
            Your name
            <input name="customer_name" required maxLength={100} autoComplete="name" />
          </label>
          <label>
            Phone
            <input
              name="customer_phone"
              type="tel"
              required
              minLength={6}
              maxLength={30}
              autoComplete="tel"
            />
          </label>
          <button type="submit">Book</button>
        </form>
      )}
    </>
  );
}

function whyNoFreeTimes(day: string, today: string, salon: Salon): string {
  // "YYYY-MM-DD" texts sort the same way as the dates they stand for.
  if (day < today) return "This day is in the past. Pick another day.";
  if (salon.closed_weekdays.includes(weekdayIndex(day))) {
    return `The salon is closed on ${weekdayName(weekdayIndex(day))}s. Pick another day.`;
  }
  return "No free times left on this day. Pick another day.";
}
