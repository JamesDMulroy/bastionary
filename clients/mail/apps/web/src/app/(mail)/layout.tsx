import { MailShellProvider } from "@/components/MailShellContext";
import { MailViewport } from "@/components/MailViewport";
import { requireServerSession } from "@/lib/auth/server-session";

export const dynamic = "force-dynamic";

export default async function MailLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  await requireServerSession();

  return (
    <main className="flex min-h-screen flex-col">
      <MailShellProvider>
        <MailViewport>{children}</MailViewport>
      </MailShellProvider>
    </main>
  );
}
