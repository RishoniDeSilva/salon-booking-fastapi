import Link from "next/link";
import { Suspense } from "react";

import { getSalon } from "@/api/salon";
import { getServices } from "@/api/services";
import { createServiceAction } from "@/app/createServiceAction";
import { weekdayName } from "@/lib/weekdayName";

const ERRORS: Record<string, string> = {
  duplicate: "A service with this name already exists.",
  invalid: "Check the form: a name, 1–480 minutes, and a price of 0 or more.",
};

// The page itself has no data, so Next.js can send it at once.
// Each <Suspense> part loads its data from the API on every request.
export default function HomePage({ searchParams }: PageProps<"/">) {
  return (
    <main>
      <h1>Services</h1>
      <Suspense fallback={<p className="muted">Loading opening hours…</p>}>
        <OpeningHours />
      </Suspense>
      <Suspense fallback={<p className="muted">Loading services…</p>}>
        <ServiceList />
      </Suspense>

      <section className="card">
        <h2>Add a service</h2>
        <Suspense fallback={null}>
          <FormError searchParams={searchParams} />
        </Suspense>
        <form action={createServiceAction} className="form">
          <label>
            Name
            <input name="name" required maxLength={100} />
          </label>
          <label>
            Duration (minutes)
            <input name="duration_minutes" type="number" required min={1} max={480} step={1} />
          </label>
          <label>
            Price
            <input name="price" type="number" required min={0} step="0.01" />
          </label>
          <button type="submit">Add service</button>
        </form>
      </section>
    </main>
  );
}

async function OpeningHours() {
  const salon = await getSalon();
  const closed = salon.closed_weekdays.map(weekdayName).join(", ");
  return (
    <p className="muted">
      Open {salon.opening_time.slice(0, 5)}–{salon.closing_time.slice(0, 5)}
      {closed && ` · Closed on ${closed}`} · Times in {salon.timezone}
    </p>
  );
}

async function ServiceList() {
  const services = await getServices();
  if (services.length === 0) {
    return <p>No services yet. Add the first one below.</p>;
  }
  return (
    <ul className="service-list">
      {services.map((service) => (
        <li key={service.id}>
          <Link href={`/services/${service.id}`}>
            <strong>{service.name}</strong>
            <span className="muted">
              {service.duration_minutes} min · {service.price}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

async function FormError({ searchParams }: Pick<PageProps<"/">, "searchParams">) {
  const { error } = await searchParams;
  const message = typeof error === "string" ? ERRORS[error] : undefined;
  return message ? (
    <p className="error" role="alert">
      {message}
    </p>
  ) : null;
}
