-- FORM_HEADERS ["Дата и время","Отделение","Шифр","Номер истории болезни","Место жительства\nСело","Место жительства\nОбласть","Место жительства\nНН","Место жительства\nДругие области","Возраст\nДо месяца","Возраст\nМенее года","Возраст\n1 год","Возраст\n2 года","Возраст\n3–6 лет","Возраст\n7+","Возраст\nСтарше","Состояние при поступлении\nУдовлетворительно","Состояние при поступлении\nСредней тяжести","Состояние при поступлении\nТяжелое","Состояние при поступлении\nКрайней тяжести","Сроки поступления\nДо 1 дня","Сроки поступления\n3 дня","Сроки поступления\n6 дней","Сроки поступления\n10 дней","Сроки поступления\nБолее 10 дней","Исход\nВыздоровление","Исход\nУлучшение","Исход\nБез перемен","Исход\nУхудшение","Койко-дни","Пустая колонка","Койко-дни\nСело","Койко-дни\nОбласть","Койко-дни\nНН","Койко-дни\nДругие области","Возраст\nДо года","Койко-дни\nДо года"]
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
)
SELECT
    created_at AS "column_1",
    department AS "column_2",
    code AS "column_3",
    history AS "column_4",
    CASE WHEN residence = 'Село' THEN 1 END AS "column_5",
    CASE WHEN residence = 'Область' THEN 1 END AS "column_6",
    CASE WHEN residence = 'НН' THEN 1 END AS "column_7",
    CASE WHEN residence = 'Другие' THEN 1 END AS "column_8",
    CASE WHEN age = 'До месяца' THEN 1 END AS "column_9",
    CASE WHEN age = 'Менее года' THEN 1 END AS "column_10",
    CASE WHEN age = '1 год' THEN 1 END AS "column_11",
    CASE WHEN age = '2 года' THEN 1 END AS "column_12",
    CASE WHEN age = '3-6 лет' THEN 1 END AS "column_13",
    CASE WHEN age = '7+' THEN 1 END AS "column_14",
    NULL AS "column_15",
    CASE WHEN condition_value = 'Удовлетворительно' THEN 1 END AS "column_16",
    CASE WHEN condition_value = 'Средней тяжести' THEN 1 END AS "column_17",
    CASE WHEN condition_value = 'Тяжелое' THEN 1 END AS "column_18",
    CASE WHEN condition_value = 'Крайней тяжести' THEN 1 END AS "column_19",
    CASE WHEN admission = 'До 1 дня' THEN 1 END AS "column_20",
    CASE WHEN admission = '3 дня' THEN 1 END AS "column_21",
    CASE WHEN admission = '6 дней' THEN 1 END AS "column_22",
    CASE WHEN admission = '10 дней' THEN 1 END AS "column_23",
    CASE WHEN admission = 'Более 10 дней' THEN 1 END AS "column_24",
    CASE WHEN outcome = 'Выздоровление' THEN 1 END AS "column_25",
    CASE WHEN outcome = 'Улучшение' THEN 1 END AS "column_26",
    CASE WHEN outcome = 'Без перемен' THEN 1 END AS "column_27",
    CASE WHEN outcome = 'Ухудшение' THEN 1 END AS "column_28",
    CASE WHEN bed_days IS NOT NULL AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "column_29",
    NULL AS "column_30",
    CASE WHEN residence = 'Село' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "column_31",
    CASE WHEN residence = 'Область' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "column_32",
    CASE WHEN residence = 'НН' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "column_33",
    CASE WHEN residence = 'Другие' AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "column_34",
    CASE WHEN age IN ('До месяца', 'Менее года') THEN 1 END AS "column_35",
    CASE WHEN age IN ('До месяца', 'Менее года') AND bed_days <> '' THEN CAST(REPLACE(bed_days, ',', '.') AS REAL) END AS "column_36"
FROM answers
ORDER BY entry_id;
