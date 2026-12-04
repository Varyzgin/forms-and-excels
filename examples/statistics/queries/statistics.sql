-- FORM_HEADERS ["Отделение","Шифр","Количество","Место жительства\nСело","Место жительства\nОбласть","Место жительства\nНН","Место жительства\nДругие области","Возраст\nДо месяца","Возраст\nМенее года","Возраст\n1 год","Возраст\n2 года","Возраст\n3–6 лет","Возраст\n7+","Возраст\nСтарше","Состояние при поступлении\nУдовлетворительно","Состояние при поступлении\nСредней тяжести","Состояние при поступлении\nТяжелое","Состояние при поступлении\nКрайней тяжести","Сроки поступления\nДо 1 дня","Сроки поступления\n3 дня","Сроки поступления\n6 дней","Сроки поступления\n10 дней","Сроки поступления\nБолее 10 дней","Исход\nВыздоровление","Исход\nУлучшение","Исход\nБез перемен","Исход\nУхудшение","Койко-дни","Койко-дни\nСело","Койко-дни\nОбласть","Койко-дни\nНН","Койко-дни\nДругие области","Возраст\nДо года","Койко-дни\nДо года"]
WITH answers AS (
    SELECT
        e.id AS entry_id,
        e.created_at,
        MAX(CASE WHEN a.field_id = 'department' THEN (a.value_json::jsonb #>> '{}') END) AS department,
        MAX(CASE WHEN a.field_id = 'code' THEN (a.value_json::jsonb #>> '{}') END) AS code,
        MAX(CASE WHEN a.field_id = 'history' THEN (a.value_json::jsonb #>> '{}') END) AS history,
        MAX(CASE WHEN a.field_id = 'residence' THEN (a.value_json::jsonb #>> '{}') END) AS residence,
        MAX(CASE WHEN a.field_id = 'age' THEN (a.value_json::jsonb #>> '{}') END) AS age,
        MAX(CASE WHEN a.field_id = 'condition' THEN (a.value_json::jsonb #>> '{}') END) AS condition_value,
        MAX(CASE WHEN a.field_id = 'admission' THEN (a.value_json::jsonb #>> '{}') END) AS admission,
        MAX(CASE WHEN a.field_id = 'outcome' THEN (a.value_json::jsonb #>> '{}') END) AS outcome,
        MAX(CASE WHEN a.field_id = 'bed_days' THEN (a.value_json::jsonb #>> '{}') END) AS bed_days
    FROM form_responses AS e
    LEFT JOIN form_answers AS a ON a.response_id = e.id
    WHERE substr(e.created_at, 1, 4) = '{year}'
    GROUP BY e.id, e.created_at
),
journal AS (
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
    NULL::integer AS "Возраст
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
)

SELECT
    "Отделение",
    "Шифр",
    COUNT(*) AS "column_3",
    SUM(COALESCE("Место жительства
Село", 0)) AS "column_4",
    SUM(COALESCE("Место жительства
Область", 0)) AS "column_5",
    SUM(COALESCE("Место жительства
НН", 0)) AS "column_6",
    SUM(COALESCE("Место жительства
Другие области", 0)) AS "column_7",
    SUM(COALESCE("Возраст
До месяца", 0)) AS "column_8",
    SUM(COALESCE("Возраст
Менее года", 0)) AS "column_9",
    SUM(COALESCE("Возраст
1 год", 0)) AS "column_10",
    SUM(COALESCE("Возраст
2 года", 0)) AS "column_11",
    SUM(COALESCE("Возраст
3–6 лет", 0)) AS "column_12",
    SUM(COALESCE("Возраст
7+", 0)) AS "column_13",
    SUM(COALESCE("Возраст
Старше", 0)) AS "column_14",
    SUM(COALESCE("Состояние при поступлении
Удовлетворительно", 0)) AS "column_15",
    SUM(COALESCE("Состояние при поступлении
Средней тяжести", 0)) AS "column_16",
    SUM(COALESCE("Состояние при поступлении
Тяжелое", 0)) AS "column_17",
    SUM(COALESCE("Состояние при поступлении
Крайней тяжести", 0)) AS "column_18",
    SUM(COALESCE("Сроки поступления
До 1 дня", 0)) AS "column_19",
    SUM(COALESCE("Сроки поступления
3 дня", 0)) AS "column_20",
    SUM(COALESCE("Сроки поступления
6 дней", 0)) AS "column_21",
    SUM(COALESCE("Сроки поступления
10 дней", 0)) AS "column_22",
    SUM(COALESCE("Сроки поступления
Более 10 дней", 0)) AS "column_23",
    SUM(COALESCE("Исход
Выздоровление", 0)) AS "column_24",
    SUM(COALESCE("Исход
Улучшение", 0)) AS "column_25",
    SUM(COALESCE("Исход
Без перемен", 0)) AS "column_26",
    SUM(COALESCE("Исход
Ухудшение", 0)) AS "column_27",
    SUM(COALESCE("Койко-дни", 0)) AS "column_28",
    SUM(COALESCE("Койко-дни
Село", 0)) AS "column_29",
    SUM(COALESCE("Койко-дни
Область", 0)) AS "column_30",
    SUM(COALESCE("Койко-дни
НН", 0)) AS "column_31",
    SUM(COALESCE("Койко-дни
Другие области", 0)) AS "column_32",
    SUM(COALESCE("Возраст
До года", 0)) AS "column_33",
    SUM(COALESCE("Койко-дни
До года", 0)) AS "column_34"
FROM journal
GROUP BY "Отделение", "Шифр"
ORDER BY "Отделение", "Шифр";
