import { type NextRequest, NextResponse } from 'next/server';
import { getServerSession } from '@/lib/auth/server-session';

export async function POST(request: NextRequest): Promise<Response> {
  const session = await getServerSession(request);
  if (session == null) return NextResponse.json({ok: false, error: 'unauthorized'}, {status: 401});

  const payload = {
    exportVersion: 1.0,
    exportedAt: new Date().toISOString(),
    profile: {
      subject: session.user.subject,
      email: session.user.email,
      name: session.user.name,
      preferredUsername: session.user.preferredUsername,
      accountId: session.accountId
    },
    settings: {
      dataRetention: '30-days'
    },
    emailMetadata: [],
  };

  return new Response(
    JSON.stringify(payload, null, 2),
    { status: 200, headers: { 'Content-Type': 'application/json', 'Content-Disposition': 'attachment; filename=my-data.json' } },
  );
}
