targetScope = 'resourceGroup'
@description('Exact image version ID, never a latest alias.')
param imageVersionId string
@description('Existing NIC in the consumer resource group, with a restrictive NSG.')
param networkInterfaceId string
@description('New VM name.')
param name string
@description('Adopter selected Azure region, matching image replication.')
param location string
@description('Deployment administrator name.')
param adminUsername string = 'sysadmin'
@description('Administrator OpenSSH public key, not a private key.')
param sshPublicKey string
@description('Adopter chosen x64 Gen2-compatible size.')
param vmSize string

resource vm 'Microsoft.Compute/virtualMachines@2024-07-01' = {
  name: name
  location: location
  properties: {
    hardwareProfile: { vmSize: vmSize }
    diagnosticsProfile: { bootDiagnostics: { enabled: true } }
    storageProfile: {
      imageReference: { id: imageVersionId }
      osDisk: {
        name: '${name}-os'
        createOption: 'FromImage'
        deleteOption: 'Detach'
        managedDisk: { storageAccountType: 'Standard_LRS' }
      }
    }
    securityProfile: { securityType: 'Standard' }
    osProfile: {
      computerName: name
      adminUsername: adminUsername
      allowExtensionOperations: false
      linuxConfiguration: {
        disablePasswordAuthentication: true
        provisionVMAgent: true
        patchSettings: { assessmentMode: 'ImageDefault', patchMode: 'ImageDefault' }
        ssh: { publicKeys: [{ path: '/home/${adminUsername}/.ssh/authorized_keys', keyData: sshPublicKey }] }
      }
    }
    networkProfile: { networkInterfaces: [{ id: networkInterfaceId, properties: { primary: true, deleteOption: 'Detach' } }] }
  }
}
output vmId string = vm.id
