# =====================================================================
# backup_restore.ps1 — резервное копирование и восстановление ort_center
# Запуск:  powershell -ExecutionPolicy Bypass -File backup_restore.ps1 [-Port 5432] [-Password postgres]
# Шаги:
#   1) pg_dump: plain SQL (database_backup.sql) + custom-формат (database_backup.dump)
#   2) восстановление в отдельную тестовую БД ort_center_restore
#   3) моделирование потери данных (удаляются оплаты и посещаемость)
#   4) восстановление только потерянных таблиц из дампа (pg_restore --data-only)
#   5) проверка: количество записей, ограничения, внешние ключи, триггеры
# =====================================================================
param(
    [string]$PgBin    = "C:\Program Files\PostgreSQL\18\bin",
    [string]$DbHost   = "localhost",
    [int]   $Port     = 5432,
    [string]$User     = "postgres",
    [string]$Password = "postgres"
)
$ErrorActionPreference = "Stop"
$env:PGPASSWORD = $Password
$env:PGCLIENTENCODING = "UTF8"
$dir  = $PSScriptRoot
$log  = Join-Path $dir "backup_restore.log"
$psql = Join-Path $PgBin "psql.exe"
$conn = @("-h", $DbHost, "-p", $Port, "-U", $User)

function Write-Log($msg) {
    $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $msg
    Write-Host $line
    Add-Content -Path $log -Value $line -Encoding UTF8
}
function Invoke-Sql($db, $sql) {
    & $psql @conn -d $db -v ON_ERROR_STOP=1 -At -c $sql
    if ($LASTEXITCODE -ne 0) { throw "psql failed: $sql" }
}
$countSql = @"
SELECT string_agg(t || '=' || n, ', ' ORDER BY t) FROM (
  SELECT 'students' t, COUNT(*) n FROM students UNION ALL
  SELECT 'enrollments', COUNT(*) FROM enrollments UNION ALL
  SELECT 'payments', COUNT(*) FROM payments UNION ALL
  SELECT 'attendance', COUNT(*) FROM attendance UNION ALL
  SELECT 'test_results', COUNT(*) FROM test_results) x;
"@
$structSql = @"
SELECT 'tables=' || (SELECT COUNT(*) FROM pg_tables WHERE schemaname='public')
    || ', constraints=' || (SELECT COUNT(*) FROM pg_constraint c JOIN pg_namespace n ON n.oid=c.connamespace WHERE n.nspname='public')
    || ', fk=' || (SELECT COUNT(*) FROM pg_constraint c JOIN pg_namespace n ON n.oid=c.connamespace WHERE n.nspname='public' AND contype='f')
    || ', triggers=' || (SELECT COUNT(*) FROM pg_trigger WHERE NOT tgisinternal)
    || ', views=' || (SELECT COUNT(*) FROM pg_views WHERE schemaname='public');
"@

Remove-Item $log -ErrorAction SilentlyContinue
Write-Log "=== Резервное копирование ort_center ==="
$orig = Invoke-Sql "ort_center" $countSql
$origStruct = Invoke-Sql "ort_center" $structSql
Write-Log "Исходная БД: $orig"
Write-Log "Исходная структура: $origStruct"

# 1) резервная копия
& (Join-Path $PgBin "pg_dump.exe") @conn -d ort_center -F p --no-owner -f (Join-Path $dir "database_backup.sql")
& (Join-Path $PgBin "pg_dump.exe") @conn -d ort_center -F c -f (Join-Path $dir "database_backup.dump")
if ($LASTEXITCODE -ne 0) { throw "pg_dump failed" }
$size = [math]::Round((Get-Item (Join-Path $dir "database_backup.dump")).Length / 1KB)
Write-Log "Тест 19: резервная копия создана (database_backup.sql, database_backup.dump = $size KB)"

# 2) восстановление в отдельную тестовую БД
Invoke-Sql "postgres" "DROP DATABASE IF EXISTS ort_center_restore;" | Out-Null
Invoke-Sql "postgres" "CREATE DATABASE ort_center_restore TEMPLATE template0 ENCODING 'UTF8';" | Out-Null
& (Join-Path $PgBin "pg_restore.exe") @conn -d ort_center_restore --no-owner --no-privileges (Join-Path $dir "database_backup.dump")
Write-Log "Копия развёрнута в ort_center_restore: $(Invoke-Sql 'ort_center_restore' $countSql)"

# 3) моделирование потери части данных
Invoke-Sql "ort_center_restore" @"
ALTER TABLE payments DISABLE TRIGGER USER;
DELETE FROM attendance WHERE lesson_id IN (SELECT lesson_id FROM lessons WHERE lesson_date < '2026-01-01');
DELETE FROM payments;
ALTER TABLE payments ENABLE TRIGGER USER;
"@ | Out-Null
Write-Log "ПОТЕРЯ ДАННЫХ смоделирована: $(Invoke-Sql 'ort_center_restore' $countSql)"

# 4) восстановление потерянных таблиц из дампа
Invoke-Sql "ort_center_restore" "ALTER TABLE payments DISABLE TRIGGER USER; TRUNCATE attendance; ALTER TABLE payments ENABLE TRIGGER USER;" | Out-Null
& (Join-Path $PgBin "pg_restore.exe") @conn -d ort_center_restore --data-only --disable-triggers `
    --table=payments --table=attendance (Join-Path $dir "database_backup.dump")
if ($LASTEXITCODE -ne 0) { throw "pg_restore failed" }

# 5) проверка
$restored = Invoke-Sql "ort_center_restore" $countSql
$restStruct = Invoke-Sql "ort_center_restore" $structSql
$fkOk = Invoke-Sql "ort_center_restore" "SELECT COUNT(*) FROM payments p LEFT JOIN enrollments e USING (enrollment_id) WHERE e.enrollment_id IS NULL;"
Write-Log "После восстановления: $restored"
Write-Log "Структура копии:      $restStruct"
Write-Log "Оплат без связанной записи (нарушение FK): $fkOk"
if ($restored -eq $orig -and $restStruct -eq $origStruct -and $fkOk -eq "0") {
    Write-Log "Тест 20: ВОССТАНОВЛЕНИЕ УСПЕШНО — количество записей, ограничения и связи совпадают"
} else {
    Write-Log "Тест 20: РАСХОЖДЕНИЕ после восстановления"
    exit 1
}
