import { DefaultSession, DefaultUser } from 'next-auth';
import { JWT, DefaultJWT } from 'next-auth/jwt';

declare module 'next-auth' {
  interface Session extends DefaultSession {
    user: {
      id: string;
      email: string;
      name: string;
      role: 'user' | 'admin' | 'institution';
      organization?: string;
      avatar_url?: string;
    } & DefaultSession['user'];
    accessToken?: string;
  }

  interface User extends DefaultUser {
    id: string;
    role: 'user' | 'admin' | 'institution';
    organization?: string;
    access_token?: string;
    avatar_url?: string;
  }
}

declare module 'next-auth/jwt' {
  interface JWT extends DefaultJWT {
    id: string;
    role: 'user' | 'admin' | 'institution';
    organization?: string;
    accessToken?: string;
    avatar_url?: string;
  }
}
