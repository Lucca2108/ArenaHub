import { RequireAthlete } from '@/components/layout/RequireAthlete'
import { PublicHeader } from '@/components/layout/PublicHeader'

export default function AthleteLayout({ children }: { children: React.ReactNode }) {
  return <><PublicHeader /><RequireAthlete>{children}</RequireAthlete></>
}
