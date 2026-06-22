import os
from typing import Any, Dict, List, Optional, Tuple
import requests
from dotenv import load_dotenv

class OpenWeatherAPIError(Exception):
    """Базовое исключение для ошибок OpenWeatherAPI."""
    pass

class CityNotFoundError(OpenWeatherAPIError):
    """Исключение, выбрасываемое, если город не найден."""
    pass

class APIConnectionError(OpenWeatherAPIError):
    """Исключение, выбрасываемое при ошибках соединения с API или неверных HTTP-статусах."""
    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class OpenWeatherAPI:
    """
    Production-ready клиент для взаимодействия с OpenWeatherMap API.
    Поддерживает получение текущей погоды, прогноза на 5 дней и уровня загрязнения воздуха.
    """
    
    # Константы эндпоинтов API
    CURRENT_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
    FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
    AIR_POLLUTION_URL = "http://api.openweathermap.org/data/2.5/air_pollution"
    DIRECT_GEOCODING_URL = "http://api.openweathermap.org/geo/1.0/direct"
    REVERSE_GEOCODING_URL = "http://api.openweathermap.org/geo/1.0/reverse"
    
    # Константы для будущей масштабируемости
    UV_INDEX_URL = "https://api.openweathermap.org/data/2.5/uvi"
    HISTORICAL_URL = "https://api.openweathermap.org/data/2.5/onecall/timemachine"
    ALERTS_URL = "https://api.openweathermap.org/data/2.5/onecall"

    # Бизнес-логика загрязнения воздуха: пороговые значения (Good [0-X), Fair [X-Y), ...)
    POLLUTANT_THRESHOLDS = {
        "so2": [20, 80, 250, 350],
        "no2": [40, 70, 150, 200],
        "pm10": [20, 50, 100, 200],
        "pm2_5": [10, 25, 50, 75],
        "o3": [60, 100, 140, 180],
        "co": [4400, 9400, 12400, 15400]
    }

    POLLUTANT_NAMES = {
        "so2": "Диоксид серы (SO2)",
        "no2": "Диоксид азота (NO2)",
        "pm10": "Крупные взвешенные частицы (PM10)",
        "pm2_5": "Мелкодисперсные частицы (PM2.5)",
        "o3": "Озон (O3)",
        "co": "Угарный газ (CO)"
    }

    STATUS_LABELS = {
        1: "Отличное",
        2: "Приемлемое",
        3: "Умеренное",
        4: "Плохое",
        5: "Очень плохое"
    }

    def __init__(self, api_key: Optional[str] = None):
        """
        Инициализация клиента. Если api_key не передан, то он загружается из .env.
        """
        load_dotenv()
        self.api_key = api_key or os.getenv("API_KEY")
        if not self.api_key:
            raise OpenWeatherAPIError(
                "API-ключ не найден. Пожалуйста, передайте api_key или укажите его в .env как API_KEY."
            )
        self.session = requests.Session()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self) -> None:
        """Закрытие HTTP-сессии."""
        self.session.close()

    def _make_request(self, url: str, params: Dict[str, Any]) -> Any:
        """
        Выполняет HTTP-запрос к API с обработкой ошибок.
        """
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            status_code = e.response.status_code if e.response is not None else None
            if status_code == 404:
                raise CityNotFoundError(f"Ресурс не найден: {url}. Возможна ошибка в параметрах.")
            raise APIConnectionError(f"Ошибка API (HTTP {status_code}): {e}", status_code=status_code)
        except requests.exceptions.RequestException as e:
            raise APIConnectionError(f"Ошибка сетевого соединения: {e}")

    def _direct_geocode(self, city: str) -> Tuple[float, float]:
        """
        Получение географических координат (lat, lon) по названию города.
        """
        params = {
            "q": city,
            "limit": 1,
            "appid": self.api_key
        }
        data = self._make_request(self.DIRECT_GEOCODING_URL, params)
        if not data or not isinstance(data, list):
            raise CityNotFoundError(f"Город '{city}' не найден.")
        
        location = data[0]
        return float(location["lat"]), float(location["lon"])

    def _reverse_geocode(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Получение информации о локации по географическим координатам.
        """
        params = {
            "lat": lat,
            "lon": lon,
            "limit": 1,
            "appid": self.api_key
        }
        data = self._make_request(self.REVERSE_GEOCODING_URL, params)
        if not data or not isinstance(data, list):
            raise OpenWeatherAPIError(f"Не удалось получить информацию о локации для координат lat={lat}, lon={lon}.")
        return data[0]

    def _current_weather(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Запрос текущей погоды по координатам.
        """
        params = {
            "lat": lat,
            "lon": lon,
            "appid": self.api_key,
            "lang": "ru"
        }
        return self._make_request(self.CURRENT_WEATHER_URL, params)

    def _forecast_weather(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Запрос прогноза на 5 дней по координатам.
        """
        params = {
            "lat": lat,
            "lon": lon,
            "appid": self.api_key,
            "lang": "ru"
        }
        return self._make_request(self.FORECAST_URL, params)

    def _air_pollution(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Запрос загрязнения воздуха по координатам.
        """
        params = {
            "lat": lat,
            "lon": lon,
            "appid": self.api_key
        }
        return self._make_request(self.AIR_POLLUTION_URL, params)

    def _get_pollutant_status(self, key: str, value: float) -> Tuple[int, str]:
        """
        Определение категории уровня загрязнения для конкретного вещества.
        """
        limits = self.POLLUTANT_THRESHOLDS[key]
        if value < limits[0]:
            return 1, self.STATUS_LABELS[1]
        elif value < limits[1]:
            return 2, self.STATUS_LABELS[2]
        elif value < limits[2]:
            return 3, self.STATUS_LABELS[3]
        elif value < limits[3]:
            return 4, self.STATUS_LABELS[4]
        else:
            return 5, self.STATUS_LABELS[5]

    def _analyze_air_quality(self, air_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Анализ качества воздуха на основе концентраций загрязнителей.
        """
        if not air_data or not air_data.get("list"):
            raise OpenWeatherAPIError("Неверный формат данных качества воздуха.")

        item = air_data["list"][0]
        aqi_index = item.get("main", {}).get("aqi", 1)
        components = item.get("components", {})
        
        pollutant_details = {}
        exceeded_pollutants = []

        for key, val in components.items():
            if key in self.POLLUTANT_THRESHOLDS:
                status_code, status_name = self._get_pollutant_status(key, val)
                pollutant_details[key] = {
                    "name": self.POLLUTANT_NAMES[key],
                    "value": val,
                    "status": status_name,
                    "status_code": status_code,
                    "limit_good": self.POLLUTANT_THRESHOLDS[key][0]
                }
                # Если статус хуже чем Good (status_code > 1), значит вышел за норму
                if status_code > 1:
                    exceeded_pollutants.append(f"{self.POLLUTANT_NAMES[key]} ({val:.2f} мкг/м3)")
            else:
                pollutant_details[key] = {
                    "value": val
                }

        aqi_label = self.STATUS_LABELS.get(aqi_index, "Неизвестно")

        # Формирование summary
        if aqi_index == 1:
            human_summary = "Качество воздуха отличное. Все основные загрязнители в пределах нормы."
        elif aqi_index == 2:
            if exceeded_pollutants:
                pol_str = ", ".join(exceeded_pollutants)
                human_summary = f"Качество воздуха приемлемое. Обнаружено небольшое повышение загрязнителей: {pol_str}."
            else:
                human_summary = "Качество воздуха приемлемое. Все основные загрязнители находятся в пределах безопасной нормы."
        elif aqi_index == 3:
            pol_str = ", ".join(exceeded_pollutants) if exceeded_pollutants else "некоторых веществ"
            human_summary = f"Качество воздуха умеренное. Загрязнители {pol_str} превышают идеальные значения."
        elif aqi_index == 4:
            pol_str = ", ".join(exceeded_pollutants) if exceeded_pollutants else "некоторых веществ"
            human_summary = f"Качество воздуха плохое. {pol_str} выше нормы. Чувствительным группам следует сократить пребывание на открытом воздухе."
        else: # aqi_index == 5
            pol_str = ", ".join(exceeded_pollutants) if exceeded_pollutants else "основных веществ"
            human_summary = f"Качество воздуха очень плохое. Опасный уровень концентрации {pol_str}. Высокий риск для здоровья."

        return {
            "aqi_index": aqi_index,
            "aqi_label": aqi_label,
            "pollutants": pollutant_details,
            "human_summary": human_summary
        }

    def _format_basic_weather(self, current_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Форматирование базовой информации о погоде.
        """
        main = current_data.get("main", {})
        wind = current_data.get("wind", {})
        clouds = current_data.get("clouds", {})
        sys = current_data.get("sys", {})
        weather_list = current_data.get("weather", [{}])
        
        # Конвертация Кельвинов в Цельсии
        temp_k = main.get("temp", 273.15)
        feels_like_k = main.get("feels_like", 273.15)
        temp_min_k = main.get("temp_min", 273.15)
        temp_max_k = main.get("temp_max", 273.15)

        return {
            "city": current_data.get("name"),
            "country": sys.get("country"),
            "temp": round(temp_k - 273.15, 2),
            "feels_like": round(feels_like_k - 273.15, 2),
            "temp_min": round(temp_min_k - 273.15, 2),
            "temp_max": round(temp_max_k - 273.15, 2),
            "humidity": main.get("humidity"),
            "wind_speed": wind.get("speed"),
            "clouds": clouds.get("all"),
            "description": weather_list[0].get("description", "").capitalize() if weather_list else ""
        }

    def _format_extended_weather(self, current_data: Dict[str, Any], air_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Форматирование расширенной информации о погоде.
        """
        basic = self._format_basic_weather(current_data)
        main = current_data.get("main", {})
        sys = current_data.get("sys", {})

        extended = {
            **basic,
            "sunrise": sys.get("sunrise"),
            "sunset": sys.get("sunset"),
            "pressure": main.get("pressure"),
            "sea_level": main.get("sea_level"),
            "grnd_level": main.get("grnd_level"),
            "visibility": current_data.get("visibility"),
            "air_quality": air_analysis
        }
        return extended

    def _format_forecast_data(self, forecast_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Форматирование прогноза на 5 дней.
        """
        city_info = forecast_data.get("city", {})
        formatted_list = []

        for item in forecast_data.get("list", []):
            main = item.get("main", {})
            weather_list = item.get("weather", [{}])
            clouds = item.get("clouds", {})
            wind = item.get("wind", {})
            
            temp_k = main.get("temp", 273.15)

            formatted_item = {
                "dt_txt": item.get("dt_txt"),
                "temp": round(temp_k - 273.15, 2),
                "humidity": main.get("humidity"),
                "pressure": main.get("pressure"),
                "description": weather_list[0].get("description", "").capitalize() if weather_list else "",
                "clouds": clouds.get("all"),
                "wind_speed": wind.get("speed"),
                "pop": item.get("pop", 0.0)
            }
            formatted_list.append(formatted_item)

        return {
            "city": city_info.get("name"),
            "country": city_info.get("country"),
            "sunrise": city_info.get("sunrise"),
            "sunset": city_info.get("sunset"),
            "forecasts": formatted_list
        }

    # Публичные методы
    def get_weather_by_city(self, city: str, extended: bool = False) -> Dict[str, Any]:
        """
        Получение текущей погоды по названию города.
        """
        lat, lon = self._direct_geocode(city)
        return self.get_weather_by_coordinates(lat, lon, extended=extended)

    def get_forecast_by_city(self, city: str, extended: bool = False) -> Dict[str, Any]:
        """
        Получение прогноза погоды по названию города.
        """
        lat, lon = self._direct_geocode(city)
        forecast_data = self._forecast_weather(lat, lon)
        formatted_forecast = self._format_forecast_data(forecast_data)
        
        if extended:
            air_data = self._air_pollution(lat, lon)
            air_analysis = self._analyze_air_quality(air_data)
            formatted_forecast["air_quality"] = air_analysis
            
        return formatted_forecast

    def get_weather_by_coordinates(self, lat: float, lon: float, extended: bool = False) -> Dict[str, Any]:
        """
        Получение текущей погоды по географическим координатам.
        """
        current_data = self._current_weather(lat, lon)
        if extended:
            air_data = self._air_pollution(lat, lon)
            air_analysis = self._analyze_air_quality(air_data)
            return self._format_extended_weather(current_data, air_analysis)
        else:
            return self._format_basic_weather(current_data)

    # Методы-заглушки для будущей масштабируемости
    def get_uv_index(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Получение индекса ультрафиолетового излучения (задел на будущее).
        """
        # TODO: Реализовать в будущем с использованием UV_INDEX_URL
        raise NotImplementedError("Метод get_uv_index еще не реализован.")

    def get_historical_weather(self, lat: float, lon: float, dt: int) -> Dict[str, Any]:
        """
        Получение исторических погодных данных (задел на будущее).
        """
        # TODO: Реализовать в будущем с использованием HISTORICAL_URL
        raise NotImplementedError("Метод get_historical_weather еще не реализован.")

    def get_weather_alerts(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Получение предупреждений о погоде (задел на будущее).
        """
        # TODO: Реализовать в будущем с использованием ALERTS_URL
        raise NotImplementedError("Метод get_weather_alerts еще не реализован.")
