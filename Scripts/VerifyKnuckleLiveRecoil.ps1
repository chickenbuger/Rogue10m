param(
    [Parameter(Mandatory)][ValidatePattern('^[A-Za-z][A-Za-z0-9_]{0,23}$')][string]$Label,
    [ValidateRange(30,900)][int]$TimeoutSeconds = 240,
    [string]$EngineRoot = 'D:\Program Files\UE_5.8',
    [switch]$LogicOnly,
    [switch]$SoftwareRender,
    [switch]$FinisherFall
)

$ErrorActionPreference = 'Stop'
if ($LogicOnly -and $SoftwareRender) { throw 'Choose either NullRHI or the software renderer.' }
$root = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path
$project = Join-Path $root 'Rogue10m.uproject'
$editor = Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor.exe'
$python = Join-Path $EngineRoot 'Engine\Binaries\ThirdParty\Python3\Win64\python.exe'
$output = Join-Path $root "tmp\KnuckleLiveRecoilQARuns\$Label"
if (Test-Path -LiteralPath $output) { throw "Use a fresh QA label. Existing evidence: $output" }
New-Item -ItemType Directory -Path $output | Out-Null
$log = Join-Path $output 'engine.log'

function Get-SaveHashes {
    $directory = Join-Path $root 'Saved\SaveGames'
    $hashes = @{}
    if (Test-Path -LiteralPath $directory) {
        Get-ChildItem -LiteralPath $directory -Recurse -File -Filter '*.sav' | ForEach-Object {
            $hashes[$_.FullName] = (Get-FileHash -LiteralPath $_.FullName).Hash
        }
    }
    return $hashes
}

$before = Get-SaveHashes
$commands = 't.MaxFPS 60,r.MotionBlurQuality 0,Rogue10m.TestKnuckleLiveRecoil'
if ($SoftwareRender) { $commands = 't.MaxFPS 60,r.MotionBlurQuality 0,r.ScreenPercentage 50,Rogue10m.TestKnuckleLiveRecoil' }
$arguments = @(
    ('"' + $project + '"'), '/Game/Rogue10m/Maps/StartHub', '-game',
    '-DisablePython', '-unattended', '-nosplash', '-nosound', '-NoLiveCoding', '-NoRemoteShaderCompile',
    '-language=en', '-locale=en-US', '-windowed', '-ForceRes', '-ResX=1280', '-ResY=720', '-RenderOffScreen',
    '-UseFixedTimeStep', '-FPS=60', ('-AbsLog="' + $log + '"'), ('-ExecCmds="' + $commands + '"'),
    "-RogueProfileSaveSlot=Rogue10m_Town_QA_LiveRecoil_$Label", "-RogueProgressionSavePrefix=Rogue10m_Progression_QA_LiveRecoil_$Label",
    "-RogueSkillKeySaveSlot=Rogue10m_Fighter_QA_LiveRecoil_$Label", "-RogueKnuckleRecoilLabel=$Label",
    ('-RogueKnuckleRecoilOutput="' + $output + '"')
)
if ($LogicOnly) { $arguments += @('-NullRHI', '-RogueKnuckleRecoilLogicOnly') }
else { $arguments += '-d3d11' }
if ($SoftwareRender) { $arguments += @('-AllowSoftwareRendering', '-graphicsadapter=1') }
if ($FinisherFall) { $arguments += '-RogueKnuckleFinisherFallQA' }
$marker = if ($FinisherFall) { 'RESULT=KNUCKLE_LIVE_FINISHER_FALL_PASSED failures=0' }
else { 'RESULT=KNUCKLE_LIVE_RECOIL_PASSED failures=0' }

$process = $null
$started = $null
try {
    $process = Start-Process -FilePath $editor -ArgumentList $arguments -WindowStyle Hidden -PassThru
    $started = $process.StartTime
    Write-Output "Live recoil QA PID=$($process.Id) log=$log"
    if (-not $process.WaitForExit($TimeoutSeconds * 1000)) { throw 'Live recoil QA timed out.' }
    $process.Refresh()
    $report = Join-Path $output 'log-check.json'
    & $python -B (Join-Path $PSScriptRoot 'CheckUnrealOutputLog.py') --log $log --after-line 0 --json-output $report
    $logCheck = $LASTEXITCODE
    if ($SoftwareRender) {
        $adapter = Select-String -LiteralPath $log -Pattern 'LogRHI:\s+Name:\s+Microsoft Basic Render Driver' | Select-Object -First 1
        if (-not $adapter) { throw 'This capture requires the software adapter.' }
        $errors = (Get-Content -LiteralPath $report -Raw | ConvertFrom-Json).new_errors
        if ($logCheck -eq 1 -and $errors.Count -eq 1 -and $errors[0].line -lt $adapter.LineNumber -and
            $errors[0].category -eq 'LogD3D11RHI' -and $errors[0].message.Trim() -eq 'Result failed with error 887A0004') {
            Write-Warning "Hardware probe failed before WARP startup. Preserved engine log line $($errors[0].line)."
            & $python -B (Join-Path $PSScriptRoot 'CheckUnrealOutputLog.py') --log $log --after-line $adapter.LineNumber --json-output (Join-Path $output 'post-adapter-log-check.json')
            $logCheck = $LASTEXITCODE
        }
    }
    if ($process.ExitCode -ne 0 -or $logCheck -ne 0 -or
        -not (Select-String -LiteralPath $log -SimpleMatch $marker -Quiet)) {
        throw "Live recoil QA failed. Exit=$($process.ExitCode) LogCheck=$logCheck Evidence=$output"
    }
    if (-not $LogicOnly) {
        $names = if ($FinisherFall) { @('azathor-finisher-frontal.png', 'azathor-finisher-orthogonal.png') }
        else { @('azathor-torso-recoil.png') }
        foreach ($name in $names) {
            $image = Join-Path $output $name
            $header = [IO.File]::ReadAllBytes($image)
            if ($header.Length -lt 24 -or [Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($header, 16)) -ne 1280 -or
                [Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($header, 20)) -ne 720) {
                throw "Capture should be a 1280x720 PNG: $image"
            }
        }
    }
} finally {
    if ($process -and -not $process.HasExited) {
        $owned = Get-Process -Id $process.Id -ErrorAction SilentlyContinue
        if ($owned -and $owned.StartTime -eq $started -and $owned.Path -eq $editor) {
            Stop-Process -InputObject $owned -Force
            $null = $process.WaitForExit(10000)
        }
    }
    $after = Get-SaveHashes
    foreach ($file in $before.Keys) {
        if (-not $after.ContainsKey($file) -or $before[$file] -ne $after[$file]) {
            throw "Existing save changed during QA: $file"
        }
    }
}
Get-Content -LiteralPath (Join-Path $output 'results.txt')
Write-Output "Live recoil evidence: $output"
