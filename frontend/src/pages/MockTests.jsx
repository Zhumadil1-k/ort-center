import { useState } from 'react'
import { Link } from 'react-router-dom'
import { HBarChart } from '../charts.jsx'
import { BarCell, Card, fmtDate, fmtMoney, Loader, useApi } from '../ui.jsx'

export default function MockTests() {
  const tests = useApi('/mock-tests')
  const [sel, setSel] = useState(null)
  const current = sel ?? tests.data?.[0]?.testId
  const detail = useApi(current ? `/mock-tests/${current}` : null)

  return <>
    <div className="page-head">
      <div><h1>Пробные ОРТ</h1><div className="page-sub">Результаты пробных тестирований · рейтинг участников (RANK)</div></div>
    </div>
    <div className="grid g-21" style={{ gridTemplateColumns: 'minmax(0,1fr) minmax(0,1.6fr)' }}>
      <Card title="Тестирования">
        <Loader state={tests}>{(rows) => <div className="table-wrap" style={{ maxHeight: 640, overflowY: 'auto' }}><table>
          <thead><tr><th>Дата</th><th>Тест</th><th className="num">Участн.</th><th>Средний %</th></tr></thead>
          <tbody>{rows.map((t) => <tr key={t.testId} className="clickable" onClick={() => setSel(t.testId)}
            style={t.testId === current ? { background: 'var(--accent-soft)' } : undefined}>
            <td>{fmtDate(t.testDate)}</td>
            <td className="wrap">{t.testType === 'main' ? 'Основной' : 'Предметный'}<div className="small muted">{t.branch ?? 'вся сеть'}</div></td>
            <td className="num">{t.participants}</td>
            <td><BarCell value={t.avgPct} /></td>
          </tr>)}</tbody>
        </table></div>}</Loader>
      </Card>
      <Loader state={detail}>{(d) => <Card title={d.title} sub={`${fmtDate(d.testDate)} · взнос ${fmtMoney(d.fee)}`}>
        <h3>Средний балл по предметам, % от максимума</h3>
        <HBarChart data={d.bySubject.map((s) => ({ ...s, pct: Math.round((1000 * s.avgScore) / s.maxScore) / 10 }))}
          y="name" value="pct" xFmt={(v) => v + '%'} yWidth={230}
          tipRows={[{ key: 'pct', name: 'Средний %', fmt: (v) => v + '%' },
            { key: 'avgScore', name: 'Средний балл', fmt: (v, p) => `${v} из ${p.maxScore}` },
            { key: 'cnt', name: 'Работ' }]} />
        <h3 className="mt">Рейтинг участников</h3>
        <div className="table-wrap" style={{ maxHeight: 420, overflowY: 'auto' }}><table>
          <thead><tr><th className="num">Место</th><th>Ученик</th><th>Результат</th><th className="num">Баллы</th><th>По предметам</th></tr></thead>
          <tbody>{d.ranking.map((r) => <tr key={r.studentId}>
            <td className="num"><b>{r.place}</b></td>
            <td><Link to={`/admin/students/${r.studentId}`}>{r.fullName}</Link></td>
            <td><BarCell value={r.pct} /></td>
            <td className="num">{r.total} / {r.maxTotal}</td>
            <td className="small muted">{r.details}</td>
          </tr>)}</tbody>
        </table></div>
      </Card>}</Loader>
    </div>
  </>
}
