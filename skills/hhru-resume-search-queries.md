# hh.ru — эффективные запросы на поиск кандидатов

Построение поисковых запросов к базе резюме `GET https://api.hh.ru/resumes` —
перевод должностной инструкции в точный набор параметров.

## Ключевой факт

Поиск **НЕ ограничен названием должности** — 49 параметров: текстовый (`text` + `text.*`),
структурные фильтры, поиск по похожести.

## Методика: ДИ → запрос (5 шагов)

1. Разобрать ДИ на атрибуты (должность+синонимы, навыки, стаж, отрасль, образование, ЗП, гео, языки).
2. Сопоставить атрибут → параметр.
3. Получить id из справочников (профроли, навыки, отрасли, вузы, регионы).
4. Собрать запрос.
5. Итерировать (мало → ослабить фильтры; много → добавить `skill`, `filter_exp_industry`).

## Сопоставление «атрибут ДИ → параметр»

| Атрибут | Параметр | Как заполнять |
|---|---|---|
| Должность | `text` + `professional_role` | id профроли из `/professional_roles` |
| Навыки | `skill` + `text.field=skills` | id из `/suggests/skill_set` |
| Стаж | `experience` | `noExperience`/`between1And3`/`between3And6`/`moreThan6` |
| Отрасль | `filter_exp_industry` + `filter_exp_period` | id из `/industries` |
| Образование | `education_levels` + `educational_institution` | уровень + id вуза |
| ЗП | `salary_from`/`salary_to` + `currency` | числа + код `RUR`/`USD`/`EUR` |
| Гео | `area` + `relocation` | id региона из `/areas` |
| Языки | `language` | `{код}.{уровень}`, напр. `eng.c1` |
| График/формат | `schedule`/`work_format`/`employment_form` | значения словарей |

## Справочник допустимых значений

- **experience**: `noExperience`, `between1And3`, `between3And6`, `moreThan6`.
- **gender**: `male`, `female`.
- **employment_form**: `FULL`, `PART_TIME`, `INTERNSHIP`, `VOLUNTEER`.
- **work_format**: `ON_SITE`, `REMOTE`, `HYBRID`, `FIELD_WORK`, `FLY_IN_FLY_OUT`.
- **schedule**: `fullDay`, `shift`, `flexible`, `remote`, `flyInFlyOut`.
- **education_levels**: `secondary`, `special_secondary`, `unfinished_higher`, `higher`, `bachelor`, `master`, `candidate`, `doctor`.
- **relocation**: `living`, `living_or_relocation`, `living_but_relocation`, `relocation`.
- **language_level**: `a1` `a2` `b1` `b2` `c1` `c2` `l1`(родной).
- **business_trip_readiness**: `ready`, `sometimes`, `never`.
- **order_by**: `relevance`, `publication_time`, `salary_desc`, `salary_asc`.
- **text.logic**: `all`, `any`, `phrase`, `except`.
- **text.field**: `everywhere`, `title`, `skills`, `experience`, `experience_company`, `experience_position`, `experience_description`, `education`.
- **text.period / filter_exp_period**: `all_time`, `last_year`, `last_three_years`, `last_six_years`.
- **label**: `only_with_age`, `only_with_gender`, `only_with_photo`, `only_with_salary`, `only_with_vehicle`, `only_with_self_employment`, `exclude_viewed_by_user_id`, `exclude_viewed_by_employer_id`, `only_in_responses`.

## Язык поисковых запросов (`text`)

- `"точная фраза"` — фраза целиком.
- `-слово` — исключить слово.
- `OR` / `|` — ИЛИ.
- `(…)` — группировка.
- `*` — префикс (с `by_text_prefix=true`).

## Получение id

| Что | Эндпоинт |
|---|---|
| Профроль | `GET /professional_roles` |
| Навык | `GET /suggests/skill_set?text=…` |
| Должность | `GET /suggests/positions?text=…` |
| Отрасль | `GET /industries` |
| Вуз | `GET /suggests/educational_institutions?text=…` |
| Регион | `GET /areas` или `/suggests/areas?text=…` |
| Язык | `GET /languages` |
| Значения словарей | `GET /dictionaries` |

## Pitfalls

1. Множественные значения — только повтор ключа `?key=a&key=b`.
2. Триада `text.*` — при `text.logic`/`text.field`/`text.period` указывай все три.
3. `language` — строго `{код}.{уровень}`.
4. `relocation` — только вместе с `area`.
5. `filter_exp_industry` — только вместе с `filter_exp_period`.
6. Значения словарей меняются — читать из `/dictionaries`, не хардкодить.
7. `label=only_with_*` — по умолчанию фильтры возраста/пола/ЗП включают резюме без этих данных.
8. Пагинация — `per_page` ≤ 100, глубина ≤ 2000.
9. `text` по названию ловит только желаемую должность; роль в опыте — `text.field=experience_position`.
