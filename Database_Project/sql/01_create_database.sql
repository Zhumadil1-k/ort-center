-- =====================================================================
-- 01_create_database.sql
-- Сеть образовательных центров подготовки к ОРТ ("ORT Center")
-- Запускать под суперпользователем postgres, подключившись к БД postgres:
--   psql -U postgres -f 01_create_database.sql
-- =====================================================================

DROP DATABASE IF EXISTS ort_center;

-- ICU-локаль ru-RU: правильная сортировка и lower()/ILIKE для кириллицы
-- (libc-локаль 'C' не переводит русские буквы в нижний регистр)
CREATE DATABASE ort_center
    WITH ENCODING = 'UTF8'
         TEMPLATE = template0
         LOCALE_PROVIDER = icu
         ICU_LOCALE = 'ru-RU'
         LOCALE = 'C';

COMMENT ON DATABASE ort_center IS
    'Сеть образовательных центров подготовки к ОРТ (вариант 30)';
