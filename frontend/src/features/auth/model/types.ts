export type OAuthProvider = 'google' | 'github'

export interface AuthUser {
  id: string
  name: string
  email: string
}
