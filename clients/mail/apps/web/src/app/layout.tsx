import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { AuthProvider } from "@/lib/auth/client-session";
import { ThemeProvider } from "@/lib/theme/theme-provider";
import ThemeScript from "@/components/ThemeScript";
import { MAIL_SITE_URL } from "@/lib/config/site";
import CookieBanner from "@/components/CookieBanner";
import { getServerSession, toPublicSession } from "@/lib/auth/server-session";
import { headers } from "next/headers";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

export const metadata: Metadata = {
  metadataBase: new URL(MAIL_SITE_URL),
  title: {
    default: "Bastionary Mail",
    template: "%s | Bastionary Mail",
  },
  description: "Modern, privacy-focused email powered by JMAP. Self-hosted, open-source email for your domain.",
  alternates: { canonical: "/" },
  applicationName: "Bastionary Mail",
  keywords: ["email", "JMAP", "privacy", "self-hosted", "open-source", "mail client"],
  openGraph: {
    title: "Bastionary Mail — Privacy-First Email",
    description: "Modern, privacy-focused email powered by JMAP. Self-hosted, open-source email for your domain.",
    siteName: "Bastionary Mail",
    type: "website",
    url: MAIL_SITE_URL,
    images: [
      {
        url: "/og-image.png",
        width: 1200,
        height: 630,
        alt: "Bastionary Mail",
        type: "image/png",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Bastionary Mail — Privacy-First Email",
    description: "Modern, privacy-focused email powered by JMAP. Self-hosted, open-source email for your domain.",
    images: ["/og-image.png"],
  },
  robots: {
    index: false,
    follow: true,
  },
};

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const serverSession = await getServerSession();
  const session = toPublicSession(serverSession);
  const nonce = (await headers()).get("x-nonce") ?? "";

  return (
    <html
      lang="en"
      className={`${inter.variable} h-full bg-[var(--bm-bg)] text-[var(--bm-fg)]`}
      suppressHydrationWarning
    >
      <head>
        <ThemeScript nonce={nonce} />
      </head>
      <body
        data-nonce={nonce}
        className="min-h-screen bg-[linear-gradient(180deg,var(--bm-bg-elevated),var(--bm-bg))] font-sans text-[var(--bm-fg)] antialiased"
      >
        <ThemeProvider>
          <AuthProvider initialSession={session}>{children}</AuthProvider>
          <CookieBanner />
        </ThemeProvider>
      </body>
    </html>
  );
}
