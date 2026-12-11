resource "azurerm_storage_account" "func" {
  name                     = "${var.project}${random_string.suffix.result}st"
  resource_group_name      = azurerm_resource_group.rg.name
  location                 = azurerm_resource_group.rg.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
}

resource "azurerm_storage_container" "package" {
  name                  = "app-package"
  storage_account_id    = azurerm_storage_account.func.id
  container_access_type = "private"
}

resource "azurerm_service_plan" "func" {
  name                = "${local.name}-plan"
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  os_type             = "Linux"
  sku_name            = "FC1"
}


  resource "azurerm_storage_table" "raw_measurements" {
  name                 = "rawmeasurements"
  storage_account_name = azurerm_storage_account.func.name
}

resource "azurerm_function_app_flex_consumption" "app" {
  name                = "${local.name}-func"
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  service_plan_id     = azurerm_service_plan.func.id

  storage_container_type      = "blobContainer"
  storage_container_endpoint  = "${azurerm_storage_account.func.primary_blob_endpoint}${azurerm_storage_container.package.name}"
  storage_authentication_type = "StorageAccountConnectionString"
  storage_access_key          = azurerm_storage_account.func.primary_access_key

  runtime_name           = "python"
  runtime_version        = var.runtime_version
  maximum_instance_count = 40   # верхня межа кількості одночасних екземплярів
  instance_memory_in_mb  = 2048

  site_config {}
  

  app_settings = {
    SERVICEBUS_CONNECTION                 = azurerm_servicebus_namespace.bus.default_primary_connection_string
    QUEUE_NAME                            = azurerm_servicebus_queue.readings.name
    INGEST_API_KEY                        = random_password.api_key.result
    APPLICATIONINSIGHTS_CONNECTION_STRING = azurerm_application_insights.ai.connection_string
    DATABASE_URL                          = local.database_url
    RAW_TABLE_CONNECTION = azurerm_storage_account.func.primary_connection_string
    RAW_TABLE_NAME       = azurerm_storage_table.raw_measurements.name
    STORAGE_ACCOUNT_NAME = azurerm_storage_account.func.name
    STORAGE_ACCOUNT_KEY  = azurerm_storage_account.func.primary_access_key
    IMAGES_CONTAINER     = azurerm_storage_container.images.name
  }
}

data "archive_file" "functions" {
  type        = "zip"
  source_dir  = "${path.module}/../functions"
  output_path = "${path.module}/functions.zip"
  excludes = [
    "local.settings.json",
    "test_validation.py",
    ".venv/**",
    "__pycache__/**",
    ".python_packages/**",
  ]
}


resource "terraform_data" "deploy_functions" {
  triggers_replace = [data.archive_file.functions.output_base64sha256]

  provisioner "local-exec" {
    command = "az functionapp deployment source config-zip --src ${data.archive_file.functions.output_path} --name ${azurerm_function_app_flex_consumption.app.name} --resource-group ${azurerm_resource_group.rg.name} --build-remote true"
  }
}

resource "azurerm_storage_container" "images" {
  name                  = "images"
  storage_account_id    = azurerm_storage_account.func.id
  container_access_type = "private"
}