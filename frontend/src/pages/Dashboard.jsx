import { Link } from 'react-router-dom'
import { BarLineChart, HBarChart } from '../charts.jsx'
import { BarCell, Card, fmtMoney, fmtMonth, fmtNum, Loader, Stat, useApi } from '../ui.jsx'

export default function Dashboard() {
  const summary = useApi('/dashboard/summary')
  const revenue = useApi('/dashboard/revenue')
  const subjects = useApi('/dashboard/subjects')
  const branches = useApi('/dashboard/branches')
  const top = useApi('/dashboard/top-students?limit=8')
  const dist = useApi('/dashboard/ort-distribution')

  return <>
    <div className="page-head">
      <div>
        <h1>Обзор сети</h1>
        <div className="page-sub">Подготовка к Общереспубликанскому тестированию — все филиалы</div>
      </div>
    </div>

    <Loader state={summary}>{(s) => <div className="grid g-4">
      <Stat label="Абитуриентов в базе" value={fmtNum(s.students)} foot={`${fmtNum(s.activeStudents)} учатся сейчас`} />
      <Stat label="Выручка за год" value={fmtMoney(s.revenueYear)} foot={`всего ${fmtMoney(s.revenueTotal)}`} />
      <Stat label="Средний балл ОРТ" value={s.avgOrt ?? '—'} foot={`${fmtNum(s.grants)} получили грант`} />
      <Stat label="Активные группы" value={fmtNum(s.activeGroups)}
        foot={`${s.plannedGroups} в наборе · посещаемость ${s.attendance90d ?? '—'}% за 90 дней`} />
    </div>}</Loader>

    <div className="grid g-21 mt">
      <Card title="Выручка по месяцам" sub="Проведённые оплаты; линия — скользящее среднее за 3 месяца">
        <Loader state={revenue}>{(rows) => <BarLineChart
          data={rows} x="month" bar="revenue" line="movingAvg" barName="Выручка за месяц" lineName="Среднее за 3 мес."
          xFmt={fmtMonth} labelFmt={(l) => fmtMonth(l)}
          tipRows={[
            { key: 'revenue', name: 'Выручка', fmt: fmtMoney },
            { key: 'movingAvg', name: 'Среднее 3 мес.', fmt: fmtMoney },
            { key: 'growthPct', name: 'К прошлому месяцу', fmt: (v) => (v == null ? '—' : (v > 0 ? '+' : '') + v + '%') },
            { key: 'runningTotal', name: 'Накопительно', fmt: fmtMoney },
          ]} />}</Loader>
      </Card>
      <Card title="Баллы ОРТ выпускников" sub="Число учеников по диапазону баллов (из 245)">
        <Loader state={dist}>{(rows) => <BarLineChart
          data={rows.map((r) => ({ ...r, range: `${r.fromScore}–${r.toScore}` }))} x="range" bar="students"
          yFmt={(v) => v} tipRows={[{ key: 'students', name: 'Учеников' }]} />}</Loader>
      </Card>
    </div>

    <div className="grid g-2 mt">
      <Card title="Записи по предметам" sub="Представление v_subject_stats">
        <Loader state={subjects}>{(rows) => <HBarChart
          data={rows} y="subject" value="enrollments"
          tipRows={[
            { key: 'enrollments', name: 'Записей' },
            { key: 'groups', name: 'Групп' },
            { key: 'avgCoursePrice', name: 'Средняя цена курса', fmt: fmtMoney },
            { key: 'avgMockPct', name: 'Средний % на пробных', fmt: (v) => (v ?? '—') + '%' },
          ]} />}</Loader>
      </Card>
      <Card title="Лучшие результаты ОРТ" right={<Link to="/admin/students?sort=ort">все →</Link>}>
        <Loader state={top}>{(rows) => <div className="table-wrap"><table>
          <thead><tr><th>#</th><th>Ученик</th><th>Школа</th><th className="num">Балл</th><th>Грант</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r.studentId}>
            <td>{r.place}</td>
            <td><Link to={`/admin/students/${r.studentId}`}>{r.fullName}</Link></td>
            <td className="muted">{r.school}</td>
            <td className="num"><b>{r.mainScore}</b></td>
            <td>{r.grantReceived ? <span className="badge good">да</span> : <span className="muted">—</span>}</td>
          </tr>)}</tbody>
        </table></div>}</Loader>
      </Card>
    </div>

    <Card className="mt" title="Рейтинг филиалов"
      sub="Отчёт Q60: CTE + JOIN + агрегаты + оконные функции RANK() и доля выручки">
      <Loader state={branches}>{(rows) => <div className="table-wrap"><table>
        <thead><tr>
          <th>Филиал</th><th>Город</th><th className="num">Учеников</th><th className="num">Выручка</th>
          <th>Доля выручки</th><th className="num">На ученика</th><th className="num">Ср. ОРТ</th>
          <th className="num">Гранты</th><th>Посещаемость</th><th className="num">Место по выручке</th><th className="num">Место по качеству</th>
        </tr></thead>
        <tbody>{rows.map((r) => <tr key={r.branchId}>
          <td>{r.branch} {!r.isActive && <span className="badge bad">закрыт</span>}</td>
          <td className="muted">{r.city}</td>
          <td className="num">{fmtNum(r.students)}</td>
          <td className="num">{fmtMoney(r.revenue)}</td>
          <td><BarCell value={r.sharePct} max={Math.max(...rows.map((x) => x.sharePct || 0))} /></td>
          <td className="num">{fmtMoney(r.revenuePerStudent)}</td>
          <td className="num">{r.avgOrt ?? '—'}</td>
          <td className="num">{fmtNum(r.grants)}</td>
          <td><BarCell value={r.attendance} /></td>
          <td className="num">{r.revenueRank}</td>
          <td className="num">{r.qualityRank}</td>
        </tr>)}</tbody>
      </table></div>}</Loader>
    </Card>
  </>
}
