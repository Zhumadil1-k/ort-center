# Проверка API (PowerShell)

Сначала запустите `DemoApp` в IntelliJ. Сервер: http://localhost:8080

> В Windows PowerShell 5.1 кириллицу в теле запроса передавайте через
> `[Text.Encoding]::UTF8.GetBytes(...)`, как в примерах ниже.

## Чтение

```powershell
# 1. Показатели сети
Invoke-RestMethod http://localhost:8080/api/dashboard/summary

# 2. Поиск учеников (страница 0, по 5 записей)
Invoke-RestMethod "http://localhost:8080/api/students?q=$([uri]::EscapeDataString('асан'))&size=5"

# 3. Карточка ученика: курсы, оплаты, пробные тесты, баланс (функция fn_student_balance)
Invoke-RestMethod http://localhost:8080/api/students/66

# 4. Группы в наборе и проверка правила записи (функция fn_check_enrollment)
Invoke-RestMethod "http://localhost:8080/api/groups?status=planned"
Invoke-RestMethod "http://localhost:8080/api/groups/92/check?studentId=5"

# 5. Статистика филиала за период (функция fn_branch_stats)
Invoke-RestMethod "http://localhost:8080/api/branches/1/stats?from=2025-09-01&to=2025-12-31"

# 6. Иерархия сотрудников (рекурсивный CTE) и журнал аудита
Invoke-RestMethod http://localhost:8080/api/employees/org-chart
Invoke-RestMethod "http://localhost:8080/api/audit?limit=5"
```

## Изменение данных

```powershell
# 7. Новый абитуриент (201)
$body = '{"cityId":1,"fullName":"Тестов Бакыт","birthDate":"2009-04-01","gender":"M","phone":"+996 000 111 222","school":"СШ №5","grade":11,"targetScore":200}'
$s = Invoke-RestMethod http://localhost:8080/api/students -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))
$s.studentId

# 8. Запись на курс + первая оплата (процедура sp_enroll_student)
$enr = Invoke-RestMethod http://localhost:8080/api/enrollments -Method Post -ContentType "application/json" -Body "{`"studentId`":$($s.studentId),`"groupId`":92,`"discountPct`":10,`"firstPayment`":3000,`"method`":`"mbank`"}"
$enr

# 9. Ещё одна оплата и её возврат
$p = Invoke-RestMethod http://localhost:8080/api/payments -Method Post -ContentType "application/json" -Body "{`"enrollmentId`":$($enr.enrollmentId),`"amount`":2500,`"method`":`"cash`"}"
Invoke-RestMethod "http://localhost:8080/api/payments/$($p.paymentId)/refund" -Method Post

# 10. Пересчёт итогов филиалов (процедура sp_refresh_branch_stats)
Invoke-RestMethod http://localhost:8080/api/reports/refresh-stats -Method Post
```

## Ожидаемые ошибки

```powershell
# 400 — валидация (пустые поля, класс 9)
Invoke-RestMethod http://localhost:8080/api/students -Method Post -ContentType "application/json" -Body '{"fullName":"","grade":9}'

# 409 — дубликат телефона (UNIQUE)
Invoke-RestMethod http://localhost:8080/api/students -Method Post -ContentType "application/json; charset=utf-8" -Body ([Text.Encoding]::UTF8.GetBytes($body))

# 400 — повторная запись в ту же группу (fn_check_enrollment внутри процедуры)
Invoke-RestMethod http://localhost:8080/api/enrollments -Method Post -ContentType "application/json" -Body "{`"studentId`":$($s.studentId),`"groupId`":92,`"discountPct`":0,`"firstPayment`":0,`"method`":`"cash`"}"

# 400 — удалить проведённую оплату нельзя (триггер t_payment_bd)
Invoke-RestMethod http://localhost:8080/api/payments/1 -Method Delete

# 400 — удалить ученика с оплатами нельзя (триггер t_student_bd)
Invoke-RestMethod "http://localhost:8080/api/students/$($s.studentId)" -Method Delete

# 404 — нет такого ученика
Invoke-RestMethod http://localhost:8080/api/students/99999
```

Чтобы увидеть текст ошибки от сервера (в Windows PowerShell 5.1):

```powershell
try { Invoke-RestMethod http://localhost:8080/api/payments/1 -Method Delete } catch {
  $r = $_.Exception.Response
  "{0}: {1}" -f [int]$r.StatusCode, (New-Object IO.StreamReader($r.GetResponseStream(), [Text.Encoding]::UTF8)).ReadToEnd()
}
# 400: {"status":400,"error":"Оплату 1 удалить нельзя: проведённые оплаты только возвращаются (refunded)"}
```
