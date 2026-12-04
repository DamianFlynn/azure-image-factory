targetScope = 'resourceGroup'

@description('Azure region selected by the adopter.')
param location string
@description('Gallery name selected by the adopter.')
param galleryName string
@description('Append definitions without replacing an adopter existing gallery.')
param existingGallery bool = false
@description('Create the separate fixed-VHD publisher; disable for a definitions-only append stack.')
param manageDiskPublisher bool = true
type ImageDefinition = {
  name: string
  publisher: string
  offer: string
  sku: string
  osType: 'Linux' | 'Windows'
  osState: 'Generalized' | 'Specialized'
  architecture: 'x64' | 'Arm64'
  hyperVGeneration: 'V1' | 'V2'
  securityType: 'Standard' | 'TrustedLaunch' | 'TrustedLaunchSupported' | 'ConfidentialVM' | 'ConfidentialVMSupported'
  diskUploader: bool
  isAcceleratedNetworkSupported: bool?
  isHibernateSupported: bool?
}

@description('Generated from reviewed image specs by scripts/catalog.py parameters. Keep existing identifiers when migrating.')
@minLength(1)
param imageDefinitions ImageDefinition[]
@description('Dedicated publishing managed identity name.')
param publishIdentityName string
@description('Actual GitHub OIDC subject for the image-publish environment; verify immutable subject settings.')
param githubOidcSubject string
@description('Optional adopter tags; none are prescribed.')
param tags object = {}

module gallery 'br/public:avm/res/compute/gallery:0.9.5' = if (!existingGallery) {
  name: '${deployment().name}-gallery'
  params: {
    name: galleryName
    location: location
    tags: tags
    enableTelemetry: false
    // Omit sharingProfile: normal private RBAC needs no sharing feature.
  }
}
module publisher 'br/public:avm/res/managed-identity/user-assigned-identity:0.6.0' = if (manageDiskPublisher) {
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
resource versionRole 'Microsoft.Authorization/roleDefinitions@2022-04-01' = [for def in imageDefinitions: {
  name: guid(resourceGroup().id, galleryName, def.name, 'versions')
  properties: {
    roleName: '${galleryName}-${def.name}-version-writer'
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
}]
module definition 'br/public:avm/res/compute/gallery/image:0.1.0' = [for (def, i) in imageDefinitions: {
  // Keep the original bootstrap name; append stacks need bounded names because
  // deployment stacks add a suffix before this module name (ARM maximum: 64).
  name: existingGallery ? 'image-definition-${uniqueString(galleryName, def.name)}' : (i == 0 ? '${deployment().name}-definition' : '${deployment().name}-definition-${i}')
  params: {
    name: def.name
    galleryName: galleryName
    location: location
    identifier: { publisher: def.publisher, offer: def.offer, sku: def.sku }
    osState: def.osState
    osType: def.osType
    architecture: def.architecture
    hyperVGeneration: def.hyperVGeneration
    securityType: def.securityType
    isAcceleratedNetworkSupported: def.?isAcceleratedNetworkSupported ?? false
    isHibernateSupported: def.?isHibernateSupported ?? false
    tags: tags
    enableTelemetry: false
    // A direct-gallery builder must get its own identity in its builder bootstrap.
    roleAssignments: (def.diskUploader && manageDiskPublisher) ? [{
      name: guid(resourceId('Microsoft.Compute/galleries/images', galleryName, def.name), versionRole[i].id, resourceId('Microsoft.ManagedIdentity/userAssignedIdentities', publishIdentityName))
      principalId: publisher!.outputs.principalId
      principalType: 'ServicePrincipal'
      roleDefinitionIdOrName: versionRole[i].id
    }] : []
  }
  dependsOn: [gallery]
}]
resource uploadRole 'Microsoft.Authorization/roleDefinitions@2022-04-01' = if (manageDiskPublisher) {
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
resource uploadAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (manageDiskPublisher) {
  name: guid(resourceGroup().id, publishIdentityName, 'upload-assignment')
  properties: {
    principalId: publisher!.outputs.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: uploadRole!.id
  }
}
output identityClientId string = manageDiskPublisher ? publisher!.outputs.clientId : ''
output identityPrincipalId string = manageDiskPublisher ? publisher!.outputs.principalId : ''
output identityResourceId string = manageDiskPublisher ? publisher!.outputs.resourceId : ''
// Compatibility output for the original first definition; use the array for new clients.
output imageDefinitionId string = definition[0].outputs.resourceId
output imageDefinitionIds array = [for (def, i) in imageDefinitions: definition[i].outputs.resourceId]
output versionRoleIds array = [for (def, i) in imageDefinitions: versionRole[i].id]
output galleryId string = resourceId('Microsoft.Compute/galleries', galleryName)
