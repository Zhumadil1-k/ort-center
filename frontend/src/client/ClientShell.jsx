import { NavLink, Link, Route, Routes, useNavigate } from 'react-router-dom'
import { useTheme } from '../ui.jsx'
import { useSession } from './session.jsx'
import Catalog from './Catalog.jsx'
import Account from './Account.jsx'
import Cabinet from './Cabinet.jsx'

/** Сайт для абитуриентов (клиентский сценарий). */
export default function ClientShell() {
  const { theme, toggle } = useTheme()
  const { student, logout } = useSession()
  const navigate = useNavigate()
  return <div className="client">
    <header className="client-head">
      <div className="client-head-in">
        <Link to="/" className="brand client-brand">
          <div className="brand-logo">О</div>
          <div><div className="brand-title">ОРТ-Центр</div><div className="brand-sub">подготовка к ОРТ в 11 филиалах</div></div>
        </Link>
        <nav className="client-nav">
          <NavLink to="/" end>Курсы</NavLink>
          {student && <NavLink to="/cabinet">Личный кабинет</NavLink>}
        </nav>
        <div className="client-user">
          {student
            ? <><span className="muted">{student.shortName}</span>
                <button className="btn sm" onClick={() => { logout(); navigate('/') }}>Выйти</button></>
            : <Link className="btn sm primary" to="/account">Войти / Регистрация</Link>}
          <button className="btn sm" onClick={toggle} title="Сменить тему">{theme === 'dark' ? '☀' : '☾'}</button>
          <Link className="btn sm" to="/admin">Админ-панель →</Link>
        </div>
      </div>
    </header>
    <main className="client-main">
      <Routes>
        <Route path="/" element={<Catalog />} />
        <Route path="/account" element={<Account />} />
        <Route path="/cabinet" element={<Cabinet />} />
      </Routes>
    </main>
    <footer className="client-foot">ОРТ-Центр · Spring Boot · PostgreSQL · React — финальный проект ООП и проект по базам данных (вариант 30)</footer>
  </div>
}
