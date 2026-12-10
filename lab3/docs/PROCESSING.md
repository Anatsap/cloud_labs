# Обробка даних з черги (`PROCESSING`)

## 1. Схема потоку даних

```text
[Emulator]
    │  POST /ingest (JSON + x-api-key)
    ▼
[Function: ingest] ──(400 / 401 при помилці)──► [Відповідь клієнту]
    │  202 Accepted + message_id
    ▼
[Azure Service Bus Queue: sensor-readings]
    │  Service Bus Queue Trigger (maxConcurrentCalls = 8)
    ▼
[Function: process_reading]
    ├─► validate() + process() (диспетчер за sensor_type)
    ├─► PostgreSQL: вибірка попереднього нормального значення
    └─► PostgreSQL: INSERT ... ON CONFLICT DO NOTHING
         │
         └─► при винятку (після max_delivery_count = 3) ─► [Dead-Letter Queue]

Обрано один тригер-диспетчер (process_reading), який читає повідомлення з черги sensor-readings і передає їх у відповідний обробник за полем sensor_type (temperature, humidity, illuminance).

    Чому диспетчер на одну чергу, а не окремі функції/теми:

        У черзі sensor-readings використовується базовий сценарій доставки без складних фільтрів маршрутизації на рівні брокера, а process_reading має єдину точку входу для валідації, логування та запису в таблицю measurements.

        Один обробник простіше підтримувати на поточному етапі та економніше за кількістю воркерів/холодних стартів при помірному навантаженні (maxConcurrentCalls = 8).