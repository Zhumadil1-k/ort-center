import { useState } from 'react'
import { qs } from '../api.js'
import { BarLineChart } from '../charts.jsx'
import { Card, Empty, fmtDate, fmtMoney, fmtMonth, fmtNum, Loader, POSITION, Stat, useApi } from '../ui.jsx'

const PERIODS = [
  ['Уч. год 2024/25', '2024-09-01', '2025-06-30'],
  ['Уч. год 2025/26', '2025-09-01', '2026-06-30'],
  ['2026 год', '2026-01-01', '2026-12-31'],
  ['Всё время', '2018-01-01', '2026-12-31'],
]

export default function Branches() {
  const branches = useApi('/branches')
  const [sel, setSel] = useState(1)
  const [period, setPeriod] = useState(1)
  const [view, setView] = useState('stats')
  const [, from, to] = PERIODS[period]
  const stats = useApi(`/branches/${sel}/stats` + qs({ from, to }))
  const org = useApi('/employees/org-chart')

  return <>
    <div className="page-head">
      <div><h1>Филиалы</h1><div className="page-sub">Статистика за период — функция fn_branch_stats(branch, from, to)</div></div>
      <div className="seg">
        <button className={view === 'stats' ? 'on' : ''} onClick={() => setView('stats')}>Статистика</button>
        <button className={view === 'org' ? 'on' : ''} onClick={() => setView('org')}>Структура сети</button>
      </div>
    </div>

    {view === 'org' ? <Card title="Иерархия сотрудников" sub="Рекурсивный CTE (WITH RECURSIVE) по employees.manager_id">
      <Loader state={org}>{(rows) => <div>{rows.map((r) => <div key={r.employeeId} className="tree-row" style={{ paddingLeft: (r.lvl - 1) * 26 }}>
        <span className="muted">{r.lvl > 1 ? '└' : '●'}</span>
        <b style={{ fontWeight: r.lvl < 3 ? 650 : 400 }}>{r.fullName}</b>
        <span className="badge plain">{POSITION[r.position]}</span>
        <span className="small muted">{r.branch}</span>
      </div>)}</div>}</Loader>
    </Card> : <>
      <Loader state={branches}>{(rows) => <div className="grid g-4">
        {rows.map((b) => <button key={b.branchId} className="card" onClick={() => setSel(b.branchId)}
          style={{ textAlign: 'left', cursor: 'pointer', font: 'inherit', color: 'inherit',
            outline: sel === b.branchId ? '2px solid var(--accent)' : 'none' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
            <h3>{b.name.replace('ОРТ-Центр ', '')}</h3>
            {!b.isActive && <span className="badge bad">закрыт</span>}
          </div>
          <div className="small muted" style={{ marginTop: 4 }}>{b.city} · {b.address}</div>
          <div className="small" style={{ marginTop: 10 }}>
            {fmtNum(b.activeStudents)} учеников · {b.activeGroups} групп · {b.classrooms} ауд. · {b.employees} сотр.
          </div>
        </button>)}
      </div>}</Loader>

      <div className="toolbar mt">
        <div className="seg">{PERIODS.map(([l], i) =>
          <button key={l} className={period === i ? 'on' : ''} onClick={() => setPeriod(i)}>{l}</button>)}</div>
      </div>

      <Loader state={stats}>{(s) => <>
        <div className="grid g-4">
          <Stat label={`Выручка · ${s.branch.replace('ОРТ-Центр ', '')}`} value={fmtMoney(s.revenue)} foot={`${fmtNum(s.paymentsCnt)} платежей`} />
          <Stat label="Новых записей" value={fmtNum(s.newEnrollments)} />
          <Stat label="Занятий проведено" value={fmtNum(s.lessons)} foot={`посещаемость ${s.attendancePct ?? '—'}%`} />
          <Stat label="Средний % на пробных ОРТ филиала" value={s.avgMockPct != null ? s.avgMockPct + '%' : '—'} />
        </div>
        <div className="grid g-2 mt">
          <Card title="Выручка по месяцам" sub="Итоговая таблица branch_monthly_stats (процедура sp_refresh_branch_stats)">
            {s.monthly.length === 0 ? <Empty>Нет итогов за период — пересчитайте на странице «Журнал аудита»</Empty> :
              <BarLineChart data={s.monthly} x="month" bar="revenue" xFmt={fmtMonth} labelFmt={fmtMonth}
                tipRows={[{ key: 'revenue', name: 'Выручка', fmt: fmtMoney }, { key: 'paymentsCount', name: 'Платежей' }, { key: 'newEnrollments', name: 'Новых записей' }]} />}
          </Card>
          <Card title="Сотрудники филиала">
            <div className="table-wrap" style={{ maxHeight: 300, overflowY: 'auto' }}><table>
              <thead><tr><th>ФИО</th><th>Должность</th><th>Предметы</th><th className="num">Рейтинг</th><th>С</th></tr></thead>
              <tbody>{s.staff.map((e) => <tr key={e.employeeId}>
                <td>{e.fullName}<div className="small muted">рук.: {e.manager ?? '—'}</div></td>
                <td>{POSITION[e.position]}</td>
                <td className="muted small">{e.subjects ?? '—'}</td>
                <td className="num">{e.rating ?? '—'}</td>
                <td className="small muted">{fmtDate(e.hireDate)}</td>
              </tr>)}</tbody>
            </table></div>
          </Card>
        </div>
      </>}</Loader>
    </>}
  </>
}
