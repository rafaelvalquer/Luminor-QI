import { createContext, useContext, useEffect, useState, ReactNode } from 'react'
import { login as apiLogin } from '@/services/api'

interface AuthState {
  user: {
    id: string
    username: string
    email: string
    role: string
    is_active: boolean
  } | null
  token: string | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthState | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthState['user']>(null)
  const [token, setToken] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const savedToken = localStorage.getItem('luminor_token')
    const savedUser = localStorage.getItem('luminor_user')
    if (savedToken && savedUser) {
      setToken(savedToken)
      try {
        setUser(JSON.parse(savedUser))
      } catch {
        setUser(null)
      }
    }
    setIsLoading(false)
  }, [])

  async function login(username: string, password: string) {
    const response = await apiLogin(username, password)
    setToken(response.access_token)
    setUser(response.user)
    localStorage.setItem('luminor_token', response.access_token)
    localStorage.setItem('luminor_user', JSON.stringify(response.user))
  }

  function logout() {
    setToken(null)
    setUser(null)
    localStorage.removeItem('luminor_token')
    localStorage.removeItem('luminor_user')
  }

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!token,
        isLoading,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
