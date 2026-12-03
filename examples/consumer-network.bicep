targetScope = 'resourceGroup'
@description('Prefix for new disposable network resources.')
param prefix string
@description('Region matching the image replica and VM.')
param location string

resource nsg 'Microsoft.Network/networkSecurityGroups@2024-05-01' = {
  name: '${prefix}-nsg'
  location: location
  properties: {
    securityRules: [{
      name: 'deny-unsolicited-inbound'
      properties: {
        priority: 1100
        direction: 'Inbound'
        access: 'Deny'
        protocol: '*'
        sourcePortRange: '*'
        destinationPortRange: '*'
        sourceAddressPrefix: '*'
        destinationAddressPrefix: '*'
      }
    }]
  }
}
resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: '${prefix}-vnet'
  location: location
  properties: {
    addressSpace: { addressPrefixes: [ '10.80.0.0/24' ] }
    subnets: [{
      name: 'vm'
      properties: {
        addressPrefix: '10.80.0.0/27'
        defaultOutboundAccess: false
        networkSecurityGroup: { id: nsg.id }
      }
    }]
  }
}
resource publicIp 'Microsoft.Network/publicIPAddresses@2024-05-01' = {
  name: '${prefix}-pip'
  location: location
  sku: { name: 'Standard' }
  properties: { publicIPAllocationMethod: 'Static' }
}
resource nic 'Microsoft.Network/networkInterfaces@2024-05-01' = {
  name: '${prefix}-nic'
  location: location
  properties: {
    enableAcceleratedNetworking: false
    ipConfigurations: [{
      name: 'primary'
      properties: {
        primary: true
        privateIPAllocationMethod: 'Dynamic'
        subnet: { id: '${vnet.id}/subnets/vm' }
        publicIPAddress: { id: publicIp.id }
      }
    }]
  }
}
output networkInterfaceId string = nic.id
output publicIPAddress string = publicIp.properties.ipAddress
output networkSecurityGroupName string = nsg.name
