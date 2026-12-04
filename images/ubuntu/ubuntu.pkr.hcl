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

source "azure-arm" "ubuntu" {
  subscription_id    = var.subscription_id
  tenant_id          = var.tenant_id
  client_id          = var.client_id
  oidc_request_url   = var.oidc_request_url
  oidc_request_token = var.oidc_request_token

  build_resource_group_name    = var.build_group
  custom_resource_build_prefix = var.build_prefix
  location                     = var.location
  vm_size                      = "Standard_D2s_v5"
  os_type                      = "Linux"
  os_disk_size_gb               = var.os_disk_gib
  image_publisher              = var.base_publisher
  image_offer                  = var.base_offer
  image_sku                    = var.base_sku
  image_version                = var.base_version
  communicator                 = "ssh"
  ssh_username                 = "packer"
  ssh_timeout                  = "8m"
  polling_duration_timeout     = "20m"
  shared_image_gallery_timeout = "30m"
  allowed_inbound_ip_addresses = [var.runner_cidr]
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
    exclude_from_latest  = true
    storage_account_type = "Standard_LRS"
    target_region {
      name                 = var.location
      replicas             = 1
      storage_account_type = "Standard_LRS"
    }
  }
}

build {
  sources = ["source.azure-arm.ubuntu"]
  provisioner "shell" {
    environment_vars = [
      "FACTORY_VERSION=${var.version}",
      "FACTORY_COMMIT=${var.source_commit}",
      "FACTORY_DELIBERATE_FAILURE=${var.deliberate_failure}"
    ]
    script = "images/ubuntu/baseline.sh"
  }
  provisioner "shell" {
    script = "images/ubuntu/deprovision.sh"
    // Deprovision removes the temporary account; do not reconnect afterwards.
    skip_clean = true
  }
}
