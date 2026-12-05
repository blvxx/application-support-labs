# Портфолио Application Support, Technical Support и Help Desk

[English](./README.md) · [Единое карьерное портфолио](https://blvxx.github.io/portfolio/)

**Целевые роли:** Application Support Engineer · Production Support Engineer · Technical Support L1/L2 · Help Desk Specialist · Service Desk Analyst · IT Support Specialist.

Этот репозиторий объединяет практические лаборатории, исходный код, диагностические инструменты, runbooks и учебные инциденты.

<!-- PROFILE_CARD_START -->
<!-- Approved original 400x400 visual card. Add at assets/profile-card.webp without cropping or resizing. -->
<!-- PROFILE_CARD_END --> Он дополняет мой профессиональный опыт поддержки и системного администрирования; учебные кейсы отдельно обозначены как симуляции.

## Профессиональный опыт

- **Специалист технической поддержки L2 / QA Engineer — FinTech / B2B SaaS стартап** · май–октябрь 2026 · проектная работа по ГПХ. Поддержка B2B-клиентов по вопросам интеграций, API и доступа к личному кабинету; проверки REST API в Postman; SQL/PostgreSQL-проверки; анализ Linux-логов веб-сервера и микросервисов; Python-скрипты; баг-репорты в Jira; регрессионное и интеграционное тестирование.
- **Специалист технической поддержки — Delivery Club** · сентябрь–ноябрь 2024. До 60+ обращений за смену в текстовых каналах; диагностика технических проблем по логам и SQL-проверкам транзакций; баг-репорты в Jira/Битрикс24; функциональные и регрессионные проверки мобильного приложения.
- **Системный администратор (с элементами DevOps) — Ист Вест Фитнес** · декабрь 2022–май 2024. Поддержка Linux/Windows-серверов, локальной сети и рабочих станций; учётные записи и права доступа в Active Directory и корпоративных сервисах; автоматизация рутинных задач на Python; проверка корпоративного сайта и интеграций.

**Общий стаж, указанный в резюме от ноября 2026 года: 2 года 3 месяца.** Названия, даты и обязанности отражают резюме; непроверенные production-метрики не заявляются.

## Ключевые компетенции

- **Help Desk / Service Desk:** приём обращений, уточнение симптомов, приоритизация, диагностика, эскалация, передача смены и документирование решения.
- **Windows и доступы:** поддержка рабочих станций, Active Directory, учётные записи и права доступа.
- **Linux:** systemd, journalctl, процессы и службы, права, сеть.
- **Инциденты и логи:** фильтрация логов, временные шкалы, correlation IDs, сбор evidence и первичная диагностика.
- **SQL и данные:** PostgreSQL, JOIN, GROUP BY, сверка данных и поиск расхождений.
- **API и интеграции:** HTTP, REST, Postman, DNS, TLS, TCP/IP, Nginx и webhooks.
- **Автоматизация:** Python, PowerShell, анализ логов и повторяемые проверки.

## С чего начать: Application Support L2 Engineering Lab

[Открыть L2-лабораторию](./application-support-l2-lab/) · [Гид для рекрутера](./docs/recruiter-guide-application-support.md)

Инженерный кейс по расследованию API-сбоев, анализу логов по correlation ID, проверкам целостности данных в PostgreSQL, безопасной эскалации и восстановлению. Включает Python CLI без внешних зависимостей, unit-тесты, синтетические JSONL-логи, read-only SQL, пример RCA-отчёта, расчёт p95 latency и доли HTTP 5xx, а также подробный runbook. Метрики относятся только к учебному набору данных и не являются production SLO.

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

Локальный FastAPI sandbox: health/readiness, PostgreSQL, HMAC webhook verification, idempotency, SQL playbook, Postman collection, анализ синтетических логов, Docker Compose и GitHub Actions.

### 5. Support Operations Analytics

[Открыть проект](./support-operations-analytics/)

SQL-анализ синтетического набора обращений: объём тикетов, first-response и resolution SLA, backlog, возраст очереди, нагрузка и проверки качества данных.

### 6. Production Incident Simulator

[Открыть проект](./production-incident-simulator/)

Связка синтетического monitoring alert и JSONL application logs, временная шкала, вероятный паттерн сбоя, read-only проверки и отчёт для эскалации. Скрипт не выдаёт гипотезу за подтверждённую причину.

### 7. Games Support Casebook

[Открыть кейсы](./games-support-casebook/)

Шесть учебных обращений: покупки, безопасность аккаунта, вход, сеть, апелляции и модерация. Включены ответы пользователю, сбор безопасных данных и внутренние handover notes.

### Другие инженерные материалы

- [SQL + Python Data Analytics](./data-analytics/) — PostgreSQL/Python workflow, KPI, проверки и отчёты.
- [Delivery & UAT Simulation](./docs/delivery-simulation/) — учебные product brief, backlog, change request, review, UAT handover и retrospective.
- [FinTech Service Diagnostics](https://github.com/blvxx/qa-engineering-labs/tree/main/fintech-qa-platform) — сервисные проверки, PostgreSQL, Docker Compose и controlled outage/recovery tests.
- [AI Support Triage Agent](https://github.com/blvxx/python-backend-projects/tree/main/ai-support-triage-agent) — retrieval-grounded triage prototype с проверкой evidence и обязательным human review.

## Подход к инциденту

1. Уточнить симптом, временное окно, масштаб и влияние на пользователей.
2. Проверить состояние сервиса, последние изменения, логи и зависимости.
3. Воспроизвести проблему безопасным способом и собрать факты.
4. Проверить API и состояние данных через SQL, если это уместно.
5. Определить приоритет, владельца следующего шага и необходимость эскалации.
6. Проверить восстановление исходным пользовательским сценарием.
7. Зафиксировать подтверждённую причину, действия, ограничения и профилактику.

## Прозрачность

Все обращения, клиенты, платежи, заказы и инциденты в лабораториях синтетические. Они не выдаются за реальные обращения клиентов, коммерческие внедрения или production-инциденты работодателя. CI подтверждает только те проверки, которые выполняются в конкретном workflow.

---

**Артём Калинин** · [GitHub](https://github.com/blvxx) · [Портфолио](https://blvxx.github.io/portfolio/) · [Telegram](https://t.me/blvlxx) · [Email](mailto:blvx8x@gmail.com)
