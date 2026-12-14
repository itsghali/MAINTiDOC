[CmdletBinding()]
param([Parameter(Mandatory = $true)][ValidatePattern('^[A-Z]$')][string]$Drive)

$ErrorActionPreference = 'Stop'
$result = [ordered]@{drive = $Drive; volume = $null; disk = $null; reliability = $null
    dirty_bit = $null; event_log = 'UNAVAILABLE'; events = @(); internal_free_bytes = $null}

try {
    $volume = Get-Volume -DriveLetter $Drive
    $result.volume = [ordered]@{unique_id = $volume.UniqueId; filesystem = [string]$volume.FileSystem
        health = [string]$volume.HealthStatus; operational = @($volume.OperationalStatus | ForEach-Object { [string]$_ })
        free_bytes = $volume.SizeRemaining; size_bytes = $volume.Size}
}
catch { $result.volume_probe_error = [string]$_.CategoryInfo.Category }

try {
    $result.internal_free_bytes = (Get-Volume -DriveLetter ($env:SystemDrive.TrimEnd(':'))).SizeRemaining
}
catch { $result.internal_space_error = [string]$_.CategoryInfo.Category }

try {
    $disk = Get-Partition -DriveLetter $Drive | Get-Disk
    $result.disk = [ordered]@{number = $disk.Number; device = $disk.FriendlyName; bus = [string]$disk.BusType
        health = [string]$disk.HealthStatus; operational = @($disk.OperationalStatus | ForEach-Object { [string]$_ })
        offline = $disk.IsOffline; size_bytes = $disk.Size}
    try {
        $counters = $disk | Get-StorageReliabilityCounter
        if ($counters) {
            $result.reliability = $counters | Select-Object Temperature,ReadErrorsTotal,ReadErrorsUncorrected,
                WriteErrorsTotal,WriteErrorsUncorrected,PowerOnHours
        }
    }
    catch { $result.reliability_probe_error = [string]$_.CategoryInfo.Category }
}
catch { $result.disk_probe_error = [string]$_.CategoryInfo.Category }

try {
    $winVolume = Get-CimInstance Win32_Volume -Filter ("DriveLetter='{0}:'" -f $Drive)
    if ($null -ne $winVolume.DirtyBitSet) { $result.dirty_bit = [bool]$winVolume.DirtyBitSet }
}
catch { $result.dirty_bit_probe_error = [string]$_.CategoryInfo.Category }

$eventIds = 7,11,15,51,55,57,98,129,140,153,157,219,225
$providers = '^(disk|Ntfs|exfat|storahci|stornvme|storport|UASPStor|USBSTOR|Microsoft-Windows-(Ntfs|Kernel-PnP|StorPort|Storage-ClassPnP|USB-.+))$'
try {
    Get-WinEvent -ListLog System -ErrorAction Stop | Out-Null
    try {
        $recent = Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date).AddDays(-3); Id=$eventIds} -MaxEvents 200
    }
    catch {
        if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') { throw }
        $recent = @()
    }
    $result.event_log = 'SYSTEM_FILTERED'
    $pattern = if ($null -ne $result.disk) { '(?i)\\Device\\Harddisk{0}(?!\d)' -f $result.disk.number } else { '(?!)' }
    $result.events = @($recent | Where-Object { $_.ProviderName -match $providers } | Select-Object -First 35 | ForEach-Object {
        [ordered]@{id = $_.Id; provider = $_.ProviderName; utc = $_.TimeCreated.ToUniversalTime().ToString('o')
            mentions_current_disk_number = [bool]($_.Message -match $pattern)}
    })
}
catch { $result.event_log_probe_error = [string]$_.CategoryInfo.Category }

ConvertTo-Json -InputObject $result -Depth 6 -Compress
