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
    CASE WHEN residence = 'Село' THEN 1 END AS "Село",
    CASE WHEN residence = 'Область' THEN 1 END AS "Область",
    CASE WHEN residence = 'НН' THEN 1 END AS "НН",
    CASE WHEN residence = 'Другие' THEN 1 END AS "Другие области",
    CASE WHEN age = 'До месяца' THEN 1 END AS "До месяца",
    CASE WHEN age = 'Менее года' THEN 1 END AS "Менее года",
    CASE WHEN age = '1 год' THEN 1 END AS "1 год",
    CASE WHEN age = '2 года' THEN 1 END AS "2 года",
    CASE WHEN age = '3-6 лет' THEN 1 END AS "3–6 лет",
    CASE WHEN age = '7+' THEN 1 END AS "7+",
    NULL AS "Старше",
    CASE WHEN condition_value = 'Удовлетворительно' THEN 1 END AS "Удовлетворительно",
    CASE WHEN condition_value = 'Средней тяжести' THEN 1 END AS "Средней тяжести",
    CASE WHEN condition_value = 'Тяжелое' THEN 1 END AS "Тяжелое",
    CASE WHEN condition_value = 'Крайней тяжести' THEN 1 END AS "Крайней тяжести",
    CASE WHEN admission = 'До 1 дня' THEN 1 END AS "Поступление до 1 дня",
    CASE WHEN admission = '3 дня' THEN 1 END AS "Поступление до 3 дней",
    CASE WHEN admission = '6 дней' THEN 1 END AS "Поступление до 6 дней",
    CASE WHEN admission = '10 дней' THEN 1 END AS "Поступление до 10 дней",
    CASE WHEN admission = 'Более 10 дней' THEN 1 END AS "Поступление более 10 дней",
    CASE WHEN outcome = 'Выздоровление' THEN 1 END AS "Выздоровление",
    CASE WHEN outcome = 'Улучшение' THEN 1 END AS "Улучшение",
    CASE WHEN outcome = 'Без перемен' THEN 1 END AS "Без перемен",
    CASE WHEN outcome = 'Ухудшение' THEN 1 END AS "Ухудшение",
    CASE WHEN bed_days IS NOT NULL AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни",
    NULL AS "Пустая колонка",
    CASE WHEN residence = 'Село' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни: село",
    CASE WHEN residence = 'Область' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни: область",
    CASE WHEN residence = 'НН' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни: НН",
    CASE WHEN residence = 'Другие' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни: другие области",
    CASE WHEN age IN ('До месяца', 'Менее года') THEN 1 END AS "До года",
    CASE WHEN age IN ('До месяца', 'Менее года') AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "Койко-дни: до года"
FROM answers
ORDER BY entry_id;
