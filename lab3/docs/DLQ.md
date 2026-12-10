# Черга недоставлених повідомлень (Dead-Letter Queue)

## 1. Налаштування черги та обробки

Для черги `sensor-readings` у просторі імен `iot-japm6-bus` (`servicebus.tf`) налаштовано механізм повторних спроб та автоматичне перенесення нерозібраних повідомлень у підчергу недоставлених повідомлень (`$DeadLetterQueue`):

```hcl
resource "azurerm_servicebus_queue" "readings" {
  name               = "sensor-readings"
  namespace_id       = azurerm_servicebus_namespace.bus.id
  max_delivery_count = 3
  lock_duration      = "PT1M"
}


Щоб перевірити роботу черги недоставлених повідомлень, було надіслано валідний за схемою запит на POST /ingest, який проходить базову перевірку на вході, але кидає помилку вже в обробнику process_reading (processing.py не підтримує одиницю вимірювання "unit": "R" для температури). Одразу після нього надіслано коректне повідомлення з іншого датчика.
# Некоректне для обробника повідомлення (unit="R")
curl -i -s -X POST "$INGEST_URL" \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{"sensor_id":"dlq-poison-1","sensor_type":"temperature","value":25.0,"unit":"R","location":{"lat":49.84,"lon":24.03},"measured_at":"2026-12-10T18:30:00Z"}'

# Нормальне повідомлення одразу після нього
curl -i -s -X POST "$INGEST_URL" \
  -H "Content-Type: application/json" \
  -H "x-api-key: $API_KEY" \
  -d '{"sensor_id":"dlq-healthy-1","sensor_type":"humidity","value":58.0,"unit":"%","location":{"lat":49.84,"lon":24.03},"measured_at":"2026-12-10T18:31:00Z"}'

  Active    DeadLetter
--------  ------------
0         2

Хто розбирає

    Під час розробки та тестування / захисту: розробник сервісу (автор рішення), який має доступ до Azure Portal / CLI, логів у Log Analytics / Application Insights та бази даних.

    У проді: черговий інженер / команда супроводу або SRE за сигналом моніторингу (наприклад, алерт при зростанні DeadLetterMessageCount > 0).

Як проводиться розбір

    Перевірити повідомлення в DLQ (Peek): у порталі Azure відкрити чергу sensor-readings -> Service Bus Explorer -> перемкнутися на Dead-letter і переглянути тіло повідомлення (sensor_id, sensor_type, value, unit, measured_at, message_id) та властивості (DeadLetterReason, DeadLetterErrorDescription, DeliveryCount).

    Подивитися причину падіння в логах: знайти відповідний message_id або sensor_id у Log Analytics / Application Insights, щоб уточнити помилку обробки.

    Виконати дію залежно від природи збою:

        Помилка в коді обробника або відсутня підтримка валідного формату: виправити код у processing.py, задеплоїти оновлення та перенадіслати повідомлення з DLQ назад в основну чергу sensor-readings (ідемпотентна вставка ON CONFLICT (sensor_id, measured_at) DO NOTHING захищає від дублів).

        Некоректні дані від датчика / клієнта: зафіксувати проблему для сторони джерела даних (прошивка/клієнт), за потреби посилити перевірку в validation.py на етапі /ingest та видалити отруйне повідомлення з DLQ після аналізу.