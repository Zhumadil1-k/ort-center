import { useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { api } from '../api.js'
import { Badge, Card, Empty, Loader, Modal, Stat, fmtDate, fmtDateTime, fmtMoney, useApi, useToast } from '../ui.jsx'
import { useSession } from './session.jsx'

/** Личный кабинет: профиль, мои курсы с оплатами, пробные тесты. */
export default function Cabinet() {
  const { student } = useSession()
  const [reload, setReload] = useState(0)
  const state = useApi(student ? `/client/students/${student.id}/cabinet` : null, [student?.id, reload])
  if (!student) return <Navigate to="/account" />
  return <Loader state={state}>{(d) => <CabinetView d={d} refresh={() => setReload((x) => x + 1)} />}</Loader>
}

function CabinetView({ d, refresh }) {
  const [paying, setPaying] = useState(null)
  const toast = useToast()
  const s = d.student
  const active = d.enrollments.filter((e) => e.status === 'active')

  const cancel = async (e) => {
    if (!confirm(`Отменить запись в группу ${e.groupCode}?`)) return
    try { await api.post(`/client/students/${s.id}/enrollments/${e.id}/cancel`); toast('Запись отменена'); refresh() }
    catch (ex) { toast(ex.message, 'error') }
  }

  return <>
    <div className="page-head">
      <h1>{s.fullName}</h1>
      <div className="page-sub">{s.role} · {s.grade === 12 ? 'выпускник' : s.grade + ' класс'} · {s.school} · {s.city || '—'} · {s.phone}</div>
    </div>
    <div className="grid g-4">
      <Stat label="Активных курсов" value={active.length} foot={`всего записей: ${d.enrollments.length}`} />
      <Stat label="К оплате" value={fmtMoney(d.totalDebt)} foot="без учёта ожидающих подтверждения" />
      <Stat label="Цель ОРТ" value={s.targetScore} foot="баллов из 245" />
      <Stat label="Лучший пробный тест" value={d.bestMockScore ?? '—'} foot={`пробных тестов: ${d.mockTests.length}`} />
    </div>

    <Card title="Мои курсы" className="mt" right={<Link className="btn sm" to="/">+ Записаться на курс</Link>}>
      {d.enrollments.length === 0 ? <Empty>Вы ещё не записаны ни на один курс. <Link to="/">Выбрать курс →</Link></Empty> :
        <div className="enr-list">{d.enrollments.map((e) => <div key={e.id} className="enr">
          <div className="enr-main">
            <div className="enr-title"><b>{e.course}</b> <Badge value={e.status} label={e.statusTitle} /></div>
            <div className="small muted">Группа {e.groupCode} · {e.branch} · {fmtDate(e.startDate)} – {fmtDate(e.endDate)} · {e.teacher || '—'} · {e.groupStatusTitle}</div>
            <Progress paid={e.paid} pending={e.pending} total={e.finalPrice} />
            <div className="small">Цена {fmtMoney(e.finalPrice)}{e.discountPct > 0 && ` (скидка ${e.discountPct}%)`} · оплачено {fmtMoney(e.paid)}
              {Number(e.pending) > 0 && <> · ожидает {fmtMoney(e.pending)}</>} · <b>остаток {fmtMoney(e.debt)}</b></div>
            {e.payments.length > 0 && <details className="small"><summary>История оплат ({e.payments.length})</summary>
              <table><tbody>{e.payments.map((p) => <tr key={p.id}>
                <td>{fmtDateTime(p.paidAt)}</td><td>{fmtMoney(p.amount)}</td><td>{p.methodTitle}</td><td><Badge value={p.status} label={p.statusTitle} /></td>
              </tr>)}</tbody></table></details>}
          </div>
          {e.status === 'active' && <div className="enr-act">
            {!e.fullyPaid && <button className="btn sm primary" onClick={() => setPaying(e)}>Оплатить</button>}
            <button className="btn sm danger" onClick={() => cancel(e)}>Отменить</button>
          </div>}
        </div>)}</div>}
    </Card>

    <Card title="Пробные ОРТ" sub="Результаты пробных тестирований в наших филиалах" className="mt">
      {d.mockTests.length === 0 ? <Empty>Пока нет результатов</Empty> :
        <div className="table-wrap"><table><thead><tr><th>Дата</th><th>Тест</th><th>Баллы</th><th>%</th><th>По предметам</th></tr></thead>
          <tbody>{d.mockTests.map((t) => <tr key={t.testId}>
            <td>{fmtDate(t.testDate)}</td><td>{t.title}</td><td><b>{t.score}</b> / {t.maxScore}</td>
            <td>{Math.round(100 * t.score / t.maxScore)}%</td><td className="small muted">{t.details}</td>
          </tr>)}</tbody></table></div>}
    </Card>

    {paying && <PayModal student={s} e={paying} onClose={() => setPaying(null)} onDone={() => { setPaying(null); refresh() }} />}
  </>
}

function Progress({ paid, pending, total }) {
  const t = Number(total) || 1
  const p = Math.min(100, (100 * Number(paid)) / t)
  const w = Math.min(100 - p, (100 * Number(pending)) / t)
  return <div className="progress"><div className="progress-paid" style={{ width: p + '%' }} /><div className="progress-pending" style={{ width: w + '%' }} /></div>
}

function PayModal({ student, e, onClose, onDone }) {
  const max = Math.max(0, Number(e.debt) - Number(e.pending))
  const [amount, setAmount] = useState(max)
  const [method, setMethod] = useState('mbank')
  const [err, setErr] = useState(null)
  const toast = useToast()
  const submit = async (ev) => {
    ev.preventDefault()
    setErr(null)
    try {
      await api.post(`/client/students/${student.id}/enrollments/${e.id}/payments`, { amount: Number(amount), method })
      toast('Оплата отправлена — администратор подтвердит её')
      onDone()
    } catch (ex) { setErr(ex) }
  }
  return <Modal title={`Оплата: ${e.course}`} sub={`Можно оплатить до ${fmtMoney(max)}`} onClose={onClose}>
    {err && <div className="alert">{err.message}</div>}
    <form className="form" onSubmit={submit}>
      <label>Сумма, сом<input type="number" min={1} step="0.01" value={amount} onChange={(x) => setAmount(x.target.value)} required />
        {err?.fields?.amount && <span className="field-error">{err.fields.amount}</span>}</label>
      <label>Способ<select value={method} onChange={(x) => setMethod(x.target.value)}>
        <option value="mbank">MBank</option><option value="card">Банковская карта</option><option value="transfer">Перевод</option></select></label>
      <div className="form-actions full">
        <button type="button" className="btn" onClick={onClose}>Отмена</button>
        <button className="btn primary">Оплатить</button>
      </div>
    </form>
  </Modal>
}
