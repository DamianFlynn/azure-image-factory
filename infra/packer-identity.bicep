targetScope = 'resourceGroup'
@description('The retained gallery group is this deployment scope; the build group must already exist and be exclusive/empty.')
param buildResourceGroupName string
param location string
param galleryName string
param imageDefinitionName string
param identityName string
@description('Exact verified immutable image-publish environment subject; environment restricted to main.')
param githubOidcSubject string
param tags object = {}
@description('Only for the Windows dedicated group: permit the no-KeyVault Custom Script bootstrap extension.')
param windowsBootstrap bool = false

module identity 'br/public:avm/res/managed-identity/user-assigned-identity:0.6.0' = {
  name: '${deployment().name}-identity'
  params: {
    name: identityName
    location: location
    tags: tags
    enableTelemetry: false
    federatedIdentityCredentials: [{
      name: 'github-image-publish'
      issuer: 'https://token.actions.githubusercontent.com'
      audiences: ['api://AzureADTokenExchange']
      subject: githubOidcSubject
    }]
  }
}
resource definition 'Microsoft.Compute/galleries/images@2023-07-03' existing = {
  name: '${galleryName}/${imageDefinitionName}'
}
resource galleryRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: definition
  name: guid(definition.id, resourceId('Microsoft.ManagedIdentity/userAssignedIdentities', identityName), 'packer-version-writer')
  properties: {
    principalId: identity.outputs.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: resourceId('Microsoft.Authorization/roleDefinitions', guid(resourceGroup().id, galleryName, imageDefinitionName, 'versions'))
  }
}
module buildRole 'packer-build-role.bicep' = {
  scope: resourceGroup(buildResourceGroupName)
  name: '${deployment().name}-build-role'
  params: {
    principalId: identity.outputs.principalId
    identityResourceId: resourceId('Microsoft.ManagedIdentity/userAssignedIdentities', identityName)
    windowsBootstrap: windowsBootstrap
  }
}
output identityClientId string = identity.outputs.clientId
output identityPrincipalId string = identity.outputs.principalId
output identityResourceId string = identity.outputs.resourceId
output buildRoleId string = buildRole.outputs.roleDefinitionId
