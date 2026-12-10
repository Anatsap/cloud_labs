resource "random_password" "db_password" {
  length  = 24
  special = false
}

resource "azurerm_postgresql_flexible_server" "db" {
  name                   = "${local.name}-pg"
  resource_group_name    = azurerm_resource_group.rg.name
  location               = azurerm_resource_group.rg.location
  version                = "16"
  administrator_login    = "iotadmin"
  administrator_password = random_password.db_password.result
  sku_name = "GP_Standard_D2s_v3"
  storage_mb             = 32768
  backup_retention_days  = 7

  public_network_access_enabled = true

  lifecycle {
    ignore_changes = [zone]
  }
}

resource "azurerm_postgresql_flexible_server_database" "iotdb" {
  name      = "iotdb"
  server_id = azurerm_postgresql_flexible_server.db.id
  charset   = "UTF8"
  collation = "en_US.utf8"
}

# Дозволяє підключення з ресурсів усередині Azure (включно з Function App)
resource "azurerm_postgresql_flexible_server_firewall_rule" "allow_azure" {
  name             = "AllowAzureServices"
  server_id        = azurerm_postgresql_flexible_server.db.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "0.0.0.0"
}

locals {
  database_url = "postgresql://${azurerm_postgresql_flexible_server.db.administrator_login}:${random_password.db_password.result}@${azurerm_postgresql_flexible_server.db.fqdn}:5432/${azurerm_postgresql_flexible_server_database.iotdb.name}?sslmode=require"
}