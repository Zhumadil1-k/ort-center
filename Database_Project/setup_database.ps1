# =====================================================================
# setup_database.ps1 — создаёт БД ort_center и выполняет все SQL-скрипты 01..13
# Запуск (PowerShell, из папки Database_Project):
#   powershell -ExecutionPolicy Bypass -File setup_database.ps1 -Password ВАШ_ПАРОЛЬ
# Вывод каждого скрипта сохраняется в results\*.out (для отчёта).
# В 10, 12 и 13 есть намеренные ошибки (демонстрация ROLLBACK и отказа в правах),
# поэтому они выполняются без остановки на ошибке.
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
$psql = Join-Path $PgBin "psql.exe"
$sql = Join-Path $PSScriptRoot "sql"
$out = Join-Path $PSScriptRoot "results"
New-Item -ItemType Directory -Force $out | Out-Null

$steps = @(
    @{ f = "01_create_database";   db = "postgres";   stop = $true  },
    @{ f = "02_create_tables";     db = "ort_center"; stop = $true  },
    @{ f = "03_insert_data";       db = "ort_center"; stop = $true  },
    @{ f = "04_basic_queries";     db = "ort_center"; stop = $true  },
    @{ f = "05_advanced_queries";  db = "ort_center"; stop = $true  },
    @{ f = "06_views";             db = "ort_center"; stop = $true  },
    @{ f = "07_functions";         db = "ort_center"; stop = $true  },
    @{ f = "08_procedures";        db = "ort_center"; stop = $true  },
    @{ f = "09_triggers";          db = "ort_center"; stop = $true  },
    @{ f = "10_transactions";      db = "ort_center"; stop = $false },
    @{ f = "11_indexes";           db = "ort_center"; stop = $true  },
    @{ f = "12_security";          db = "ort_center"; stop = $false },
    @{ f = "13_testing";           db = "ort_center"; stop = $false }
)
foreach ($s in $steps) {
    $file = Join-Path $sql ($s.f + ".sql")
    $log = Join-Path $out ($s.f + ".out")
    $onErr = if ($s.stop) { "ON_ERROR_STOP=1" } else { "ON_ERROR_STOP=0" }
    Write-Host ("-> {0}" -f $s.f)
    # через cmd: вывод сохраняется в UTF-8, а NOTICE из stderr не считается ошибкой PowerShell
    cmd /c "`"$psql`" -h $DbHost -p $Port -U $User -d $($s.db) -v $onErr -f `"$file`" > `"$log`" 2>&1"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ОШИБКА в $($s.f), см. $log" -ForegroundColor Red
        Get-Content $log -Tail 5
        exit 1
    }
}
Write-Host "Готово: база ort_center создана, результаты в папке results" -ForegroundColor Green
