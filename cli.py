import sys
from collections import defaultdict
from datetime import datetime
from OpenWeatherAPI import OpenWeatherAPI, CityNotFoundError, OpenWeatherAPIError

def main():
    print("=" * 60)
    print("  Интерактивный погодный консольный клиент OpenWeatherAPI")
    print("=" * 60)
    print("Введите 'выход' или 'exit' для завершения работы.\n")

    try:
        api = OpenWeatherAPI()
    except OpenWeatherAPIError as e:
        print(f"Ошибка инициализации API: {e}")
        print("Убедитесь, что в файле .env указан корректный API_KEY.")
        sys.exit(1)

    while True:
        try:
            city = input("Введите название города: ").strip()
            if not city:
                continue
            if city.lower() in ["выход", "exit"]:
                print("Завершение работы. До свидания!")
                break

            action = input("Выберите режим (1 - Текущая погода, 2 - Прогноз на 5 дней): ").strip()
            if action not in ["1", "2"]:
                action = "1"

            mode = input("Показать расширенную информацию (с качеством воздуха)? (да/нет): ").strip().lower()
            extended = mode in ["да", "y", "yes", "+", "1"]

            print(f"\nЗапрос данных для города '{city}'...")
            
            if action == "1":
                # Текущая погода
                if extended:
                    data = api.get_weather_by_city(city, extended=True)
                    print("-" * 50)
                    print(f"Погода в {data['city']} ({data['country']}):")
                    print(f"  Температура: {data['temp']} °C (ощущается как {data['feels_like']} °C)")
                    print(f"  Макс: {data['temp_max']} °C, Мин: {data['temp_min']} °C")
                    print(f"  Описание: {data['description']}")
                    print(f"  Влажность: {data['humidity']}%")
                    print(f"  Ветер: {data['wind_speed']} м/с")
                    print(f"  Давление: {data['pressure']} hPa")
                    print(f"  Видимость: {data['visibility']} метров")
                    
                    aq = data['air_quality']
                    print(f"\nКачество воздуха: {aq['aqi_label']} (Индекс: {aq['aqi_index']}/5)")
                    print(f"  Анализ: {aq['human_summary']}")
                    print("  Детали загрязнителей:")
                    for pol, details in aq['pollutants'].items():
                        if 'name' in details:
                            print(f"    - {details['name']}: {details['value']} мкг/м3 (Статус: {details['status']})")
                    print("-" * 50)
                else:
                    data = api.get_weather_by_city(city, extended=False)
                    print("-" * 50)
                    print(f"Погода в {data['city']} ({data['country']}):")
                    print(f"  Температура: {data['temp']} °C (ощущается как {data['feels_like']} °C)")
                    print(f"  Описание: {data['description']}")
                    print(f"  Влажность: {data['humidity']}%")
                    print(f"  Ветер: {data['wind_speed']} м/с")
                    print("-" * 50)
            else:
                # Прогноз на 5 дней
                data = api.get_forecast_by_city(city, extended=extended)
                print("-" * 50)
                print(f"Прогноз погоды для {data['city']} ({data['country']}):")
                
                if extended and "air_quality" in data:
                    aq = data['air_quality']
                    print(f"Качество воздуха: {aq['aqi_label']} (Индекс: {aq['aqi_index']}/5)")
                    print(f"  Анализ: {aq['human_summary']}")
                    print("-" * 50)
                
                # Группировка прогнозов по датам
                forecasts_by_date = defaultdict(list)
                for f in data["forecasts"]:
                    date_str, time_str = f["dt_txt"].split(" ")
                    try:
                        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                        formatted_date = date_obj.strftime("%d.%m.%Y")
                    except ValueError:
                        formatted_date = date_str
                    forecasts_by_date[formatted_date].append((time_str[:5], f))

                for date_key, items in forecasts_by_date.items():
                    print(f"\n📅 {date_key}:")
                    for time_key, f_item in items:
                        pop_pct = int(f_item['pop'] * 100)
                        pop_str = f", Осадки: {pop_pct}%" if pop_pct > 0 else ""
                        print(f"  {time_key} | {f_item['temp']:>5} °C | {f_item['description']}{pop_str}")
                print("-" * 50)

        except CityNotFoundError:
            print(f"Ошибка: Город '{city}' не найден. Попробуйте еще раз.")
        except OpenWeatherAPIError as e:
            print(f"Ошибка API: {e}")
        except (KeyboardInterrupt, EOFError):
            print("\nЗавершение работы. До свидания!")
            break
        print()

    api.close()

if __name__ == "__main__":
    main()
