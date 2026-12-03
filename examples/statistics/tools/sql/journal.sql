WITH answers AS (
    SELECT
        e.entry_id,
        e.created_at,
        MAX(CASE WHEN a.field_id = 'department' THEN a.field_value END) AS department,
        MAX(CASE WHEN a.field_id = 'code' THEN a.field_value END) AS code,
        MAX(CASE WHEN a.field_id = 'history' THEN a.field_value END) AS history,
        MAX(CASE WHEN a.field_id = 'residence' THEN a.field_value END) AS residence,
        MAX(CASE WHEN a.field_id = 'age' THEN a.field_value END) AS age,
        MAX(CASE WHEN a.field_id = 'condition' THEN a.field_value END) AS condition_value,
        MAX(CASE WHEN a.field_id = 'admission' THEN a.field_value END) AS admission,
        MAX(CASE WHEN a.field_id = 'outcome' THEN a.field_value END) AS outcome,
        MAX(CASE WHEN a.field_id = 'bed_days' THEN a.field_value END) AS bed_days
    FROM {prefix}_entries_{year} AS e
    LEFT JOIN {prefix}_answers_{year} AS a ON a.entry_id = e.entry_id
    GROUP BY e.entry_id, e.created_at
)
SELECT
    created_at AS "Дата и время",
    department AS "Отделение",
    code AS "Шифр",
    history AS "Номер истории болезни",
    CASE WHEN residence = 'Село' THEN 1 END AS "Место жительства
Село",
    CASE WHEN residence = 'Область' THEN 1 END AS "Место жительства
Область",
    CASE WHEN residence = 'НН' THEN 1 END AS "Место жительства
НН",
    CASE WHEN residence = 'Другие' THEN 1 END AS "Место жительства
Другие области",
    CASE WHEN age = 'До месяца' THEN 1 END AS "Возраст
До месяца",
    CASE WHEN age = 'Менее года' THEN 1 END AS "Возраст
Менее года",
    CASE WHEN age = '1 год' THEN 1 END AS "Возраст
1 год",
    CASE WHEN age = '2 года' THEN 1 END AS "Возраст
2 года",
    CASE WHEN age = '3-6 лет' THEN 1 END AS "Возраст
3–6 лет",
    CASE WHEN age = '7+' THEN 1 END AS "Возраст
7+",
    NULL AS "Возраст
Старше",
    CASE WHEN condition_value = 'Удовлетворительно' THEN 1 END AS "Состояние при поступлении
Удовлетворительно",
    CASE WHEN condition_value = 'Средней тяжести' THEN 1 END AS "Состояние при поступлении
Средней тяжести",
    CASE WHEN condition_value = 'Тяжелое' THEN 1 END AS "Состояние при поступлении
Тяжелое",
    CASE WHEN condition_value = 'Крайней тяжести' THEN 1 END AS "Состояние при поступлении
Крайней тяжести",
    CASE WHEN admission = 'До 1 дня' THEN 1 END AS "Сроки поступления
До 1 дня",
    CASE WHEN admission = '3 дня' THEN 1 END AS "Сроки поступления
3 дня",
    CASE WHEN admission = '6 дней' THEN 1 END AS "Сроки поступления
6 дней",
    CASE WHEN admission = '10 дней' THEN 1 END AS "Сроки поступления
10 дней",
    CASE WHEN admission = 'Более 10 дней' THEN 1 END AS "Сроки поступления
Более 10 дней",
    CASE WHEN outcome = 'Выздоровление' THEN 1 END AS "Исход
Выздоровление",
    CASE WHEN outcome = 'Улучшение' THEN 1 END AS "Исход
Улучшение",
    CASE WHEN outcome = 'Без перемен' THEN 1 END AS "Исход
Без перемен",
    CASE WHEN outcome = 'Ухудшение' THEN 1 END AS "Исход
Ухудшение",
    CASE WHEN bed_days IS NOT NULL AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни",
    NULL AS "Пустая колонка",
    CASE WHEN residence = 'Село' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни
Село",
    CASE WHEN residence = 'Область' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни
Область",
    CASE WHEN residence = 'НН' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни
НН",
    CASE WHEN residence = 'Другие' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни
Другие области",
    CASE WHEN age IN ('До месяца', 'Менее года') THEN 1 END AS "Возраст
До года",
    CASE WHEN age IN ('До месяца', 'Менее года') AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни
До года"
FROM answers
ORDER BY entry_id;
