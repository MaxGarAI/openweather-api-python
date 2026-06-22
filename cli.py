import sys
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

            mode = input("Показать расширенную информацию (с качеством воздуха)? (да/нет): ").strip().lower()
            extended = mode in ["да", "y", "yes", "+", "1"]

            print(f"\nЗапрос данных для города '{city}'...")
            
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
