targetScope = 'subscription'

@description('New dedicated resource group name; review that it does not already exist.')
param name string
@description('Azure region selected by the adopter.')
param location string
@description('Optional adopter tags.')
param tags object = {}

resource group 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: name
  location: location
  tags: tags
}
output resourceGroupId string = group.id
