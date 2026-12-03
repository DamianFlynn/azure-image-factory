targetScope = 'resourceGroup'

@description('Azure region selected by the adopter.')
param location string
@description('Gallery name selected by the adopter.')
param galleryName string
@description('Image definition name; must agree with repository variables.')
param imageDefinitionName string
@description('Dedicated publishing managed identity name.')
param publishIdentityName string
@description('Actual GitHub OIDC subject for the image-publish environment; verify immutable subject settings.')
param githubOidcSubject string
@description('Image identifier publisher, not a credential.')
param imagePublisher string
@description('Image identifier offer.')
param imageOffer string = 'nixos'
@description('Image identifier SKU.')
param imageSku string = 'gen2'
@description('Optional adopter tags; none are prescribed.')
param tags object = {}

module gallery 'br/public:avm/res/compute/gallery:0.9.5' = {
  name: '${deployment().name}-gallery'
  params: {
    name: galleryName
    location: location
    tags: tags
    enableTelemetry: false
    // Omit sharingProfile: normal private RBAC needs no sharing feature.
  }
}
module publisher 'br/public:avm/res/managed-identity/user-assigned-identity:0.6.0' = {
  name: '${deployment().name}-identity'
  params: {
    name: publishIdentityName
    location: location
    tags: tags
    enableTelemetry: false
    federatedIdentityCredentials: [{
      name: 'github-image-publish'
      issuer: 'https://token.actions.githubusercontent.com'
      audiences: [ 'api://AzureADTokenExchange' ]
      subject: githubOidcSubject
    }]
  }
}
resource versionRole 'Microsoft.Authorization/roleDefinitions@2022-04-01' = {
  name: guid(resourceGroup().id, galleryName, imageDefinitionName, 'versions')
  properties: {
    roleName: '${galleryName}-${imageDefinitionName}-version-writer'
    type: 'CustomRole'
    description: 'Read definition and create immutable versions; no role or deletion rights.'
    assignableScopes: [ resourceGroup().id ]
    permissions: [{
      actions: [
        'Microsoft.Compute/galleries/images/read'
        'Microsoft.Compute/galleries/images/versions/read'
        'Microsoft.Compute/galleries/images/versions/write'
      ]
      notActions: []
      dataActions: []
      notDataActions: []
    }]
  }
}
module definition 'br/public:avm/res/compute/gallery/image:0.1.0' = {
  name: '${deployment().name}-definition'
  params: {
    name: imageDefinitionName
    galleryName: gallery.outputs.name
    location: location
    identifier: { publisher: imagePublisher, offer: imageOffer, sku: imageSku }
    osState: 'Generalized'
    osType: 'Linux'
    architecture: 'x64'
    hyperVGeneration: 'V2'
    securityType: 'Standard'
    isAcceleratedNetworkSupported: false
    isHibernateSupported: false
    tags: tags
    enableTelemetry: false
    roleAssignments: [{
      name: guid(resourceId('Microsoft.Compute/galleries/images', galleryName, imageDefinitionName), versionRole.id, resourceId('Microsoft.ManagedIdentity/userAssignedIdentities', publishIdentityName))
      principalId: publisher.outputs.principalId
      principalType: 'ServicePrincipal'
      roleDefinitionIdOrName: versionRole.id
    }]
  }
}
resource uploadRole 'Microsoft.Authorization/roleDefinitions@2022-04-01' = {
  name: guid(resourceGroup().id, publishIdentityName, 'upload')
  properties: {
    roleName: '${publishIdentityName}-disk-uploader'
    type: 'CustomRole'
    description: 'Temporary managed disk upload; affects every disk in this dedicated group.'
    assignableScopes: [ resourceGroup().id ]
    permissions: [{
      actions: [
        'Microsoft.Compute/disks/read'
        'Microsoft.Compute/disks/write'
        'Microsoft.Compute/disks/delete'
        'Microsoft.Compute/disks/beginGetAccess/action'
        'Microsoft.Compute/disks/endGetAccess/action'
      ]
      notActions: []
      dataActions: []
      notDataActions: []
    }]
  }
}
resource uploadAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(resourceGroup().id, publishIdentityName, 'upload-assignment')
  properties: {
    principalId: publisher.outputs.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: uploadRole.id
  }
}
output identityClientId string = publisher.outputs.clientId
output identityPrincipalId string = publisher.outputs.principalId
output identityResourceId string = publisher.outputs.resourceId
output imageDefinitionId string = definition.outputs.resourceId
output galleryId string = gallery.outputs.resourceId
