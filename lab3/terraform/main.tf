# Випадковий суфікс робить унікальними імена, які мають бути унікальними в усьому Azure
resource "random_string" "suffix" {
  length  = 5
  lower   = true
  upper   = false
  numeric = true
  special = false
}

locals {
  name = "${var.project}-${random_string.suffix.result}"
}

resource "azurerm_resource_group" "rg" {
  name     = "${var.project}-lab3-rg"
  location = var.region
}

# Ключ доступу до приймача (передається в заголовку x-api-key)
resource "random_password" "api_key" {
  length  = 32
  special = false
}

# Журнали функцій: Log Analytics + Application Insights
resource "azurerm_log_analytics_workspace" "law" {
  name                = "${local.name}-law"
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
}

resource "azurerm_application_insights" "ai" {
  name                = "${local.name}-ai"
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  application_type    = "web"
  workspace_id        = azurerm_log_analytics_workspace.law.id
}
