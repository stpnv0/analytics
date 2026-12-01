from generator.models import Airline, Airport

AIRPORTS = (
    Airport(1, "SVO", "Шереметьево", "Москва", "Россия", "Europe/Moscow", 55.973, 37.415),
    Airport(2, "LED", "Пулково", "Санкт-Петербург", "Россия", "Europe/Moscow", 59.800, 30.262),
    Airport(3, "AER", "Сочи", "Сочи", "Россия", "Europe/Moscow", 43.450, 39.957),
    Airport(4, "SVX", "Кольцово", "Екатеринбург", "Россия", "Asia/Yekaterinburg", 56.744, 60.803),
    Airport(5, "KZN", "Казань", "Казань", "Россия", "Europe/Moscow", 55.606, 49.279),
)
AIRLINES = (
    Airline(7, "SU", "Аэрофлот", "Россия"),
    Airline(8, "S7", "Сибирь", "Россия"),
    Airline(9, "U6", "Уральские авиалинии", "Россия"),
)
