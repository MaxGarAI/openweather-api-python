import sys
from OpenWeatherAPI import OpenWeatherAPI, CityNotFoundError, APIConnectionError, OpenWeatherAPIError

def test_api():
    print("=== Запуск тестов для OpenWeatherAPI ===")
    
    try:
        api = OpenWeatherAPI()
        print("[OK] Инициализация OpenWeatherAPI успешна.")
    except OpenWeatherAPIError as e:
        print(f"[FAIL] Ошибка инициализации API: {e}")
        sys.exit(1)

    city_name = "Zocca"
    
    # 1. Тестирование basic weather by city
    print(f"\n1. Получение базовой погоды для города: '{city_name}'...")
    try:
        basic_weather = api.get_weather_by_city(city_name, extended=False)
        print(f"[OK] Базовая погода:")
        print(f"     Город: {basic_weather['city']}, Страна: {basic_weather['country']}")
        print(f"     Температура: {basic_weather['temp']}°C, Ощущается как: {basic_weather['feels_like']}°C")
        print(f"     Описание: {basic_weather['description']}")
        print(f"     Влажность: {basic_weather['humidity']}%, Ветер: {basic_weather['wind_speed']} м/с")
    except OpenWeatherAPIError as e:
        print(f"[FAIL] Не удалось получить базовую погоду: {e}")

    # 2. Тестирование extended weather by city
    print(f"\n2. Получение расширенной погоды для города: '{city_name}'...")
    try:
        extended_weather = api.get_weather_by_city(city_name, extended=True)
        print(f"[OK] Расширенная погода:")
        print(f"     Город: {extended_weather['city']}, Страна: {extended_weather['country']}")
        print(f"     Восход: {extended_weather['sunrise']}, Закат: {extended_weather['sunset']}")
        print(f"     Давление: {extended_weather['pressure']} hPa")
        print(f"     Давление на уровне моря: {extended_weather['sea_level']} hPa")
        print(f"     Давление у земли: {extended_weather['grnd_level']} hPa")
        print(f"     Видимость: {extended_weather['visibility']} м")
        
        aq = extended_weather['air_quality']
        print(f"     Качество воздуха (AQI): {aq['aqi_index']} ({aq['aqi_label']})")
        print(f"     Анализ качества воздуха: {aq['human_summary']}")
        print(f"     Детали загрязнителей:")
        for pol, details in aq['pollutants'].items():
            if 'name' in details:
                print(f"       - {details['name']}: {details['value']} мкг/м3 (Статус: {details['status']})")
    except OpenWeatherAPIError as e:
        print(f"[FAIL] Не удалось получить расширенную погоду: {e}")

    # 3. Тестирование forecast by city
    print(f"\n3. Получение прогноза погоды для города: '{city_name}'...")
    try:
        forecast = api.get_forecast_by_city(city_name, extended=False)
        print(f"[OK] Прогноз погоды:")
        print(f"     Город: {forecast['city']}, Страна: {forecast['country']}")
        print(f"     Количество интервалов в прогнозе: {len(forecast['forecasts'])}")
        if forecast['forecasts']:
            first = forecast['forecasts'][0]
            print(f"     Первый интервал ({first['dt_txt']}): {first['temp']}°C, {first['description']}, pop: {first['pop']}")
    except OpenWeatherAPIError as e:
        print(f"[FAIL] Не удалось получить прогноз погоды: {e}")

    # 4. Тестирование get_weather_by_coordinates
    print(f"\n4. Получение погоды по координатам (Zocca - 44.34, 10.99)...")
    try:
        coord_weather = api.get_weather_by_coordinates(44.34, 10.99, extended=True)
        print(f"[OK] Погода по координатам:")
        print(f"     Город: {coord_weather['city']}, Страна: {coord_weather['country']}")
        print(f"     Температура: {coord_weather['temp']}°C, Анализ воздуха: {coord_weather['air_quality']['human_summary']}")
    except OpenWeatherAPIError as e:
        print(f"[FAIL] Не удалось получить погоду по координатам: {e}")

    # 5. Тестирование CityNotFoundError
    invalid_city = "SomeNonExistentCityName12345"
    print(f"\n5. Тестирование обработки ошибки для несуществующего города: '{invalid_city}'...")
    try:
        api.get_weather_by_city(invalid_city)
        print("[FAIL] Ошибка не была выброшена для несуществующего города.")
    except CityNotFoundError as e:
        print(f"[OK] Исключение CityNotFoundError успешно перехвачено: {e}")
    except OpenWeatherAPIError as e:
        print(f"[FAIL] Было выброшено базовое OpenWeatherAPIError вместо CityNotFoundError: {e}")
    except Exception as e:
        print(f"[FAIL] Выброшено непредвиденное исключение: {e}")

    # Закрытие сессии
    api.close()
    print("\n=== Тестирование завершено ===")

if __name__ == "__main__":
    test_api()
