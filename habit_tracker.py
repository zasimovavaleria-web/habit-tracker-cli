import csv
import json
import math
from datetime import date, timedelta
from pathlib import Path
from collections.abc import Sequence

# Константы 
MINUTES_IN_HOUR = 60.0
MAX_WATER_GLASSES = 15
MAX_SPORT_MINUTES = 240
HISTORY_FILE = Path(__file__).parent / "history.json"
EXPORT_FILE = Path(__file__).parent / "habit_report.csv"

# Тип записи: (дата "ГГГГ-ММ-ДД", минуты спорта, стаканы воды, настроение)
Record = tuple[str, float, int, int]


def to_hours(minutes: float) -> float:
    """Переводит минуты активности в часы"""
    return minutes / MINUTES_IN_HOUR


def get_averages(records: Sequence[Record]) -> tuple[float, float, float]:
    """Считает средние показатели (часы спорта, стаканы воды, настроение)."""
    days_count = len(records)
    if days_count == 0:
        return 0.0, 0.0, 0.0

    avg_hours = sum(to_hours(r[1]) for r in records) / days_count
    avg_water = sum(r[2] for r in records) / days_count
    avg_mood = sum(r[3] for r in records) / days_count
    return avg_hours, avg_water, avg_mood


def evaluate_day(
        sport_hours: float,
        water_glasses: int,
        avg_sport: float, 
        avg_water: float,
 ) -> float:
    """Считает индекс продуктивности дня (в %) относительно вашей средней нормы."""
    if avg_sport > 0:
        sport_score = (sport_hours / avg_sport) * 50.0 
    else:
        sport_score = 50.0 if sport_hours > 0 else 0.0

    if avg_water > 0:
        water_score = (water_glasses / avg_water) * 50
    else:
        water_score = 50.0 if water_glasses >0 else 0.0

    return sport_score + water_score


def get_daily_advice(minutes: float, water: int, score: float) -> None:
    """Выводит персональные рекомендации на основе дневных показателей."""
    print("💡 Рекомендации на сегодня:")

    # 1. Совет по воде
    if water < 4:
        print(f"   • Недостаточное количество воды ({water} ст.). Постарайтесь выпить ещё пару стаканов перед сном.")

    # 2. Совет по спорту
    if minutes < 35:
        print(f"   • Активность менее 35 мин. ({minutes:.0f} мин.). Добавьте короткую разминку или прогулку.")

    # 3. Совет по общему проценту продуктивности
    if score < 70:
        print("   • Общий ритм: сегодня спокойный день для восстановления, завтра наверстаете!")
    elif score <= 110:
        print("   • Общий ритм: отличный баланс! Вы уверенно держите свою норму.")
    else:
        print("   • Общий ритм: мощный результат выше нормы! Не забудьте хорошо выспаться.")


def analyze_history(
    history: Sequence[Record],
    min_days: int = 3,
) -> tuple[float, float, float]:
    """Анализирует историю привычек за прошлые дни и возвращает средние показатели."""
    days_count = len(history)
    if days_count == 0:
        print("Предупреждение: история пуста, статистика недоступна!\n")
        return 0.0, 0.0, 0.0

    print(f"Анализирую историю за {days_count} дней...\n")
            

    if days_count < min_days:
        print("Предупреждение: мало данных для точной статистики!\n")

    # Цикл с накоплением результатов (+=)
    for day_num, (record_date, minutes, water, mood) in enumerate(history, start=1):
        hours = to_hours(minutes)
        print(
            f"День {day_num:2d} | [{record_date:<10}] | Спорт: {hours:4.1f} ч. | "
            f"Вода: {water:2d} ст. | Настроение: {mood}/10"
        )

    avg_hours, avg_water, avg_mood = get_averages(history)


    print("\nАнализ завершён!")
    print(
        f"Ваша средняя норма: спорт = {avg_hours:.1f} ч., "
        f"вода = {avg_water:.1f} ст., настроение = {avg_mood:.1f}/10"
    )
    print("-" * 78)

    return avg_hours, avg_water, avg_mood


def print_progress_chart(
    records: Sequence[Record],
    avg_sport: float,
    avg_water: float,
) -> None:
    """Строит текстовый столбчатый график продуктивности по дням."""
    if not records:
        print("Нет данных для построения графика.\n")
        return

    print("\n📊 График выполнения личной нормы (цель = 100%, [+] от 80%):")
    for record_date, minutes, water, _ in records:
        score = evaluate_day(to_hours(minutes), water, avg_sport, avg_water)
        # 1 деление шкалы = 5% нормы, максимум 25 делений(125%)
        bar_length = min(int(score // 5), 25)
        bar = "█" * bar_length
        mark ="[+]" if score >= 80 else "[-]"
        print(f"{record_date:<10} | {mark} {bar:<25} {score:5.1f}%")
    print()    


def calculate_streak(
    records: Sequence[Record],
    avg_sport: float,
    avg_water: float,
    min_score: float = 80.0,
) -> int:
    """Считает серию дней подряд без пропусков, когда продуктивность была не ниже min_score."""
    if not records:
        return 0
    
    streak = 0
    expected_date = date.today()

    # Идём с конца: разрешаем начать серию либо с сегодняшнего дня, либо со вчерашнего
    last_record_date = date.fromisoformat(records[-1][0])
    if (expected_date - last_record_date).days > 1:
        return 0
    expected_date = last_record_date

    for record_date_str, minutes, water, _ in reversed(records):
        current_date = date.fromisoformat(record_date_str)
        if current_date != expected_date:
            break

        score = evaluate_day(to_hours(minutes), water, avg_sport, avg_water)
        if score >= min_score:
            streak += 1
            expected_date -= timedelta(days=1)
        else:
            break

    return streak


def interactive_tracker(
        records: list[Record],
        avg_sport: float,
        avg_water: float,
        avg_mood: float,
) -> None:
    """Запускает интерактивный дневник привычек на каждый день."""
    streak = calculate_streak(records, avg_sport, avg_water)
    print(f"\nТрекер готов к работе (ваше среднее настроение: {avg_mood:.1f}/10).")
    print(f"🔥 Текущая ударная серия (от 80% нормы): {streak} дн.")
    print("Команды: 'stat' — полная статистика, 'chart' — график прогресса, 'export' — выгрузить в Excel (CSV),")
    print("         'del' — удалить последнюю запись, 'help или ?' — список доступных команд, 'q' — выход.")

    while True:
        try:
            raw_minutes = (
                input("\nСколько минут спорта было сегодня? ")
                .strip()
                .lower()
            )
            if raw_minutes == "q":
                print("Дневник закрыт. Отличного дня!")
                break

            if raw_minutes == "stat":
                print("\n--- Актуальная статистика ---")
                avg_sport, avg_water, avg_mood = analyze_history(records)
                streak = calculate_streak(records, avg_sport, avg_water)
                print(f"🔥 Ударная серия (от  80% нормы): {streak} дн.\n")
                continue

            if raw_minutes == "chart":
                print_progress_chart(records, avg_sport, avg_water)
                continue

            if raw_minutes == "export":
                export_to_csv(records, avg_sport, avg_water)
                continue

            if raw_minutes in {"help", "?"}:
                print("Доступные команды: stat, chart, export, del, q")
                continue

            if raw_minutes == "del":
                if not records:
                    print("История уже пуста. Удалять нечего.")
                else:
                    removed = records.pop()
                    save_history(records)
                    avg_sport, avg_water, avg_mood = get_averages(records)
                    streak = calculate_streak(records, avg_sport, avg_water)
                    print(
                        f"🗑️ Удалена запись за {removed[0]} "
                        f"(спорт: {removed[1]} мин., вода: {removed[2]} ст., настроение: {removed[3]}/10)."
                    )
                    print(f"🔥 Актуальная ударная серия: {streak} дн.")
                continue    

            # Заменяем запятую на точку и переводим минуты в часы
            minutes = float(raw_minutes.replace(",", "."))
            if not math.isfinite(minutes):
                print("Ошибка: введите обычное число.")
                continue

            water = int(input("Сколько стаканов воды выпили? ").strip())

            # Проверка на здравый смысл (защита от отрицательных чисел)
            if minutes < 0 or water < 0:
                print("Ошибка: минуты и стаканы не могут быть меньше нуля.")
                continue
            elif minutes > MAX_SPORT_MINUTES:
                print(f"Ошибка: количество минут спорта не может превышать {MAX_SPORT_MINUTES} в сутки.")
                continue
            elif water > MAX_WATER_GLASSES:
                print(f"Ошибка: количество стаканов воды не может превышать {MAX_WATER_GLASSES}.")
                continue

            today_hours = to_hours(minutes)
            score = evaluate_day(today_hours, water, avg_sport, avg_water)

            print(f"-> Активность за день: {today_hours:.1f} ч. и {water} ст. воды.")
            print(f"-> Выполнение вашей личной нормы: {score:.1f}%")
            get_daily_advice(minutes, water, score)

            mood_raw = input("Оцените настроение сегодня от 1 до 10 (или Enter, чтобы не сохранять): ").strip()
            if mood_raw:
                try:
                    mood = int(mood_raw)
                    if 1 <= mood <= 10:
                        today_str = date.today().isoformat()

                        # Проверяем, есть ли уже запись за сегодняшнюю дату
                        if records and records[-1][0] == today_str:
                            _, old_min, old_water, old_mood = records[-1]
                            print(
                                f"-> За {today_str} уже есть запись "
                                f"({old_min:.0f} мин., {old_water} ст., настроение {old_mood}/10)."
                            )
                            choice = input("Выберите действие: [1] Суммировать показатели, [2] Перезаписать: ").strip()
                            if choice == "1":
                                minutes += old_min
                                water += old_water
                                mood = round((old_mood + mood) / 2)
                                records[-1] = (today_str, minutes, water, mood)
                                print("-> Показатели за сегодня оъединены!")
                            else:
                                records[-1] = (today_str, minutes, water, mood)
                                print("-> Запись за сегодня перезаписана!")
                        else:
                            records.append((today_str, minutes, water, mood))
                            print(f"-> День ({today_str}) сохранён в history.json!")
                        
                        save_history(records)

                        # Пресчитываем средние нормы через общую функцию
                        days_count = len(records)
                        avg_sport, avg_water, avg_mood = get_averages(records)

                        print(
                            f"-> Новая средняя норма ({days_count} дн.): "
                            f"спорт = {avg_sport:.1f} ч., вода = {avg_water:.1f} ст., настроение = {avg_mood:.1f}/10"
                        )
                        streak = calculate_streak(records, avg_sport, avg_water)
                        print(f"-> 🔥 Ударная серия: {streak} дн.\n")
                    else:
                        print("-> Настроение должно быть от 1 до 10. Запись не сохранена.\n")
                except ValueError:
                    print("-> Введено не число. Запись не сохранена.\n")

        except ValueError:
            print("Ошибка ввода: введите корректные числа (например, 45 и 6).")
        except (KeyboardInterrupt, EOFError):
            print("\nРабота программы прервана пользователем.")
            break


def load_history(default_data: list[Record]) -> list[Record]:
    """Загружает историю из JSON-файла, при необходимости добавляя даты старым записям."""
    if not HISTORY_FILE.exists():
        save_history(default_data)
        return list(default_data)

    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
            raw_data = json.load(file)

            # Находим первую запись, у которой уже есть дата (если она есть)
        anchor_date = date.today()
        first_dated_idx = len(raw_data)
        for idx, item in enumerate(raw_data):
            if len(item) == 4:
                anchor_date = date.fromisoformat(str(item[0]))
                first_dated_idx = idx
                break

        loaded: list[Record] = []
        upgraded = False

        for idx, item in enumerate(raw_data):
            if len(item) == 4:
                loaded.append((str(item[0]), float(item[1]), int(item[2]), int(item[3])))
            elif len(item) == 3:
                # Вычисляем дату задним числом относительно первой известной даты
                days_before = first_dated_idx - idx
                assigned_date = (anchor_date - timedelta(days=days_before)).isoformat()
                loaded.append((assigned_date, float(item[0]), int(item[1]), int(item[2])))
                upgraded = True
            else:
                raise ValueError("Некорректная длина записи")

        # Если обновили старые записи — сразу сохраняем новый формат в history.json
        if upgraded:
            save_history(loaded)
        return loaded  
    except (json.JSONDecodeError, OSError, IndexError, ValueError, TypeError, KeyError):
        print ("Не удалось прочитать файл истории, использую базовые данные.\n")
        return list(default_data)


def save_history(records: list[Record]) -> None:
    """Сохраняет отсортированный по дате список записей в JSON-файл."""
    records.sort(key=lambda item: item[0])
    with open(HISTORY_FILE, "w", encoding="utf-8") as file:
        json.dump(records, file, ensure_ascii=False, indent=2)


def export_to_csv(
        records: Sequence[Record],
        avg_sport: float,
        avg_water: float,
) -> None:
    """Экспортирует историю привычек и статистику в CSV-файл для Excel."""
    if not records:
        print("История пуста — экспортировать нечего.\n")
        return

    try:
        with open(EXPORT_FILE, "w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file, delimiter=";")
            writer.writerow([
                "День",
                "Дата",
                "Спорт (мин)",
                "Спорт (ч.)",
                "Вода (ст.)",
                "Настроение (из 10)",
                "Выполнение нормы (%)",
            ])

            for day_num, (record_date, minutes, water, mood) in enumerate(records, start=1):
                hours = to_hours(minutes)
                score = evaluate_day(hours, water, avg_sport, avg_water)
                writer.writerow([
                    day_num,
                    record_date,
                    f"{minutes:.0f}",
                    f"{hours:.1f}",
                    water,
                    mood,
                    f"{score:.1f}",
                ])

        print(f"📁 Отчёт успешно экспортирован в файл:\n {EXPORT_FILE}\n")
    except OSError as error:
        print(f"Ошибка при сохранении отчёта (возможно, файл открыт в Excel): {error}\n")


if __name__== "__main__":
    today = date.today()
    # Формат: (дата, минуты спорта, стаканы воды, настроение)
    default_weekly_data: list[Record] = [
        ((today - timedelta(days=5)).isoformat(), 30.0, 5, 7),
        ((today - timedelta(days=4)).isoformat(), 60.0, 8, 9),
        ((today - timedelta(days=3)).isoformat(), 0.0, 4, 6),
        ((today - timedelta(days=2)).isoformat(), 48.0, 7, 8),
        ((today - timedelta(days=1)).isoformat(), 90.0, 9, 10),
    ]

    weekly_data = load_history(default_weekly_data)
    # Считаем средние нормы и передаём их в калькулятор через распаковку *
    averages = analyze_history(weekly_data)
    interactive_tracker(weekly_data, *averages)