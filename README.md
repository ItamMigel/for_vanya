# Retention & Growth Lab for Food Delivery

## Что это за проект
Это воспроизводимый pet-project под продуктовую аналитику, собранный как полноценный кейс для собеседований. Он симулирует работу продуктового аналитика в food delivery-продукте: от генерации продуктовых данных и SQL-слоя до чтения retention, unit economics и A/B-эксперимента.

В текущей версии проект сфокусирован на сценарии:
- у нас проседает ранняя конверсия и D30 retention;
- команда запускает onboarding-эксперимент `onboarding_bundle_v1`;
- аналитик собирает readout, проверяет статистическую значимость, оценивает бизнес-эффект и принимает решение о rollout или no-launch.

## Что внутри
- `data_generator.py` — генерация синтетических данных с реалистичной продуктовой логикой:
  - acquisition channels;
  - lifecycle segments;
  - события приложения;
  - заказы, отмены, задержки, промо;
  - маркетинговые расходы;
  - A/B-эксперимент `control` vs `smart_feed_free_delivery`.
- `sql/01_create_schema.sql` — схема MySQL.
- `sql/02_load_data.sql` — загрузка CSV в MySQL через `LOAD DATA LOCAL INFILE`.
- `sql/03_retention_cohorts.sql` — корректный exact-day retention по когортам.
- `sql/04_experiment_readout.sql` — user-level readout по основному эксперименту.
- `sql/05_growth_accounting.sql` — unit economics и payback по acquisition channels.
- `run_analysis.py` — локальный Python-pipeline, который строит итоговый markdown-отчёт без зависимости от ноутбука.
- `src/` — ядро логики проекта: генератор, user-level marts и статистика.
- `reports/implementation_guide.md` — навигация по архитектуре проекта и подсказки для собеседований.

## Какие метрики покрыты
- `First order conversion D7`
- `Retention D1 / D7 / D14 / D30`
- `Orders per user 30d`
- `GMV 30d`
- `Discount burn 30d`
- `Contribution margin 30d`
- `Cancel rate`
- `Channel CAC`
- `30d margin payback`

## Быстрый старт
1. Создай окружение и установи зависимости:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

2. Сгенерируй данные:

```bash
python data_generator.py --num-users 40000 --seed 42
```

3. Построй Python-отчёт:

```bash
python run_analysis.py
```

После этого появится файл `reports/retention_growth_lab_report.md`.

## Как загрузить данные в MySQL
1. Выполни `sql/01_create_schema.sql`.
2. Открой `sql/02_load_data.sql`.
3. Подставь абсолютный путь в `@data_dir`.
4. Запусти загрузку с включённым `LOCAL INFILE`.
5. Выполни:
   - `sql/03_retention_cohorts.sql`
   - `sql/04_experiment_readout.sql`
   - `sql/05_growth_accounting.sql`

## Почему этот проект сильный для портфолио
- Он показывает не только SQL и графики, а полноценное продуктово-аналитическое мышление.
- В нём есть и продуктовые метрики, и статистика, и A/B-test readout, и бизнес-слой.
- Его удобно защищать на интервью как end-to-end кейс: проблема -> гипотеза -> эксперимент -> метрики -> решение.

## Что можно добавить дальше
- CUPED / стратификация и более продвинутый experimentation layer;
- churn scoring и next best action;
- causal-style анализ влияния delivery quality на retention;
- подписку с бесплатной доставкой и оценку LTV/payback.
