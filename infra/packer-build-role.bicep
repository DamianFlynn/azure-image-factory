targetScope = 'resourceGroup'
param principalId string
param identityResourceId string
@description('Windows no-KeyVault bootstrap needs only VM extension lifecycle; enable only in its dedicated build group.')
param windowsBootstrap bool = false

// No role management, storage, vault, gallery or subscription-wide permission.
resource role 'Microsoft.Authorization/roleDefinitions@2022-04-01' = {
  name: guid(resourceGroup().id, 'image-factory-packer-build-v1')
  properties: {
    roleName: '${resourceGroup().name}-packer-build'
    type: 'CustomRole'
    description: 'Packer temporary VM, disk, snapshot, network and deployment lifecycle in an exclusive build group.'
    assignableScopes: [resourceGroup().id]
    permissions: [{
      actions: concat([
        'Microsoft.Resources/subscriptions/resourceGroups/read'
        'Microsoft.Resources/subscriptions/resourcegroups/resources/read'
        'Microsoft.Resources/deployments/read'
        'Microsoft.Resources/deployments/write'
        'Microsoft.Resources/deployments/delete'
        'Microsoft.Resources/deployments/validate/action'
        'Microsoft.Resources/deployments/operations/read'
        'Microsoft.Resources/deployments/operationStatuses/read'
        'Microsoft.Compute/virtualMachines/read'
        'Microsoft.Compute/virtualMachines/write'
        'Microsoft.Compute/virtualMachines/delete'
        'Microsoft.Compute/virtualMachines/instanceView/read'
        'Microsoft.Compute/virtualMachines/powerOff/action'
        'Microsoft.Compute/virtualMachines/deallocate/action'
        'Microsoft.Compute/virtualMachines/generalize/action'
        'Microsoft.Compute/virtualMachines/capture/action'
        'Microsoft.Compute/disks/read'
        'Microsoft.Compute/disks/write'
        'Microsoft.Compute/disks/delete'
        'Microsoft.Compute/snapshots/read'
        'Microsoft.Compute/snapshots/write'
        'Microsoft.Compute/snapshots/delete'
        'Microsoft.Network/networkInterfaces/read'
        'Microsoft.Network/networkInterfaces/write'
        'Microsoft.Network/networkInterfaces/delete'
        'Microsoft.Network/networkInterfaces/join/action'
        'Microsoft.Network/virtualNetworks/read'
        'Microsoft.Network/virtualNetworks/write'
        'Microsoft.Network/virtualNetworks/delete'
        'Microsoft.Network/virtualNetworks/subnets/read'
        'Microsoft.Network/virtualNetworks/subnets/join/action'
        'Microsoft.Network/networkSecurityGroups/read'
        'Microsoft.Network/networkSecurityGroups/write'
        'Microsoft.Network/networkSecurityGroups/delete'
        'Microsoft.Network/networkSecurityGroups/join/action'
        'Microsoft.Network/publicIPAddresses/read'
        'Microsoft.Network/publicIPAddresses/write'
        'Microsoft.Network/publicIPAddresses/delete'
        'Microsoft.Network/publicIPAddresses/join/action'
      ], windowsBootstrap ? [
        'Microsoft.Compute/virtualMachines/extensions/read'
        'Microsoft.Compute/virtualMachines/extensions/write'
        'Microsoft.Compute/virtualMachines/extensions/delete'
      ] : [])
      notActions: []
      dataActions: []
      notDataActions: []
    }]
  }
}
resource assignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(resourceGroup().id, role.id, identityResourceId)
  properties: {
    principalId: principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: role.id
  }
}
output roleDefinitionId string = role.id
