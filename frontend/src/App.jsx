import { Link, NavLink, Route, Routes } from 'react-router-dom'
import { ThemeProvider, ToastProvider, useTheme } from './ui.jsx'
import { SessionProvider } from './client/session.jsx'
import ClientShell from './client/ClientShell.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Students from './pages/Students.jsx'
import StudentDetail from './pages/StudentDetail.jsx'
import Courses from './pages/Courses.jsx'
import Groups from './pages/Groups.jsx'
import GroupDetail from './pages/GroupDetail.jsx'
import Payments from './pages/Payments.jsx'
import Branches from './pages/Branches.jsx'
import MockTests from './pages/MockTests.jsx'
import Audit from './pages/Audit.jsx'

// Админ-панель (Management flow) живёт под #/admin, клиентский сайт (Customer flow) — под #/
const NAV = [
  ['/admin', '◧', 'Обзор'],
  ['/admin/students', '☺', 'Абитуриенты'],
  ['/admin/courses', '▤', 'Курсы'],
  ['/admin/groups', '▦', 'Группы'],
  ['/admin/payments', '₪', 'Оплаты'],
  ['/admin/tests', '✎', 'Пробные ОРТ'],
  ['/admin/branches', '⌂', 'Филиалы'],
  ['/admin/audit', '☰', 'Журнал аудита'],
]

function AdminShell() {
  const { theme, toggle } = useTheme()
  return <div className="layout">
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-logo">О</div>
        <div><div className="brand-title">ОРТ-Центр</div><div className="brand-sub">админ-панель</div></div>
      </div>
      {NAV.map(([to, icon, label]) =>
        <NavLink key={to} to={to} end={to === '/admin'} className="nav-link">
          <span className="nav-icon" aria-hidden>{icon}</span>{label}
        </NavLink>)}
      <div className="sidebar-foot">
        <button className="theme-btn" onClick={toggle}>{theme === 'dark' ? '☀ Светлая тема' : '☾ Тёмная тема'}</button>
        <Link className="admin-back" to="/">← Сайт для абитуриентов</Link>
        PostgreSQL · Spring Boot · React<br />Вариант 30 — образовательные центры
      </div>
    </aside>
    <main className="main">
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/students" element={<Students />} />
        <Route path="/students/:id" element={<StudentDetail />} />
        <Route path="/courses" element={<Courses />} />
        <Route path="/groups" element={<Groups />} />
        <Route path="/groups/:id" element={<GroupDetail />} />
        <Route path="/payments" element={<Payments />} />
        <Route path="/tests" element={<MockTests />} />
        <Route path="/branches" element={<Branches />} />
        <Route path="/audit" element={<Audit />} />
      </Routes>
    </main>
  </div>
}

export default function App() {
  return <ThemeProvider><ToastProvider><SessionProvider>
    <Routes>
      <Route path="/admin/*" element={<AdminShell />} />
      <Route path="/*" element={<ClientShell />} />
    </Routes>
  </SessionProvider></ToastProvider></ThemeProvider>
}
