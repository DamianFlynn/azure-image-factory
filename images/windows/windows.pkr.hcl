packer {
  required_version = "= 1.16.3"
  required_plugins {
    azure = {
      version = "= 2.6.5"
      source  = "github.com/hashicorp/azure"
    }
  }
}

variable "subscription_id" { type = string }
variable "tenant_id" { type = string }
variable "client_id" { type = string }
variable "build_group" { type = string }
variable "gallery_group" { type = string }
variable "gallery_name" { type = string }
variable "definition" { type = string }
variable "location" { type = string }
variable "version" { type = string }
variable "source_commit" { type = string }
variable "build_prefix" { type = string }
variable "runner_cidr" { type = string }
variable "os_disk_gib" { type = number }
variable "base_publisher" { type = string }
variable "base_offer" { type = string }
variable "base_sku" { type = string }
variable "base_version" { type = string }
variable "deliberate_failure" {
  type    = bool
  default = false
}
variable "oidc_request_url" {
  type      = string
  sensitive = true
  default   = env("ACTIONS_ID_TOKEN_REQUEST_URL")
}
variable "oidc_request_token" {
  type      = string
  sensitive = true
  default   = env("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
}

source "azure-arm" "windows" {
  subscription_id    = var.subscription_id
  tenant_id          = var.tenant_id
  client_id          = var.client_id
  oidc_request_url   = var.oidc_request_url
  oidc_request_token = var.oidc_request_token

  build_resource_group_name    = var.build_group
  custom_resource_build_prefix = var.build_prefix
  temp_compute_name            = "${var.build_prefix}vm"
  vm_size                      = "Standard_D4s_v5"
  os_type                      = "Windows"
  os_disk_size_gb              = var.os_disk_gib
  image_publisher              = var.base_publisher
  image_offer                  = var.base_offer
  image_sku                    = var.base_sku
  image_version                = var.base_version
  communicator                 = "winrm"
  winrm_username               = "packer"
  winrm_use_ssl                = true
  winrm_insecure               = true
  winrm_timeout                = "15m"
  polling_duration_timeout     = "30m"
  shared_image_gallery_timeout = "30m"
  allowed_inbound_ip_addresses = [var.runner_cidr]
  skip_create_build_key_vault  = true
  // Standard Gen2 build; the destination retains only TrustedLaunchSupported,
  // not the base's confidential-computing capability. No TL/CVM VM is enabled.
  user_data     = base64encode(templatefile("bootstrap.ps1", { runner_cidr = var.runner_cidr }))
  custom_script = "powershell.exe -NoProfile -ExecutionPolicy Bypass -Command \"$data = Invoke-RestMethod -Headers @{Metadata='true'} -Uri 'http://169.254.169.254/metadata/instance/compute/userData?api-version=2021-01-01&format=text'; Invoke-Expression ([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($data)))\""

  shared_gallery_image_version_exclude_from_latest = true
  azure_tags = {
    "image-factory-temporary" = "true"
    "image-factory-build"     = var.build_prefix
  }
  shared_image_gallery_destination {
    subscription         = var.subscription_id
    resource_group       = var.gallery_group
    gallery_name         = var.gallery_name
    image_name           = var.definition
    image_version        = var.version
    storage_account_type = "Standard_LRS"
    target_region {
      name     = var.location
      replicas = 1
    }
  }
}

build {
  sources = ["source.azure-arm.windows"]
  provisioner "powershell" {
    environment_vars = ["FACTORY_VERSION=${var.version}", "FACTORY_COMMIT=${var.source_commit}", "FACTORY_DELIBERATE_FAILURE=${var.deliberate_failure}"]
    script           = "images/windows/baseline.ps1"
  }
  provisioner "powershell" {
    environment_vars = ["FACTORY_UPDATE_ROUND=1"]
    script           = "images/windows/updates.ps1"

    // WUA installation must run locally, not under a remote network logon.
    elevated_user     = "SYSTEM"
    elevated_password = ""
  }
  provisioner "windows-restart" {
    restart_timeout = "20m"
  }
  provisioner "powershell" {
    environment_vars = ["FACTORY_UPDATE_ROUND=2"]
    script           = "images/windows/updates.ps1"

    elevated_user     = "SYSTEM"
    elevated_password = ""
  }
  provisioner "windows-restart" {
    restart_timeout = "20m"
  }
  provisioner "powershell" {
    script      = "images/windows/sysprep.ps1"
    remote_path = "C:/Windows/Temp/factory-sysprep.ps1"
    skip_clean  = true
  }
}
