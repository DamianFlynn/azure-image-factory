// Compile-only fixture: two heterogeneous definitions, not an Azure deployment
// or a claim that the second OS has an implemented/qualified builder.
targetScope = 'resourceGroup'
module factory '../gallery.bicep' = {
  name: 'catalog-compile-test'
  params: {
    location: resourceGroup().location
    galleryName: 'example_gallery'
    publishIdentityName: 'example-publisher'
    githubOidcSubject: 'repo:example/factory:environment:image-publish'
    imageDefinitions: [
      {
        name: 'example-linux'
        publisher: 'example'
        offer: 'linux'
        sku: 'gen2'
        osType: 'Linux'
        osState: 'Generalized'
        architecture: 'x64'
        hyperVGeneration: 'V2'
        securityType: 'Standard'
        diskUploader: true
      }
      {
        name: 'example-windows'
        publisher: 'example'
        offer: 'windows'
        sku: 'gen2-tl'
        osType: 'Windows'
        osState: 'Generalized'
        architecture: 'x64'
        hyperVGeneration: 'V2'
        securityType: 'TrustedLaunch'
        diskUploader: false
      }
    ]
  }
}
