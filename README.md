# ОРТ-Центр — сеть образовательных центров подготовки к ОРТ

**Проект по базам данных, вариант 30 «Сеть образовательных центров»** (подготовка к ОРТ).
База данных PostgreSQL + бэкенд на Spring Boot + веб-интерфейс из двух частей:
админ-панель для сотрудников и, как дополнение, **сайт для абитуриентов** (каталог курсов, запись, оплата, личный кабинет).

Краткий отчёт (10 стр.): [`Database_Project/documentation/Report_compact.pdf`](Database_Project/documentation/Report_compact.pdf).

Все материалы лабораторной (SQL-скрипты 01–13, полный отчёт, ER-диаграмма, словарь данных, бэкап, презентация)
находятся в папке [`Database_Project/`](Database_Project/).

## Предметная область

Сеть центров в Кыргызстане готовит абитуриентов к Общереспубликанскому тестированию (ОРТ).
Есть **11 филиалов** в разных городах, предметы ОРТ (основной тест и предметные тесты), **курсы**
разного уровня и цены, **учебные группы** (курс + филиал + преподаватель + расписание),
**абитуриенты**, их **записи** в группы, **оплаты**, занятия и посещаемость, **пробные ОРТ** и официальные результаты.

* **Клиент (абитуриент)** выбирает курс в каталоге, регистрируется и записывается в группу
  с автоматической скидкой, оплачивает онлайн, видит в кабинете остаток к оплате и результаты пробных тестов.
* **Администратор** управляет абитуриентами и курсами, подтверждает онлайн-оплаты и оформляет возвраты,
  меняет статусы групп, смотрит отчёты по выручке, филиалам и баллам, а также журнал аудита.

## Онлайн-версия (Render)

* Сайт для абитуриентов: https://ort-center.onrender.com
* Админ-панель: https://ort-center.onrender.com/#/admin

Бесплатный сервер Render «засыпает» после 15 минут без запросов: первое открытие может занять около минуты.
Развёртывание описано в `render.yaml` (Docker + PostgreSQL): Render → New → Blueprint → этот репозиторий.
Пустая база заполняется автоматически при первом запуске (`DatabaseInitializer`).

## Технологии

* Java 17, Spring Boot 4 (Web MVC, JDBC, Validation), `NamedParameterJdbcTemplate`
* PostgreSQL 15+ (проверено на 18): 21 таблица, 5 представлений, 3 функции, 2 процедуры, 10 триггеров
* React 19 + Vite + Recharts (`frontend/`), собирается в `src/main/resources/static` и открывается тем же сервером
* JUnit 5: unit-тесты доменной модели (`src/test`)

## Запуск

Нужны **JDK 17+** и запущенный **PostgreSQL**. Maven ставить не обязательно: в проекте есть Maven Wrapper (`mvnw`).

```powershell
# 1. пустая база
psql -U postgres -c "CREATE DATABASE ort_center"

# 2. первый запуск: Spring выполнит schema.sql и data.sql (создаст таблицы, функции, триггеры и ~31 000 строк данных)
mvn spring-boot:run "-Dspring-boot.run.profiles=init"

# 3. дальше обычный запуск (данные сохраняются между перезапусками)
mvn spring-boot:run
```

Без установленного Maven замените `mvn` на `.\mvnw.cmd` (Windows) или `./mvnw` (Linux/macOS).
Пароль postgres по умолчанию `postgres`; другой задаётся переменной окружения `DB_PASSWORD`
(также `DB_URL`, `DB_USER`) или в `application.properties`.

Открыть:
* **http://localhost:8080** — сайт для абитуриентов;
* **http://localhost:8080/#/admin** — админ-панель.

> Профиль `init` пересоздаёт все таблицы. Запускайте его только для первоначальной настройки или сброса демо-данных.

Другой способ: скрипт лабораторной по БД
`Database_Project/setup_database.ps1 -Password ПАРОЛЬ` создаёт ту же базу из `Database_Project/sql/01…13`
и дополнительно выполняет запросы, тесты и роли.

**IntelliJ IDEA:** откройте папку проекта, выполните Maven → Reload project и запустите `DemoApp`
(для первого запуска в Run Configuration укажите Active profiles: `init`).

**Тесты:** `mvn test`.

**Фронтенд при разработке:** `cd frontend`, `npm install`, затем `npm run dev` (порт 5173, API проксируется на 8080).
Сборка: `npm run build`.

## Сценарии демонстрации

**Клиент:**
1. Открыть сайт и зарегистрироваться (или войти телефоном существующего абитуриента).
2. В каталоге видно персональную скидку: −10% за раннюю запись, −15% постоянным клиентам, −5% 11 классу.
3. «Записаться» → откроется личный кабинет, где курс в статусе «Учится», а остаток к оплате равен цене.
4. «Оплатить» → оплата получает статус «Ожидает подтверждения». Переплатить нельзя: бизнес-правило вернёт 409.
5. «Отменить»: отменить можно, пока нет проведённых оплат; иначе нужен возврат через администратора.

**Администратор** (`#/admin`):
1. «Оплаты» → фильтр «ожидает» → «подтвердить». В кабинете клиента сумма перейдёт в «оплачено».
2. «Курсы» → создать курс и снять галочку «в каталоге»: курс сразу исчезает из каталога клиента.
3. «Абитуриенты» → добавить, изменить или удалить. Ученика с оплатами удалить нельзя (триггер БД).
4. «Группы» → отменить группу: триггер снимет учеников и отменит ожидающие оплаты. Затем «Журнал аудита».

## Архитектура бэкенда

```
Browser (React)  ──HTTP/JSON──▶  controller  ──▶  service  ──▶  repository (interface)
                                 @RestController   @Service        │
                                 DTO + @Valid      бизнес-логика   └─ repository.jdbc: JdbcTemplate ──▶ PostgreSQL
                                                   @Transactional        (+ VIEW / функции / процедуры / триггеры)
                                                        │
                                                   domain: сущности с правилами,  pricing: Strategy скидок
```

| Пакет | Что внутри |
|---|---|
| `domain` | `BaseEntity` → `Person` → `Student` / `Teacher`; `Subject`, `Course`, `Branch`, `StudyGroup`, `Enrollment`, `Payment`; enum'ы статусов (`CodedEnum`); `MockTestResult` (record) |
| `repository` | `CrudRepository<T, ID>` и интерфейсы `StudentRepository`, `CourseRepository`, `StudyGroupRepository`, `EnrollmentRepository`, `PaymentRepository` |
| `repository.jdbc` | реализации на `NamedParameterJdbcTemplate` + `RowMapper` |
| `pricing` | `DiscountPolicy` (Strategy): `EarlyBirdDiscount`, `LoyaltyDiscount`, `GraduateDiscount`; `DiscountCalculator` выбирает лучшую |
| `service` | `ClientService` (клиент), `CourseService`, `StudentService`, `PaymentService`, `GroupService`, `DashboardService`, `ReferenceService` |
| `controller` | REST API (список ниже) |
| `dto` | record'ы запросов и ответов с Bean Validation |
| `exception` | `NotFoundException` (404), `BusinessException` (409), `GlobalExceptionHandler` (`@RestControllerAdvice`) |
| `config` | CORS, UTF-8 в JSON |

* **Инкапсуляция.** Поля `private`. Сеттеры проверяют значения (класс 10–12, балл 110–245, сумма > 0).
  Коллекции наружу отдаются только для чтения, а добавлять в них можно только через методы (`addPayment`, `addEnrollment`).
* **Наследование и полиморфизм.** `BaseEntity` → `Person` → `Student` / `Teacher`, абстрактный метод `getRole()`.
  `DiscountPolicy` имеет три реализации, а `CodedEnum` реализуют пять enum'ов.
* **Связи.**
  * 1:N — `Subject` → `Course`, `Course` → `StudyGroup`, `Branch` → `StudyGroup`, `Enrollment` → `Payment`, `Student` → `Enrollment`.
  * N:M — `Student` ↔ `StudyGroup` через класс-связку `Enrollment` с атрибутами (скидка, цена, статус).
* **Методы `Object`.** `equals`/`hashCode` по id реализованы в `BaseEntity`, `toString` — в каждой сущности.
  У record'ов эти методы генерируются автоматически.
* **Бизнес-правила в сущностях.**
  * `Enrollment.create()` — фабричный метод: проверяет, что группа открыта, что есть места и что нет повторной записи.
  * `addPayment()` не даёт переплатить, `cancel()` запрещает отмену при проведённых оплатах.
  * `Payment.confirm()` / `refund()` выполняют переходы статусов.
* **Паттерны:** Repository, Service Layer, DTO, Strategy, Factory Method, Dependency Injection.
* **IoC / DI.** Всё внедряется через конструктор, `@Autowired` на полях нет. Сервисы зависят от интерфейсов репозиториев,
  `DiscountCalculator` получает `List<DiscountPolicy>`: новая акция добавляется одним новым `@Component`.
* **Валидация на трёх уровнях:** `@Valid` в DTO, проверки в сущностях, ограничения и триггеры PostgreSQL.

## Список эндпоинтов

### Сайт для абитуриентов — `/api/client`
| Метод | URL | Описание |
|---|---|---|
| GET | `/api/client/catalog?studentId=` | каталог курсов с открытыми группами и персональной скидкой |
| POST | `/api/client/register` | регистрация абитуриента (201) |
| POST | `/api/client/login` | вход по номеру телефона |
| GET | `/api/client/students/{id}/cabinet` | личный кабинет: курсы, оплаты, долг, пробные тесты |
| PUT | `/api/client/students/{id}` | изменить профиль |
| POST | `/api/client/students/{id}/enrollments` | записаться в группу `{groupId}` (201) |
| POST | `/api/client/students/{id}/enrollments/{eid}/cancel` | отменить запись |
| POST | `/api/client/students/{id}/enrollments/{eid}/payments` | онлайн-оплата `{amount, method}` (201, статус pending) |

### Админ-панель
| Метод | URL | Описание |
|---|---|---|
| GET | `/api/students?q=&grade=&city=&sort=&page=&size=` | поиск абитуриентов с пагинацией |
| GET / POST / PUT / DELETE | `/api/students`, `/api/students/{id}` | карточка и CRUD абитуриента |
| GET / POST / PUT / DELETE | `/api/courses`, `/api/courses/{id}` | CRUD курсов |
| GET | `/api/groups?status=&branchId=&subjectId=` | учебные группы |
| GET | `/api/groups/{id}` | карточка группы: ученики и занятия |
| GET | `/api/groups/{id}/check?studentId=` | проверка записи (функция БД `fn_check_enrollment`) |
| PATCH | `/api/groups/{id}/status` | смена статуса группы |
| GET | `/api/payments?status=&method=&branchId=&from=&to=&q=` | журнал оплат |
| GET | `/api/payments/methods` | доля способов оплаты |
| POST | `/api/payments` | новая оплата |
| POST | `/api/payments/{id}/confirm` | подтвердить онлайн-оплату |
| POST | `/api/payments/{id}/refund` | возврат |
| DELETE | `/api/payments/{id}` | удалить (только неподтверждённую) |
| POST | `/api/enrollments` | запись с первой оплатой (процедура `sp_enroll_student`) |
| PATCH | `/api/enrollments/{id}/status` | статус записи |
| GET | `/api/dashboard/summary`, `/revenue`, `/subjects`, `/branches`, `/top-students`, `/ort-distribution`, `/activity` | отчёты |
| GET | `/api/branches`, `/api/branches/{id}/stats` | филиалы и статистика (функция `fn_branch_stats`) |
| GET | `/api/employees/org-chart` | оргструктура (рекурсивный CTE) |
| GET | `/api/mock-tests`, `/api/mock-tests/{id}` | пробные ОРТ и рейтинг |
| GET | `/api/audit` | журнал аудита (триггеры) |
| POST | `/api/reports/refresh-stats` | пересчёт итогов (процедура `sp_refresh_branch_stats`) |
| GET | `/api/lookups` | справочники |

Ошибки возвращаются в JSON `{"status", "error", "fields"}`: 400 — валидация, 404 — не найдено,
409 — нарушено бизнес-правило или ограничение БД. Примеры запросов есть в `TEST_COMMANDS.md`.

## Структура проекта

```
student-api/
├── pom.xml, mvnw, mvnw.cmd, .mvn/      Maven + Maven Wrapper
├── src/main/java/com/example/demo/     backend (пакеты описаны выше)
├── src/main/resources/
│   ├── application.properties          подключение к PostgreSQL
│   ├── application-init.properties     профиль init: выполнить schema.sql + data.sql
│   ├── schema.sql                      таблицы, VIEW, функции, процедуры, триггеры, индексы
│   ├── data.sql                        демо-данные (~31 000 строк)
│   └── static/                         собранный фронтенд
├── src/test/java/…/DomainRulesTest.java  unit-тесты доменной модели
├── frontend/                           React: src/client — сайт абитуриентов, src/pages — админ-панель
└── Database_Project/                   материалы лабораторной (структура из задания)
    ├── documentation/                  Report.docx, ER_Diagram.png, Data_Dictionary.xlsx
    ├── sql/                            01_create_database.sql … 13_testing.sql
    ├── backup/, results/, screenshots/, presentation/
    ├── generator/                      генератор данных, отчёта, schema.sql/data.sql (build_spring_sql.py)
    └── setup_database.ps1
```

`schema.sql` и `data.sql` собираются из скриптов `Database_Project/sql` командой
`python Database_Project/generator/build_spring_sql.py`, поэтому база у обоих проектов одна и та же.
