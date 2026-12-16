import { createContext, useContext, useState } from 'react'

// Вошедший абитуриент хранится в localStorage (упрощённый вход по телефону, без пароля)
const KEY = 'ort-student'
const Ctx = createContext(null)

export function SessionProvider({ children }) {
  const [student, setStudent] = useState(() => {
    try { return JSON.parse(localStorage.getItem(KEY)) } catch { return null }
  })
  const login = (s) => { localStorage.setItem(KEY, JSON.stringify(s)); setStudent(s) }
  const logout = () => { localStorage.removeItem(KEY); setStudent(null) }
  return <Ctx.Provider value={{ student, login, logout }}>{children}</Ctx.Provider>
}

export const useSession = () => useContext(Ctx)
