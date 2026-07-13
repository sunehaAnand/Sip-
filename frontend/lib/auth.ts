import type { NextAuthOptions } from 'next-auth'
import KeycloakProvider from 'next-auth/providers/keycloak'
import { decodeJwt } from 'jose'

const KEYCLOAK_ISSUER = process.env.KEYCLOAK_ISSUER ?? 'http://localhost:8080/realms/politikos'
const KEYCLOAK_CLIENT_ID = process.env.KEYCLOAK_CLIENT_ID ?? 'sip-frontend'

interface KeycloakAccessTokenClaims {
  realm_access?: { roles?: string[] }
}

async function refreshAccessToken(refreshToken: string) {
  const response = await fetch(`${KEYCLOAK_ISSUER}/protocol/openid-connect/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      grant_type: 'refresh_token',
      client_id: KEYCLOAK_CLIENT_ID,
      refresh_token: refreshToken,
    }),
  })

  if (!response.ok) {
    throw new Error(`Keycloak token refresh failed: ${response.status}`)
  }

  return (await response.json()) as {
    access_token: string
    refresh_token: string
    expires_in: number
  }
}

export const authOptions: NextAuthOptions = {
  providers: [
    KeycloakProvider({
      clientId: KEYCLOAK_CLIENT_ID,
      clientSecret: '',
      issuer: KEYCLOAK_ISSUER,
    }),
  ],
  session: { strategy: 'jwt' },
  pages: {
    signIn: '/login',
  },
  callbacks: {
    async jwt({ token, account }) {
      // Initial sign-in: `account` carries the tokens Keycloak just issued.
      if (account) {
        const claims = decodeJwt(account.access_token as string) as KeycloakAccessTokenClaims
        return {
          ...token,
          accessToken: account.access_token,
          refreshToken: account.refresh_token,
          expiresAt: (account.expires_at ?? 0) * 1000,
          roles: claims.realm_access?.roles ?? [],
        }
      }

      // Subsequent requests: reuse the access token until it's about to
      // expire, then refresh it via Keycloak so the session never needs a
      // full re-login mid-workday.
      if (Date.now() < (token.expiresAt as number) - 10_000) {
        return token
      }

      try {
        const refreshed = await refreshAccessToken(token.refreshToken as string)
        const claims = decodeJwt(refreshed.access_token) as KeycloakAccessTokenClaims
        return {
          ...token,
          accessToken: refreshed.access_token,
          refreshToken: refreshed.refresh_token,
          expiresAt: Date.now() + refreshed.expires_in * 1000,
          roles: claims.realm_access?.roles ?? [],
        }
      } catch {
        return { ...token, error: 'RefreshAccessTokenError' as const }
      }
    },
    async session({ session, token }) {
      session.accessToken = token.accessToken as string
      session.roles = (token.roles as string[]) ?? []
      session.error = token.error as string | undefined
      return session
    },
  },
}
