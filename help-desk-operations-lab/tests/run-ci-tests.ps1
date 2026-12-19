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
