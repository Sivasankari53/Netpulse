import { createContext, useContext, useState, type Dispatch, type ReactNode, type SetStateAction } from 'react'
import { api, type UserProfile } from './api'

type Session = { token: string; profile: UserProfile }
type AuthContextValue = {
  session: Session | null
  setSession: Dispatch<SetStateAction<Session | null>>
  signIn: (username: string, password: string) => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)

  async function signIn(username: string, password: string) {
    const result = await api<{ access_token: string }>('/auth/login', undefined, {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    })
    const profile = await api<UserProfile>('/auth/me', result.access_token)
    setSession({ token: result.access_token, profile })
  }

  return <AuthContext.Provider value={{ session, setSession, signIn }}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}
