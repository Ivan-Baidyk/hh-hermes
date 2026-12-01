# Структура базы данных (схема `hr`)

Рекомендуемая структура PostgreSQL для работы с вакансиями и кандидатами hh.ru.
Нормализованная: мастер-данные резюме вынесены из результатов поиска, вакансии — отдельная сущность,
воронка (контакт/скрининг/решение) — отдельная таблица.

## ER-модель

```
vacancies (вакансии/должности)
    │ 1:N
    ▼
search_results (связь: вакансия × город × резюме)
    │ N:1                       N:1
    ▼                           ▼
resumes (мастер-данные)   search_runs (прогоны поиска)

candidates (скоринг) ── 1:1 ── resumes
candidate_status (воронка) ── N:1 ── resumes + vacancies
```

## Таблицы

### `vacancies` — вакансии (должности), под которые ищем

| Колонка | Тип | Описание |
|---|---|---|
| vacancy_id | serial PK | |
| title | text UNIQUE | название должности |
| created_at | timestamptz | |

> «Веер» поисковых формулировок для вакансии можно хранить в отдельной колонке
> `search_phrases text[]` (синонимы + смежные роли) — см. `cold-search-playbook.md`.

### `resumes` — мастер-данные резюме (1 строка на резюме, без дублей)

| Колонка | Тип | Описание |
|---|---|---|
| resume_id | text PK | id резюме hh.ru |
| title | text | желаемая должность |
| age | integer | |
| salary_amount | integer | желаемая ЗП (число) |
| salary_currency | text | код валюты (RUR/USD/…) |
| experience | jsonb | весь опыт работы (должность, компания, даты, отрасль) |
| positions | text[] | все должности из опыта |
| first_seen_at / last_seen_at | timestamptz | |

### `search_results` — тонкая связь «вакансия × город × резюме»

| Колонка | Тип | Описание |
|---|---|---|
| id | serial PK | |
| run_id | integer | ссылка на прогон (search_runs) |
| vacancy_id | integer FK → vacancies | какая должность искалась |
| city_id / city_name | text | город поиска |
| resume_id | text FK → resumes | найденное резюме |
| matched_at | timestamptz | когда найден |

### `candidates` — скоринг (по одному резюме)

| Колонка | Тип | Описание |
|---|---|---|
| resume_id | text PK FK → resumes | |
| ball_vhozhdeniya | integer | «балл вхождения» = во скольких (вакансия × город) встретилось |
| matched_titles | text[] | в каких должностях встретилось |
| matched_cities | text[] | в каких городах |
| updated_at | timestamptz | |

### `search_runs` — прогоны поиска (для контроля дневного лимита)

| Колонка | Тип | Описание |
|---|---|---|
| run_id | serial PK | |
| started_at / finished_at | timestamptz | |
| queries_count | integer | сколько запросов сделано |
| rows_inserted | integer | сколько строк добавлено |
| status | text | |

### `candidate_status` — воронка (контакт → скрининг → решение)

| Колонка | Тип | Описание |
|---|---|---|
| resume_id | text FK → resumes | |
| vacancy_id | integer FK → vacancies | |
| contact_view_status | text | NONE / IPC / FULL |
| contact_opened_at | timestamptz | когда открыли контакты (платно) |
| screening_result | text | подходит / не подходит / на рассмотрении |
| decision | text | пригласить / отказ |
| negotiation_state | text | статус отклика (interview/offer/hired/…) |

## Индексы

```sql
CREATE INDEX idx_sr_resume   ON search_results(resume_id);
CREATE INDEX idx_sr_vacancy  ON search_results(vacancy_id, city_id);
CREATE UNIQUE INDEX uq_sr    ON search_results(vacancy_id, city_id, resume_id);
CREATE INDEX idx_cand_ball   ON candidates(ball_vhozhdeniya DESC);
CREATE INDEX idx_resume_salary ON resumes(salary_amount);
```

## «Балл вхождения» — ключевая метрика

`ball_vhozhdeniya` = `COUNT(*)` по `search_results`, сгруппированный по `resume_id`:

```sql
SELECT resume_id, COUNT(*) AS ball_vhozhdeniya
FROM search_results
GROUP BY resume_id
ORDER BY ball_vhozhdeniya DESC;
```

Чем выше балл — тем релевантнее кандидат (он подходит под большее число должностей/городов).
Подробнее — `cold-search-playbook.md`.
