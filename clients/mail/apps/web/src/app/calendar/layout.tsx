import { requireServerSession } from "@/lib/auth/server-session";

export const dynamic = "force-dynamic";

export default async function CalendarLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  await requireServerSession();
  return <main className="min-h-screen bg-[var(--bm-bg)] text-[var(--bm-fg)]">{children}</main>;
}
