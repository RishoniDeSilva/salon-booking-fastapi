import type { Metadata } from "next";
import Link from "next/link";

import "./globals.css";

export const metadata: Metadata = {
  title: "Salon",
  description: "Book a salon service.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en">
      <body>
        <header className="site-header">
          <Link href="/" className="brand">
            Salon
          </Link>
          <nav>
            <Link href="/">Services</Link>
            <Link href="/bookings">Bookings</Link>
          </nav>
        </header>
        {children}
      </body>
    </html>
  );
}
