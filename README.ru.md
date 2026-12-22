# Application Support Engineering Labs — диагностика и исследование инцидентов

[English](./README.md) · [Инженерная лаборатория](https://blvxx.github.io/portfolio/) · [Текущая работа](https://blvxx.github.io/portfolio/now.html)

**Область:** диагностика приложений · Linux / Windows · API / SQL · анализ логов · безопасное восстановление · автоматизация

Этот репозиторий объединяет исполняемые инженерные лаборатории, исходный код, диагностические инструменты, runbooks и синтетические сценарии инцидентов. Начать можно с [инженерного разбора Application Support L2](https://blvxx.github.io/portfolio/case-studies.html#support): там собраны архитектура, CLI и границы доказательств.

Лаборатории предназначены для изучения и локального запуска; границы синтетических данных и учебных сценариев отмечены отдельно.

## Ключевые компетенции

- **Help Desk / Service Desk:** приём обращений, уточнение симптомов, приоритизация, диагностика, эскалация, передача смены и документирование решения.
- **Windows и доступы:** поддержка рабочих станций, Active Directory, учётные записи и права доступа.
- **Linux:** systemd, journalctl, процессы и службы, права, сеть.
- **Инциденты и логи:** фильтрация логов, временные шкалы, correlation IDs, сбор evidence и первичная диагностика.
- **SQL и данные:** PostgreSQL, JOIN, GROUP BY, сверка данных и поиск расхождений.
- **API и интеграции:** HTTP, REST, Postman, DNS, TLS, TCP/IP, Nginx и webhooks.
- **Автоматизация:** Python, PowerShell, анализ логов и повторяемые проверки.

## С чего начать: Application Support L2 Engineering Lab

[Открыть L2-лабораторию](./application-support-l2-lab/) · [Карта инженерных материалов](./docs/application-support-engineering-map.md)

Инженерный кейс по расследованию API-сбоев, анализу логов по correlation ID, проверкам целостности данных в PostgreSQL, безопасной эскалации и восстановлению. Включает Python CLI без внешних зависимостей, unit-тесты, синтетические JSONL-логи, read-only SQL, пример RCA-отчёта, расчёт p95 latency и доли HTTP 5xx, а также подробный runbook. Метрики относятся только к учебному набору данных и не являются production SLO.

## API Health & Diagnostics Lab

[Открыть лабораторию API Health](./api-health-lab/)

Практика диагностики FastAPI: разница между liveness и readiness, проверка критичных и необязательных зависимостей, локальные HTTP-пробы и разбор отказов.

Внутри:
- Эндпоинты liveness, readiness и диагностики компонентов со стабильными схемами ответов.
- Имитация отказов базы данных и деградации кеша через переменные окружения.
- CLI для HTTP-проверок с таймаутом и запретом удалённых адресов по умолчанию.
- API-тесты, тесты HTTP-клиента на локальном сервере, Ruff и smoke check.
- Runbook с учебным сценарием инцидента и материалами для L1/L2 handover.

Все состояния зависимостей синтетические: лаборатория не подключается к реальной базе данных или кешу.

## Избранные проекты

### 1. Help Desk & Service Desk Operations Lab

[Открыть лабораторию](./help-desk-operations-lab/)

8 практических обращений: блокировка учётной записи, доступ к общей папке, VPN, сеть и DNS, запуск приложения, принтер, почта и медленная рабочая станция.

Внутри:
- [Разбор 8 тикетов](./help-desk-operations-lab/cases.md) с уточняющими вопросами, диагностикой, решением и критериями эскалации.
- [Шаблоны тикетов](./help-desk-operations-lab/ticket-templates.md): первичное обращение, внутренние заметки, ответ пользователю, эскалация и закрытие.
- [Triage checklist](./help-desk-operations-lab/triage-checklist.md) с приоритетами и границами L1/L2.
- [PowerShell-скрипт диагностики Windows](./help-desk-operations-lab/scripts/collect_windows_diagnostics.ps1): локальный read-only сбор системной информации, состояния адаптеров, диска, DNS и TCP-доступности.

### 2. Linux Support Engineering Lab

[Открыть проект](./support-engineering-lab/)

10 сценариев: systemd, диск/inode, Nginx 502/504, DNS, TLS, OOM, PostgreSQL connection pool, permissions и port conflicts. Есть Python log-triage CLI с уровнем важности и ссылкой на исходную строку, синтетические логи, тесты и runbooks.

### 3. Incident Investigation Lab

[Открыть проект](./incident-lab/)

Смоделированный платёжный webhook-инцидент: временная шкала, логи и HTTP-примеры, SQL-сверка платежей и заказов, поиск дубликатов, RCA, recovery и reconciliation runbooks.

### 4. Fintech Support & QA Lab

[Открыть проект](./fintech-support-qa-lab/)

Локальный FastAPI sandbox: health/readiness, PostgreSQL, HMAC webhook verification, idempotency, double-entry ledger и read-only сверка. Есть изолированный симулятор финансовых инцидентов, диагностический CLI с приоритизацией и L2 handover, генератор сценариев и локальный QA Runner для выполнения всех 12 проверок с контролем HTTP, состояния платежей, webhook idempotency и записей реестра. Также включены SQL playbook, Postman, анализ синтетических логов, Docker Compose, OpenAPI contract tests, сетевые проверки Runner, Ruff и coverage-отчёт.

### 5. Support Operations Analytics

[Открыть проект](./support-operations-analytics/)

Автоматизированная PostgreSQL-лаборатория: шесть SQL-отчётов по ticket volume, first-response и resolution SLA, backlog, возрасту очереди и workload. GitHub Actions поднимает PostgreSQL, сверяет агрегаты и знаменатели метрик, проверяет качество данных и сохраняет CSV-отчёты.

### 6. Production Incident Simulator

[Открыть проект](./production-incident-simulator/)

Связка синтетического monitoring alert и JSONL application logs, временная шкала, вероятный паттерн сбоя, read-only проверки и отчёт для эскалации. Скрипт не выдаёт гипотезу за подтверждённую причину.

### 7. Games Support Casebook

[Открыть кейсы](./games-support-casebook/)

Шесть учебных обращений: покупки, безопасность аккаунта, вход, сеть, апелляции и модерация. Включены ответы пользователю, сбор безопасных данных и внутренние handover notes. Стандартный Python-валидатор и GitHub Actions проверяют структуру каждого кейса, privacy/security boundaries, handover-поля и локальные Markdown-ссылки.

### Другие инженерные материалы

- [Delivery & UAT Simulation](./docs/delivery-simulation/) — учебные product brief, backlog, change request, review, UAT handover и retrospective.
- [FinTech Service Diagnostics](https://github.com/blvxx/qa-engineering-labs/tree/main/fintech-qa-platform) — сервисные проверки, PostgreSQL, Docker Compose и controlled outage/recovery tests.
- [AI Support Triage Agent](https://github.com/blvxx/python-backend-projects/tree/main/ai-support-triage-agent) — retrieval-grounded triage prototype с проверкой evidence и обязательным human review.

### Архивная лаборатория

Ранний учебный e-commerce analytics пример сохранён в [`archive/legacy-data-analytics/`](./archive/legacy-data-analytics/). Актуальное направление аналитики находится в [Data Analytics Projects & Dashboards](https://github.com/blvxx/Data-Analytics-Projects-Dashboards).

## Подход к инциденту

1. Уточнить симптом, временное окно, масштаб и влияние на пользователей.
2. Проверить состояние сервиса, последние изменения, логи и зависимости.
3. Воспроизвести проблему безопасным способом и собрать факты.
4. Проверить API и состояние данных через SQL, если это уместно.
5. Определить приоритет, владельца следующего шага и необходимость эскалации.
6. Проверить восстановление исходным пользовательским сценарием.
7. Зафиксировать подтверждённую причину, действия, ограничения и профилактику.

## Каталог лабораторий и проверок

Все девять активных лабораторий имеют отдельные CI workflow. В том числе документационный Games Support Casebook: его workflow автоматически проверяет структуру кейсов, приватность, handover и локальные Markdown-ссылки. [Каталог и границы проверок](./docs/LAB-INVENTORY.md) · [Машиночитаемый inventory](./lab-inventory.json). Корневая проверка контролирует только каталог и не объединяет зависимости отдельных проектов.

## Прозрачность

Все обращения, клиенты, платежи, заказы и инциденты в лабораториях синтетические. Они не выдаются за реальные обращения клиентов, коммерческие внедрения или production-инциденты работодателя. CI подтверждает только те проверки, которые выполняются в конкретном workflow.

---

**Артём Калинин** · [GitHub](https://github.com/blvxx) · [Портфолио](https://blvxx.github.io/portfolio/) · [Telegram](https://t.me/blvlxx) · [Email](mailto:blvx8x@gmail.com)

## Фабрика новых проектов

Фабрика поддерживает три типа лабораторий: стандартный Python, FastAPI API и браузерную автоматизацию Playwright. Она создаёт исходный код, тесты, отдельный GitHub Actions workflow и регистрирует проект в двух каталогах.

```powershell
py tools/project_factory/create_project.py --list-templates
py tools/project_factory/create_project.py --slug api-contract-lab --title "API Contract Lab" --description "A synthetic REST API for practicing request validation and contract tests." --template fastapi-lab --dry-run
```

Сначала используй `--dry-run`, затем создай проект и проверь diff. Зависимости устанавливаются только внутри папки проекта; фабрика не отправляет коммиты автоматически. [Инструкция по Project Factory](./tools/project_factory/README.md).
