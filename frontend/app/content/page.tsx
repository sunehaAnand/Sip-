'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'

export default function ContentPage() {
  const router = useRouter()
  useEffect(() => { router.replace('/content/briefs') }, [router])
  return null
}
