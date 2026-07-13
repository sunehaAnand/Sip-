'use client'

import { Suspense } from 'react'
import { signIn } from 'next-auth/react'
import { useSearchParams } from 'next/navigation'

function LoginCard() {
  const searchParams = useSearchParams()
  const callbackUrl = searchParams.get('callbackUrl') ?? '/'
  const error = searchParams.get('error')

  return (
    <div className="w-full max-w-sm rounded-lg bg-white p-8 shadow-sm border border-slate-200 text-center">
      <h1 className="text-xl font-semibold text-slate-900">MediaMind</h1>
      <p className="mt-1 text-sm text-slate-500">Show Intelligence Platform</p>

      {error && (
        <p className="mt-4 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
          Sign-in failed. Please try again.
        </p>
      )}

      <button
        onClick={() => signIn('keycloak', { callbackUrl })}
        className="mt-6 w-full rounded-md bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
      >
        Sign in with Keycloak
      </button>
    </div>
  )
}

export default function LoginPage() {
  return (
    <div className="flex h-screen items-center justify-center bg-slate-100">
      <Suspense fallback={null}>
        <LoginCard />
      </Suspense>
    </div>
  )
}
