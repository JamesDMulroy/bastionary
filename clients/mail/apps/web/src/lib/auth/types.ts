export interface SessionUser {
  subject: string;
  email: string | null;
  name: string | null;
  preferredUsername: string | null;
}

export interface PublicSession {
  issuer: string;
  expiresAt: string;
  accountId: string | null;
  user: SessionUser;
}

export interface ServerSession extends PublicSession {
  accessToken: string;
  refreshToken: string | null;
}
