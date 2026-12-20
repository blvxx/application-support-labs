$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$repoRoot = (Resolve-Path (Join-Path $projectRoot "..")).Path
$reportDirectory = Join-Path $projectRoot "test-results"
$reportPath = Join-Path $reportDirectory "help-desk-windows-junit.xml"
New-Item -ItemType Directory -Force -Path $reportDirectory | Out-Null

$results = [System.Collections.Generic.List[object]]::new()

function Invoke-CiCheck {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][scriptblock]$Action
    )

    $stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        & $Action
        $results.Add([pscustomobject]@{
            Name = $Name
            Passed = $true
            Duration = $stopwatch.Elapsed.TotalSeconds
            Message = ""
        })
        Write-Host "PASS: $Name"
    }
    catch {
        $results.Add([pscustomobject]@{
            Name = $Name
            Passed = $false
            Duration = $stopwatch.Elapsed.TotalSeconds
            Message = $_.Exception.Message
        })
        Write-Host "FAIL: $Name - $($_.Exception.Message)"
    }
}

Push-Location $repoRoot
try {
    Invoke-CiCheck -Name "embedded-ticket-simulator-javascript" -Action {
        $html = Get-Content "help-desk-operations-lab/ticket-simulator/index.html" -Raw
        $match = [regex]::Match($html, '(?s)<script>(.*?)</script>')
        if (-not $match.Success) {
            throw "Simulator script was not found."
        }
        $scriptPath = Join-Path $env:RUNNER_TEMP "ticket-simulator.js"
        Set-Content -LiteralPath $scriptPath -Value $match.Groups[1].Value -Encoding utf8
        node --check $scriptPath
        if ($LASTEXITCODE -ne 0) {
            throw "Node.js syntax check failed with exit code $LASTEXITCODE."
        }
    }

    Invoke-CiCheck -Name "powershell-diagnostic-script-parse" -Action {
        $path = "help-desk-operations-lab/scripts/collect_windows_diagnostics.ps1"
        $tokens = $null
        $errors = $null
        [System.Management.Automation.Language.Parser]::ParseFile(
            (Resolve-Path $path), [ref]$tokens, [ref]$errors
        ) | Out-Null
        if ($errors.Count -gt 0) {
            throw (($errors | ForEach-Object { $_.Message }) -join "; ")
        }
    }

    Invoke-CiCheck -Name "read-only-diagnostics-smoke" -Action {
        $output = Join-Path $env:RUNNER_TEMP "helpdesk-diagnostics-ci"
        & ./help-desk-operations-lab/scripts/collect_windows_diagnostics.ps1 -OutputDirectory $output
        if (-not $?) {
            throw "Diagnostics script returned an unsuccessful status."
        }
        $report = Get-ChildItem -LiteralPath $output -Filter "windows-diagnostics-*.txt" |
            Select-Object -First 1
        if (-not $report) {
            throw "Diagnostics report was not created."
        }
        $content = Get-Content -LiteralPath $report.FullName -Raw
        if ($content -notmatch "read-only local diagnostics") {
            throw "Expected read-only diagnostics marker was not found."
        }
    }
    Invoke-CiCheck -Name "mocked-targeted-dns-tcp-and-network-details" -Action {
        $scriptPath = (Resolve-Path "help-desk-operations-lab/scripts/collect_windows_diagnostics.ps1").Path
        $output = Join-Path $env:RUNNER_TEMP "helpdesk-targeted-diagnostics"

        function Get-CimInstance {
            [CmdletBinding()]
            param([string]$ClassName, [string]$Filter)
            switch ($ClassName) {
                "Win32_OperatingSystem" {
                    return [pscustomobject]@{
                        Caption = "Microsoft Windows Test"
                        Version = "10.0"
                        BuildNumber = "99999"
                        LastBootUpTime = "2026-12-20T08:00:00Z"
                    }
                }
                "Win32_LogicalDisk" {
                    return [pscustomobject]@{
                        DeviceID = "C:"
                        FreeSpace = 10GB
                        Size = 100GB
                    }
                }
                default { throw "Unexpected CIM class in test: $ClassName" }
            }
        }
        function Get-NetAdapter {
            [CmdletBinding()]
            param()
            return [pscustomobject]@{
                Name = "Mock Ethernet"
                Status = "Up"
                LinkSpeed = "1 Gbps"
            }
        }
        function Get-NetIPConfiguration {
            [CmdletBinding()]
            param()
            return [pscustomobject]@{
                InterfaceAlias = "Mock Ethernet"
                IPv4Address = @([pscustomobject]@{ IPAddress = "192.0.2.25" })
                IPv4DefaultGateway = @([pscustomobject]@{ NextHop = "192.0.2.1" })
                DNSServer = @([pscustomobject]@{ ServerAddresses = @("192.0.2.53") })
            }
        }
        function Resolve-DnsName {
            [CmdletBinding()]
            param([string]$Name)
            return [pscustomobject]@{
                Name = $Name
                Type = "A"
                IPAddress = "203.0.113.10"
            }
        }
        function Test-NetConnection {
            [CmdletBinding()]
            param([string]$ComputerName, [int]$Port, [ActionPreference]$WarningAction)
            return [pscustomobject]@{
                RemoteAddress = "203.0.113.10"
                TcpTestSucceeded = $true
            }
        }

        try {
            & $scriptPath -TargetHost "support.example.test" -TargetPort 8443 -IncludeNetworkDetails -OutputDirectory $output
            $reportFile = Get-ChildItem -LiteralPath $output -Filter "windows-diagnostics-*.txt" | Select-Object -First 1
            if (-not $reportFile) {
                throw "Targeted diagnostics did not create a report."
            }
            $report = Get-Content -LiteralPath $reportFile.FullName -Raw
            foreach ($expected in @(
                "support.example.test A 203.0.113.10",
                "TCP test succeeded: True",
                "IPv4: 192.0.2.25",
                "Gateway: 192.0.2.1",
                "DNS: 192.0.2.53"
            )) {
                if ($report -notmatch [regex]::Escape($expected)) {
                    throw "Expected mocked diagnostic output was missing: $expected"
                }
            }

            # A failed DNS lookup and closed TCP port must be represented as findings,
            # not terminate collection or trigger any recovery action.
            function Resolve-DnsName {
                [CmdletBinding()]
                param([string]$Name)
                throw "Synthetic DNS lookup failure"
            }
            function Test-NetConnection {
                [CmdletBinding()]
                param([string]$ComputerName, [int]$Port, [ActionPreference]$WarningAction)
                return [pscustomobject]@{
                    RemoteAddress = $null
                    TcpTestSucceeded = $false
                }
            }

            $failureOutput = Join-Path $env:RUNNER_TEMP "helpdesk-targeted-failures"
            & $scriptPath -TargetHost "missing.example.test" -TargetPort 8443 -OutputDirectory $failureOutput
            $failureFile = Get-ChildItem -LiteralPath $failureOutput -Filter "windows-diagnostics-*.txt" | Select-Object -First 1
            if (-not $failureFile) {
                throw "Diagnostics did not save a report after mocked network failures."
            }
            $failureReport = Get-Content -LiteralPath $failureFile.FullName -Raw
            if ($failureReport -notmatch "DNS lookup error: Synthetic DNS lookup failure") {
                throw "DNS failure was not captured in the diagnostic report."
            }
            if ($failureReport -notmatch "TCP test succeeded: False") {
                throw "TCP failure was not captured in the diagnostic report."
            }
        }
        finally {
            foreach ($functionName in @(
                "Get-CimInstance",
                "Get-NetAdapter",
                "Get-NetIPConfiguration",
                "Resolve-DnsName",
                "Test-NetConnection"
            )) {
                Remove-Item -Path ("Function:\\{0}" -f $functionName) -ErrorAction SilentlyContinue
            }
            Remove-Item -LiteralPath $output -Recurse -Force -ErrorAction SilentlyContinue
            $failureOutput = Join-Path $env:RUNNER_TEMP "helpdesk-targeted-failures"
            Remove-Item -LiteralPath $failureOutput -Recurse -Force -ErrorAction SilentlyContinue
        }
    }

    Invoke-CiCheck -Name "target-port-validation" -Action {
        $scriptPath = (Resolve-Path "help-desk-operations-lab/scripts/collect_windows_diagnostics.ps1").Path
        $output = Join-Path $env:RUNNER_TEMP "helpdesk-invalid-port"
        & pwsh -NoProfile -File $scriptPath -TargetHost "support.example.test" -TargetPort 70000 -OutputDirectory $output 2>$null
        $exitCode = $LASTEXITCODE
        if ($exitCode -eq 0) {
            throw "Out-of-range TCP port was not rejected."
        }
        if (Test-Path -LiteralPath $output) {
            throw "Output directory was created despite parameter validation failure."
        }
    }

}
finally {
    Pop-Location
}

$failed = @($results | Where-Object { -not $_.Passed }).Count
$document = New-Object System.Xml.XmlDocument
$root = $document.CreateElement("testsuite")
$root.SetAttribute("name", "help_desk_windows_diagnostics")
$root.SetAttribute("tests", [string]$results.Count)
$root.SetAttribute("failures", [string]$failed)
$root.SetAttribute("errors", "0")
$root.SetAttribute("skipped", "0")
$root.SetAttribute("time", [string](($results | Measure-Object -Property Duration -Sum).Sum))
[void]$document.AppendChild($root)

foreach ($result in $results) {
    $testcase = $document.CreateElement("testcase")
    $testcase.SetAttribute("classname", "help_desk_windows_diagnostics")
    $testcase.SetAttribute("name", $result.Name)
    $testcase.SetAttribute("time", [string]$result.Duration)
    if (-not $result.Passed) {
        $failure = $document.CreateElement("failure")
        $failure.SetAttribute("message", $result.Message)
        $failure.InnerText = $result.Message
        [void]$testcase.AppendChild($failure)
    }
    [void]$root.AppendChild($testcase)
}

$settings = New-Object System.Xml.XmlWriterSettings
$settings.Indent = $true
$settings.Encoding = New-Object System.Text.UTF8Encoding($false)
$writer = [System.Xml.XmlWriter]::Create($reportPath, $settings)
try {
    $document.Save($writer)
}
finally {
    $writer.Dispose()
}

Write-Host "JUnit report written to $reportPath ($($results.Count) checks, $failed failures)."
if ($failed -gt 0) {
    exit 1
}
