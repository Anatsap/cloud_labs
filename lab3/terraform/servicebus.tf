# Черга для потоку вимірювань (завдання 2)
resource "azurerm_servicebus_namespace" "bus" {
  name                = "${local.name}-bus"
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  sku                 = "Basic"
}

resource "azurerm_servicebus_queue" "readings" {
  name               = "sensor-readings"
  namespace_id       = azurerm_servicebus_namespace.bus.id
  max_delivery_count = 3      # після 3 невдалих спроб повідомлення піде в чергу недоставлених (бонус 5)
  lock_duration      = "PT1M" # скільки обробник "тримає" повідомлення, поки обробляє
}
