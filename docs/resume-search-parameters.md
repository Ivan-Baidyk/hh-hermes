# Справочник параметров поиска резюме (`GET /resumes`)

Метод `GET https://api.hh.ru/resumes` — поиск по базе резюме. 49 параметров, три группы.

## Текстовый поиск

| Параметр | Описание |
|---|---|
| `text` | поисковая фраза (язык запросов: `"фраза"`, `-слово`, `OR`, `()`) |
| `text.logic` | `all` · `any` · `phrase` · `except` |
| `text.field` | `everywhere` · `title` · `skills` · `experience` · `experience_company` · `experience_position` · `experience_description` · `education` |
| `text.period` | `all_time` · `last_year` · `last_three_years` · `last_six_years` |
| `text.company_size` | `any` · `small` · `medium` · `large` |
| `by_text_prefix` | `true`/`false` |

## Структурные фильтры

| Параметр | Допустимые значения |
|---|---|
| `experience` | `noExperience` · `between1And3` · `between3And6` · `moreThan6` |
| `skill` | id навыка (из `/suggests/skill_set`) |
| `professional_role` | id профроли (из `/professional_roles`) |
| `filter_exp_industry` + `filter_exp_period` | id отрасли (из `/industries`) + период |
| `age_from` / `age_to` + `label=only_with_age` | число лет |
| `gender` | `male` · `female` |
| `area` + `relocation` | id региона (из `/areas`) + `living`/`living_or_relocation`/… |
| `salary_from` / `salary_to` + `currency` | числа + код валюты |
| `education_levels` / `educational_institution` | уровень / id вуза |
| `language` | `{код}.{уровень}` → `eng.c1` |
| `employment_form` | `FULL` · `PART_TIME` · `INTERNSHIP` · `VOLUNTEER` |
| `work_format` | `ON_SITE` · `REMOTE` · `HYBRID` · `FIELD_WORK` · `FLY_IN_FLY_OUT` |
| `schedule` | `fullDay` · `shift` · `flexible` · `remote` · `flyInFlyOut` |
| `citizenship` / `work_ticket` | id страны |
| `business_trip_readiness` | `ready` · `sometimes` · `never` |
| `driver_license_types` | `A` `B` `C` `D` `E` `BE` `CE` `DE` `TM` `TB` |
| `metro` / `district` | id станции/района |
| `label` | `only_with_*`, `exclude_viewed_*`, `only_in_responses` |

## Поиск по похожести

- `vacancy_id` — похожие резюме под вашу вакансию.
- `resume` — похожие на указанное резюме.
- `search_by_vacancy_id` — среди откликов на вакансию.

## Служебные

`search_in_responses`, `folder`, `job_search_status`, `saved_search_id`+`last_used` (автопоиск),
`order_by`, `page`, `per_page` (≤ 100, глубина ≤ 2000).

## Отрасли верхнего уровня (`/industries`, 30 шт.)

`5` Перевозки/логистика · `7` ИТ · `9` Телеком · `11` СМИ/маркетинг · `13` Строительство · `15` Автобизнес · `27` Продукты питания · `29` С/х · `33` Тяжёлое машиностроение · `34` Химия · `36` Госорганизации · `39` Образование · `41` Розница · `42` ТНП · `43` Финансы · `44` Услуги для бизнеса · `45` Добыча · `46` Энергетика · `47` Нефть и газ · `48` Медицина/фарма · `49` Услуги населению · `50` HoReCa · `51` ЖКХ · `52` Искусство/культура · `388` Промоборудование.
