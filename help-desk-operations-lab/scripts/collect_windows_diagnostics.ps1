[CmdletBinding()]
param(
    [Parameter()]
    [ValidateNotNullOrEmpty()]
    [string]$TargetHost,

    [Parameter()]
    [ValidateRange(1, 65535)]
    [int]$TargetPort = 443,

    [Parameter()]
    [switch]$IncludeNetworkDetails,

    [Parameter()]
    [string]$OutputDirectory = ".\diagnostics"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$report = [System.Collections.Generic.List[string]]::new()
$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"

function Add-Heading {
    param([string]$Value)
    $report.Add("")
    $report.Add("=== $Value ===")
}

function Add-Value {
    param(
        [string]$Label,
        [AllowNull()]
        [object]$Value
    )
    if ($null -eq $Value -or [string]::IsNullOrWhiteSpace([string]$Value)) {
        $report.Add(("{0}: unavailable" -f $Label))
    }
    else {
        $report.Add(("{0}: {1}" -f $Label, $Value))
    }
}

Add-Heading "Collection metadata"
Add-Value "Collected at" (Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz")
Add-Value "Computer" $env:COMPUTERNAME
$report.Add("Mode: read-only local diagnostics")
$report.Add("No settings, services, accounts, firewall rules or files were changed.")

Add-Heading "Operating system"
try {
    $os = Get-CimInstance -ClassName Win32_OperatingSystem
    Add-Value "Caption" $os.Caption
    Add-Value "Version" $os.Version
    Add-Value "Build" $os.BuildNumber
    Add-Value "Last boot" $os.LastBootUpTime
}
catch {
    Add-Value "Operating system query error" $_.Exception.Message
}

Add-Heading "Disk space"
try {
    Get-CimInstance -ClassName Win32_LogicalDisk -Filter "DriveType=3" |
        ForEach-Object {
            $freePercent = if ($_.Size -gt 0) {
                [math]::Round(100 * $_.FreeSpace / $_.Size, 1)
            } else { 0 }
            $report.Add(("{0}: {1:N1} GB free of {2:N1} GB ({3}% free)" -f
                $_.DeviceID, ($_.FreeSpace / 1GB), ($_.Size / 1GB), $freePercent))
        }
}
catch {
    Add-Value "Disk query error" $_.Exception.Message
}

Add-Heading "Network adapters"
try {
    Get-NetAdapter -ErrorAction Stop |
        Sort-Object -Property Name |
        ForEach-Object {
            $report.Add(("{0}: Status={1}; LinkSpeed={2}" -f
                $_.Name, $_.Status, $_.LinkSpeed))
        }
}
catch {
    Add-Value "Adapter query" "Get-NetAdapter unavailable or access denied"
}

if ($IncludeNetworkDetails) {
    Add-Heading "Network configuration (contains local network addresses)"
    try {
        Get-NetIPConfiguration -ErrorAction Stop |
            ForEach-Object {
                $report.Add(("Interface: {0}" -f $_.InterfaceAlias))
                Add-Value "IPv4" (@($_.IPv4Address | ForEach-Object { $_.IPAddress }) -join ", ")
                Add-Value "Gateway" (@($_.IPv4DefaultGateway | ForEach-Object { $_.NextHop }) -join ", ")
                Add-Value "DNS" (@($_.DNSServer | ForEach-Object { $_.ServerAddresses }) -join ", ")
            }
    }
    catch {
        Add-Value "Network configuration query error" $_.Exception.Message
    }
}
else {
    Add-Heading "Network configuration"
    $report.Add("Skipped. Use -IncludeNetworkDetails only when local IP, gateway and DNS details are required.")
}

if (-not [string]::IsNullOrWhiteSpace($TargetHost)) {
    Add-Heading ("DNS lookup: {0}" -f $TargetHost)
    try {
        Resolve-DnsName -Name $TargetHost -ErrorAction Stop |
            Select-Object -First 10 |
            ForEach-Object {
                $report.Add(("{0} {1} {2}" -f $_.Name, $_.Type, $_.IPAddress))
            }
    }
    catch {
        Add-Value "DNS lookup error" $_.Exception.Message
    }

    Add-Heading ("TCP connectivity: {0}:{1}" -f $TargetHost, $TargetPort)
    try {
        $connection = Test-NetConnection -ComputerName $TargetHost -Port $TargetPort -WarningAction SilentlyContinue
        Add-Value "Remote address" $connection.RemoteAddress
        Add-Value "TCP test succeeded" $connection.TcpTestSucceeded
    }
    catch {
        Add-Value "TCP test error" $_.Exception.Message
    }
}
else {
    Add-Heading "Target connectivity"
    $report.Add("Skipped. Supply -TargetHost and optionally -TargetPort to run DNS and TCP checks.")
}

Add-Heading "Privacy and handling"
$report.Add("This file is stored locally. Review it for hostnames, usernames or network details before sharing.")
$report.Add("The script does not upload the report or collect passwords, tokens, browser data or file contents.")

try {
    if (-not (Test-Path -LiteralPath $OutputDirectory)) {
        New-Item -ItemType Directory -Path $OutputDirectory -Force | Out-Null
    }
    $outputPath = Join-Path -Path $OutputDirectory -ChildPath "windows-diagnostics-$timestamp.txt"
    $report | Set-Content -LiteralPath $outputPath -Encoding UTF8
    Write-Output "Diagnostics saved locally: $outputPath"
}
catch {
    Write-Error "Could not write diagnostics report: $($_.Exception.Message)"
    exit 1
}
