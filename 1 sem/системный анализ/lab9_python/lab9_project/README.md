# ЛР № 9. СППР оценки кредитного риска
Учебные синтетические данные. Python 3.13.5.

## Запуск
1. Распаковать архив, перейти в каталог проекта.
2. `python -m pip install -r requirements.txt`
3. `python dss.py` — базовый расчёт, тесты, сценарии и чувствительность; сохраняет results.json. Тесты рассчитаны на исходный data.json.
4. `python dss.py data.json` — расчёт одного набора (JSON-вывод). Для собственного сценария скопировать data.json и изменить значения; передать путь к копии.
5. `jupyter notebook lab9_demo.ipynb` — открыть демонстрацию и выполнить Run All. Для повторного исполнения из терминала: `jupyter nbconvert --to notebook --execute --inplace lab9_demo.ipynb`.

В data.json: scores (1–5, все на максимум), pairwise (взаимно обратная матрица AHP), payoffs (баллы), probabilities (сумма 1), segments (PD, LGD, маржа, капитал — доли; min/max — млн руб.), limits (млн руб.), pd_cap, fcm_scenario, fcm_risk_warning. В fcm/ — факторы, связи, сценарии ЛР8. Модель статического кредитного плана находится в portfolio.py, когнитивная динамика — fcm_model.py, интеграция — dss.py. Результаты округлены только в интерфейсе. Случайные числа не используются. Статус review требует ручной проверки; no_solution и invalid не дают рекомендации. Никаких автоматических выдач.
