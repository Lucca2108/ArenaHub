import { RequireAthlete } from '@/components/layout/RequireAthlete'

export default function AthleteLayout({ children }: { children: React.ReactNode }) {
  return <RequireAthlete>{children}</RequireAthlete>
}
