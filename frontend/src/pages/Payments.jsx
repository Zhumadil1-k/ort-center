import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, qs } from '../api.js'
import { HBarChart } from '../charts.jsx'
import { Badge, Card, Empty, fmtDateTime, fmtMoney, fmtShortMoney, Loader, METHOD, Pager, useApi, useToast } from '../ui.jsx'

export default function Payments() {
  const [status, setStatus] = useState('')
  const [method, setMethod] = useState('')
  const [branchId, setBranchId] = useState('')
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [q, setQ] = useState('')
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(0)
  const lookups = useApi('/lookups')
  const methods = useApi('/payments/methods')
  const list = useApi('/payments' + qs({ status, method, branchId, from, to, q: query, page, size: 20 }))
  const toast = useToast()

  useEffect(() => {
    const t = setTimeout(() => { setQuery(q); setPage(0) }, 300)
    return () => clearTimeout(t)
  }, [q])

  const act = async (fn, text) => {
    try { await fn(); toast(text); list.reload(); methods.reload() } catch (e) { toast(e.message, 'error') }
  }
  const f = (setter) => (e) => { setter(e.target.value); setPage(0) }

  return <>
    <div className="page-head">
      <div><h1>Оплаты</h1><div className="page-sub">Основная операционная таблица payments · удалить проведённую оплату нельзя (триггер), только оформить возврат</div></div>
    </div>
    <div>
      <Card>
        <div className="toolbar">
          <input className="search" placeholder="Ученик или код группы" value={q} onChange={(e) => setQ(e.target.value)} />
          <select value={status} onChange={f(setStatus)} aria-label="Статус">
            <option value="">Все статусы</option><option value="paid">Оплачено</option>
            <option value="pending">Ожидает</option><option value="refunded">Возврат</option>
          </select>
          <select value={method} onChange={f(setMethod)} aria-label="Способ">
            <option value="">Все способы</option>
            {Object.entries(METHOD).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
          </select>
          <select value={branchId} onChange={f(setBranchId)} aria-label="Филиал">
            <option value="">Все филиалы</option>
            {lookups.data?.branches.map((b) => <option key={b.branchId} value={b.branchId}>{b.name}</option>)}
          </select>
          <input type="date" value={from} onChange={f(setFrom)} aria-label="С даты" />
          <input type="date" value={to} onChange={f(setTo)} aria-label="По дату" />
        </div>
        <Loader state={list}>{(d) => d.items.length === 0 ? <Empty>Оплат не найдено</Empty> : <>
          <div className="table-wrap"><table>
            <thead><tr><th>Дата</th><th>Ученик</th><th>Группа</th><th className="num">Сумма</th><th>Способ</th><th>Статус</th><th>Принял</th><th /></tr></thead>
            <tbody>{d.items.map((p) => <tr key={p.paymentId}>
              <td>{fmtDateTime(p.paidAt)}<div className="small muted">№ {p.paymentId}</div></td>
              <td><Link to={`/admin/students/${p.studentId}`}>{p.student}</Link></td>
              <td className="muted">{p.groupCode}<div className="small">{p.branch}</div></td>
              <td className="num"><b>{fmtMoney(p.amount)}</b></td>
              <td>{METHOD[p.method]}</td>
              <td><Badge value={p.status} />{p.note && <div className="small muted">{p.note}</div>}</td>
              <td className="muted small">{p.operator ?? '—'}</td>
              <td style={{ display: 'flex', gap: 6 }}>
                {p.status === 'pending' && <button className="btn sm" onClick={() => act(() => api.post(`/payments/${p.paymentId}/confirm`), 'Оплата подтверждена')}>подтвердить</button>}
                {p.status !== 'refunded' && <button className="btn sm danger" onClick={() => confirm('Оформить возврат?') && act(() => api.post(`/payments/${p.paymentId}/refund`), 'Возврат оформлен')}>возврат</button>}
                <button className="btn sm" title="Удаление проверяет триггер t_payment_bd"
                  onClick={() => confirm('Удалить запись об оплате?') && act(() => api.del(`/payments/${p.paymentId}`), 'Оплата удалена')}>удалить</button>
              </td>
            </tr>)}</tbody>
          </table></div>
          <Pager page={d.page} pages={Math.ceil(d.total / d.size)} total={d.total} onPage={setPage} />
        </>}</Loader>
      </Card>
      <Card className="mt" title="Способы оплаты" sub="Доля в выручке, SUM() OVER ()">
        <Loader state={methods}>{(d) => <>
          <div className="grid g-2">
            <HBarChart data={d.methods.map((m) => ({ ...m, name: METHOD[m.method] }))} y="name" value="amount" yWidth={90}
              xFmt={fmtShortMoney}
              tipRows={[{ key: 'amount', name: 'Сумма', fmt: fmtMoney }, { key: 'pct', name: 'Доля', fmt: (v) => v + '%' }, { key: 'cnt', name: 'Платежей' }]} />
            <table><thead><tr><th>Способ</th><th className="num">Доля</th><th className="num">Платежей</th><th className="num">Сумма</th></tr></thead>
              <tbody>{d.methods.map((m) => <tr key={m.method}>
                <td>{METHOD[m.method]}</td><td className="num">{m.pct}%</td><td className="num">{m.cnt}</td><td className="num">{fmtMoney(m.amount)}</td>
              </tr>)}</tbody></table>
          </div>
        </>}</Loader>
      </Card>
    </div>
  </>
}
