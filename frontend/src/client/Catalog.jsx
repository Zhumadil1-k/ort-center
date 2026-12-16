import { useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api.js'
import { Badge, Empty, Loader, fmtDate, fmtMoney, useApi, useToast } from '../ui.jsx'
import { useSession } from './session.jsx'

/** Каталог курсов: предметы ОРТ, курсы и группы с персональной скидкой. */
export default function Catalog() {
  const { student } = useSession()
  const state = useApi('/client/catalog' + (student ? `?studentId=${student.id}` : ''), [student?.id])
  const [subject, setSubject] = useState('')
  const [onlyFree, setOnlyFree] = useState(true)
  const [busy, setBusy] = useState(null)
  const toast = useToast()
  const navigate = useNavigate()

  const enroll = async (g) => {
    if (!student) { navigate('/account'); return }
    setBusy(g.groupId)
    try {
      await api.post(`/client/students/${student.id}/enrollments`, { groupId: g.groupId })
      toast(`Вы записаны в группу ${g.code}`)
      navigate('/cabinet')
    } catch (e) {
      toast(e.message, 'error')
    } finally {
      setBusy(null)
    }
  }

  return <>
    <section className="hero">
      <div>
        <h1>Подготовка к ОРТ, которая доводит до гранта</h1>
        <p>Основной тест и предметные тесты · опытные преподаватели · пробные ОРТ каждый месяц.
          Выберите курс, запишитесь в группу и оплачивайте онлайн из личного кабинета.</p>
        {!student && <Link className="btn primary" to="/account">Зарегистрироваться</Link>}
        {student && <Link className="btn primary" to="/cabinet">Мой кабинет</Link>}
      </div>
      <ul className="hero-points">
        <li><b>−10%</b> при записи за 14+ дней до старта</li>
        <li><b>−15%</b> если уже окончили курс у нас</li>
        <li><b>−5%</b> ученикам 11 класса</li>
        <li className="muted small">Скидки не суммируются — применяется лучшая</li>
      </ul>
    </section>

    <Loader state={state}>{(courses) => <CatalogList courses={courses} subject={subject} setSubject={setSubject}
      onlyFree={onlyFree} setOnlyFree={setOnlyFree} enroll={enroll} busy={busy} student={student} />}</Loader>
  </>
}

function CatalogList({ courses, subject, setSubject, onlyFree, setOnlyFree, enroll, busy, student }) {
  const subjects = useMemo(() => [...new Map(courses.map((c) => [c.subjectCode, c.subject])).entries()], [courses])
  const shown = courses
    .filter((c) => !subject || c.subjectCode === subject)
    .map((c) => ({ ...c, groups: c.groups.filter((g) => !onlyFree || g.freeSeats > 0) }))
    .filter((c) => !onlyFree || c.groups.length > 0)
    .sort((a, b) => (b.groups.length > 0) - (a.groups.length > 0))
  return <>
    <div className="catalog-filter">
      <div className="chips">
        <button className={subject === '' ? 'on' : ''} onClick={() => setSubject('')}>Все предметы</button>
        {subjects.map(([code, name]) => <button key={code} className={subject === code ? 'on' : ''} onClick={() => setSubject(code)}>{name}</button>)}
      </div>
      <label className="check"><input type="checkbox" checked={onlyFree} onChange={(e) => setOnlyFree(e.target.checked)} /> только курсы с открытым набором</label>
    </div>
    <div className="course-grid">
      {shown.map((c) => <article key={c.courseId} className="card course">
        <div className="course-top">
          <span className="badge info">{c.subject}</span>
          <span className={'badge ' + (c.level === 'premium' ? 'warn' : c.level === 'intensive' ? 'good' : '')}>{c.levelTitle}</span>
        </div>
        <h3>{c.title}</h3>
        <div className="course-price">{fmtMoney(c.price)} <span className="muted small">· {c.durationWeeks} нед. · {fmtMoney(c.pricePerWeek)}/нед.</span></div>
        {c.groups.length === 0 ? <Empty>Сейчас нет групп с набором</Empty> :
          <div className="group-list">{c.groups.map((g) => <div key={g.groupId} className="group-row">
            <div>
              <div><b>{g.code}</b> · {g.branch}</div>
              <div className="small muted">{fmtDate(g.startDate)} – {fmtDate(g.endDate)} · {g.teacher || 'преподаватель уточняется'}</div>
              <div className="small">{g.statusTitle} · свободно {g.freeSeats} из {g.maxStudents}</div>
              {student && g.discountPct > 0 && <div className="small discount">−{g.discountPct}% · {g.discountTitle}</div>}
            </div>
            <div className="group-act">
              {student && g.discountPct > 0 && <div className="old-price">{fmtMoney(c.price)}</div>}
              <div className="price-you">{fmtMoney(g.priceForYou)}</div>
              <button className="btn sm primary" disabled={g.freeSeats === 0 || busy === g.groupId} onClick={() => enroll(g)}>
                {g.freeSeats === 0 ? 'Мест нет' : busy === g.groupId ? '…' : 'Записаться'}</button>
            </div>
          </div>)}</div>}
      </article>)}
    </div>
    {shown.length === 0 && <Empty>Курсы не найдены</Empty>}
  </>
}
