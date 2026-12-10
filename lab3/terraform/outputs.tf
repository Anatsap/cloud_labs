output "ingest_url" {
  value = "https://${azurerm_function_app_flex_consumption.app.default_hostname}/ingest"
}

output "api_key" {
  value     = random_password.api_key.result
  sensitive = true
}

output "resource_group_name" {
  value = azurerm_resource_group.rg.name
}

output "function_app_name" {
  value = azurerm_function_app_flex_consumption.app.name
}

output "servicebus_namespace" {
  value = azurerm_servicebus_namespace.bus.name
}

output "queue_name" {
  value = azurerm_servicebus_queue.readings.name
}

output "history_url_template" {
  value = "https://${azurerm_function_app_flex_consumption.app.default_hostname}/sensors/{sensor_id}/history"
}

output "postgres_fqdn" {
  value = azurerm_postgresql_flexible_server.db.fqdn
}