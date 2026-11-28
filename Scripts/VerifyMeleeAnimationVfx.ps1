param(
    [Parameter(Mandatory)][ValidatePattern('^[A-Za-z][A-Za-z0-9_]{0,23}$')][string]$Label,
    [ValidateSet('720p','1080p')][string]$Resolution = '720p',
    [ValidateRange(30,900)][int]$TimeoutSeconds = 330,
    [string]$EngineRoot = 'D:\Program Files\UE_5.8',
    [switch]$RequireAuthoredSword,
    [switch]$LogicOnly,
    [switch]$KnuckleVolume,
    [switch]$KnuckleComboStep,
    [switch]$KnuckleJabDischarge,
    [switch]$KnuckleFinisherRelease,
    [switch]$KnuckleFinisherImpact,
    [switch]$CapstoneBrace,
    [switch]$CapstoneBraceRender,
    [ValidateSet('HumanMale','HumanFemale','DwarfMale','DwarfFemale','OrcMale','OrcFemale')][string]$SwordEquipAppearance,
    [switch]$SwordEquipWalking,
    [switch]$SwordEquipMovingBoth,
    [switch]$BreakingKick,
    [switch]$ExpectAuthoredKick,
    [switch]$ShoulderBash,
    [switch]$ExpectAuthoredShoulder
)

$ErrorActionPreference = 'Stop'
if ($KnuckleFinisherImpact) { $KnuckleFinisherRelease = $true }
if ($KnuckleJabDischarge -and $LogicOnly) { throw 'Jab discharge verification requires rendered flight captures.' }
if ($KnuckleFinisherRelease -and $LogicOnly) { throw 'Finisher release verification requires rendered flight captures.' }
if ($KnuckleJabDischarge -or $KnuckleFinisherRelease) { $KnuckleComboStep = $true }
if ($CapstoneBraceRender -and $LogicOnly) { throw 'Capstone brace rendering requires D3D11.' }
if ($CapstoneBraceRender) { $CapstoneBrace = $true }
if ($KnuckleComboStep -and ($CapstoneBrace -or $RequireAuthoredSword)) { throw 'The Knuckle combo step requires the full volume fixture.' }
if ($KnuckleComboStep) { $KnuckleVolume = $true }
if ($CapstoneBrace -and $RequireAuthoredSword) { throw 'Choose a single fixture mode.' }
if ($SwordEquipAppearance -and ($CapstoneBrace -or $RequireAuthoredSword)) { throw 'Choose a single fixture mode.' }
if ($SwordEquipWalking -and -not $SwordEquipAppearance) { throw 'Choose the character profile for the walking test.' }
if ($SwordEquipMovingBoth -and -not $SwordEquipWalking) { throw 'Both moving transitions require the walking test.' }
if ($ExpectAuthoredKick -and -not $BreakingKick) { throw 'The authored kick gate requires the dedicated kick test.' }
if ($BreakingKick -and ($CapstoneBrace -or $SwordEquipAppearance -or $RequireAuthoredSword)) { throw 'Choose a single fixture mode.' }
if ($ExpectAuthoredShoulder -and -not $ShoulderBash) { throw 'The authored shoulder gate requires the dedicated shoulder test.' }
if ($ShoulderBash -and ($BreakingKick -or $CapstoneBrace -or $SwordEquipAppearance -or $RequireAuthoredSword)) { throw 'Choose a single fixture mode.' }
if ($KnuckleVolume -and ($BreakingKick -or $ShoulderBash -or $CapstoneBrace -or $SwordEquipAppearance)) { throw 'The Knuckle volume audit extends the default melee fixture.' }
$focusedKnuckle = $BreakingKick -or $ShoulderBash
$softwareRender = $CapstoneBraceRender -or (($focusedKnuckle -or $SwordEquipAppearance) -and -not $LogicOnly)
$projectRoot = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path
$projectFile = Join-Path $projectRoot 'Rogue10m.uproject'
$editor = Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor.exe'
$python = Join-Path $EngineRoot 'Engine\Binaries\ThirdParty\Python3\Win64\python.exe'
$output = Join-Path $projectRoot "tmp\MeleeVfxQARuns\$Label"
if (Test-Path -LiteralPath $output) { throw "Use a fresh QA label. Existing evidence: $output" }
New-Item -ItemType Directory -Path $output | Out-Null
$log = Join-Path $output 'engine.log'
$width, $height = if ($Resolution -eq '1080p') { 1920, 1080 } else { 1280, 720 }

function Get-SaveHashes {
    $saveRoot = Join-Path $projectRoot 'Saved\SaveGames'
    $hashes = @{}
    if (Test-Path -LiteralPath $saveRoot) {
        Get-ChildItem -LiteralPath $saveRoot -Recurse -File -Filter '*.sav' | ForEach-Object {
            $hashes[$_.FullName] = (Get-FileHash -LiteralPath $_.FullName).Hash
        }
    }
    return $hashes
}

$before = Get-SaveHashes
$exec = if ($softwareRender) { 't.MaxFPS 60,r.MotionBlurQuality 0,r.ScreenPercentage 50,Rogue10m.TestWeaponThirdPerson' }
else { 't.MaxFPS 60,Rogue10m.TestWeaponThirdPerson' }
$argsList = @(
    ('"' + $projectFile + '"'), '/Game/Rogue10m/Maps/StartHub',
    '-game', '-DisablePython', '-unattended', '-nosplash', '-nosound', '-NoLiveCoding', '-NoRemoteShaderCompile',
    '-language=en', '-locale=en-US', '-windowed', '-ForceRes', "-ResX=$width", "-ResY=$height", '-RenderOffScreen',
    ('-AbsLog="' + $log + '"'), "-RogueProfileSaveSlot=Rogue10m_Town_QA_MeleeVfx_$Label",
    "-RogueProgressionSavePrefix=Rogue10m_Progression_QA_MeleeVfx_$Label", "-RogueSkillKeySaveSlot=Rogue10m_Fighter_QA_MeleeVfx_$Label",
    "-RogueWeaponLabel=$Label", '-RogueMeleeVfxRun', ('-ExecCmds="' + $exec + '"')
)
if ($LogicOnly) { $argsList += @('-nullrhi', '-RogueMeleeVfxLogicOnly') }
else { $argsList += '-d3d11' }
if ($RequireAuthoredSword) { $argsList += '-RogueRequireAuthoredSword' }
if ($KnuckleVolume) { $argsList += '-RogueKnuckleVolumeQA' }
if ($KnuckleComboStep) { $argsList += '-RogueKnuckleComboStepQA' }
if ($KnuckleJabDischarge) { $argsList += '-RogueKnuckleJabDischargeQA' }
if ($KnuckleFinisherRelease) { $argsList += '-RogueKnuckleFinisherReleaseQA' }
if ($KnuckleFinisherImpact) { $argsList += '-RogueKnuckleFinisherImpactQA' }
if ($CapstoneBrace) { $argsList += '-RogueCapstoneBraceQA' }
if ($CapstoneBraceRender) { $argsList += '-RogueCapstoneBraceRender' }
if ($softwareRender) { $argsList += @('-AllowSoftwareRendering', '-graphicsadapter=1') }
if ($SwordEquipAppearance) { $argsList += "-RogueSwordEquipAppearance=$SwordEquipAppearance" }
if ($SwordEquipWalking) { $argsList += '-RogueSwordEquipWalking' }
if ($SwordEquipMovingBoth) { $argsList += '-RogueSwordEquipMovingBoth' }
if ($BreakingKick) { $argsList += '-RogueBreakingKickQA' }
if ($ExpectAuthoredKick) { $argsList += '-RogueBreakingKickAuthored' }
if ($ShoulderBash) { $argsList += '-RogueShoulderBashQA' }
if ($ExpectAuthoredShoulder) { $argsList += '-RogueShoulderBashAuthored' }

$process = $null
$started = $null
try {
    $process = Start-Process -FilePath $editor -ArgumentList $argsList -WindowStyle Hidden -PassThru
    $started = $process.StartTime
    Write-Output "Melee VFX QA PID=$($process.Id) log=$log"
    if (-not $process.WaitForExit($TimeoutSeconds * 1000)) { throw 'Melee VFX QA timed out.' }
    $process.Refresh()
    $logReport = Join-Path $output 'log-check.json'
    & $python -B (Join-Path $PSScriptRoot 'CheckUnrealOutputLog.py') --log $log --after-line 0 --json-output $logReport
    $logCheck = $LASTEXITCODE
    if ($softwareRender) {
        $adapter = Select-String -LiteralPath $log -Pattern 'LogRHI:\s+Name:\s+Microsoft Basic Render Driver' | Select-Object -First 1
        if (-not $adapter) { throw 'This capture requires the software adapter.' }
        $errors = (Get-Content -LiteralPath $logReport -Raw | ConvertFrom-Json).new_errors
        if ($logCheck -eq 1 -and $errors.Count -eq 1 -and $errors[0].line -lt $adapter.LineNumber -and
            $errors[0].category -eq 'LogD3D11RHI' -and $errors[0].message.Trim() -eq 'Result failed with error 887A0004') {
            Write-Warning "The hardware probe failed before WARP startup. Preserved engine log line $($errors[0].line) and the complete error report."
            & $python -B (Join-Path $PSScriptRoot 'CheckUnrealOutputLog.py') --log $log --after-line $adapter.LineNumber --json-output (Join-Path $output 'post-adapter-log-check.json')
            $logCheck = $LASTEXITCODE
        }
    }
    $result = if ($ShoulderBash) { 'SHOULDER_BASH' } elseif ($BreakingKick) { 'BREAKING_KICK' } elseif ($CapstoneBraceRender) { 'CAPSTONE_BRACE_RENDER' } elseif ($CapstoneBrace) { 'CAPSTONE_BRACE' }
    elseif ($KnuckleJabDischarge) { 'KNUCKLE_JAB_DISCHARGE' } elseif ($LogicOnly) { 'MELEE_VFX_LOGIC' } else { 'MELEE_VFX' }
    $expectedCases = if ($focusedKnuckle) { 1 } elseif ($CapstoneBraceRender) { 2 } elseif ($CapstoneBrace) { 4 } elseif ($KnuckleJabDischarge) { 18 } elseif ($KnuckleComboStep) { 17 } elseif ($KnuckleVolume) { 15 } else { 14 }
    if ($KnuckleFinisherRelease) { $expectedCases++ }
    $expected = if ($SwordEquipAppearance) { "RESULT=SWORD_EQUIP_POSE_PASSED appearance=$SwordEquipAppearance frames=88 failures=0" }
    else { "RESULT=${result}_PASSED completed=$expectedCases failures=0" }
    if ($process.ExitCode -ne 0 -or $logCheck -ne 0 -or -not (Select-String -LiteralPath $log -SimpleMatch $expected -Quiet)) {
        throw "Melee VFX runtime failed. Exit=$($process.ExitCode) LogCheck=$logCheck Evidence=$output"
    }

    if ($SwordEquipAppearance) {
        $rows = @(Import-Csv -LiteralPath (Join-Path $output 'sword-equip.csv'))
        $steps = @{ before_equip = 30; equipped = 31; unequipped = 69 }
        foreach ($stage in @('source','display')) {
            foreach ($phase in $steps.Keys) {
                if (-not ($rows | Where-Object { $_.stage -eq $stage -and $_.phase -eq $phase -and [int]$_.frame -eq $steps[$phase] })) {
                    throw "Missing pose evidence for $stage and $phase."
                }
            }
        }
        $culture = [Globalization.CultureInfo]::InvariantCulture
        $display = @{}
        foreach ($row in $rows | Where-Object stage -eq 'display') { $display["$($row.frame)/$($row.bone)"] = $row }
        foreach ($firstFrame in @(31,69)) {
            $largest = 0.0
            $handPeak = $footPeak = $anglePeak = 0.0
            $lastFrame = if ($SwordEquipMovingBoth) { $firstFrame + 8 } else { $firstFrame }
            foreach ($frame in $firstFrame..$lastFrame) {
                foreach ($bone in @('hand_l','hand_r','foot_l','foot_r')) {
                    $oldPose = $display["$($frame - 1)/$bone"]
                    $newPose = $display["$frame/$bone"]
                    if (-not $oldPose -or -not $newPose) { throw "Missing displayed $bone around frame $frame." }
                    $distanceSquared = 0.0
                    foreach ($axis in @('x','y','z')) {
                        $distanceSquared += [math]::Pow([double]::Parse($newPose.$axis, $culture) - [double]::Parse($oldPose.$axis, $culture), 2)
                    }
                    $distance = [math]::Sqrt($distanceSquared)
                    if ($frame -eq $firstFrame) { $largest = [math]::Max($largest,$distance); continue }
                    if ($bone.StartsWith('hand')) { $handPeak = [math]::Max($handPeak,$distance) }
                    else { $footPeak = [math]::Max($footPeak,$distance) }
                    $dot = 0.0
                    foreach ($axis in @('qx','qy','qz','qw')) {
                        $dot += [double]::Parse($oldPose.$axis,$culture) * [double]::Parse($newPose.$axis,$culture)
                    }
                    $anglePeak = [math]::Max($anglePeak,2 * [math]::Acos([math]::Min(1.0,[math]::Abs($dot))) * 180 / [math]::PI)
                }
            }
            $limit = if ($SwordEquipMovingBoth -or ($SwordEquipWalking -and $firstFrame -eq 69)) { 4.5 } else { 2.5 }
            if ($largest -gt $limit) { throw "Displayed transition at frame $firstFrame exceeded $limit cm ($largest cm)." }
            Write-Output ('Displayed transition at frame ' + $firstFrame + ' maximum=' + $largest.ToString('0.0000', $culture) + ' cm')
            if ($SwordEquipMovingBoth) {
                $footLimit = if ($SwordEquipAppearance.StartsWith('Dwarf')) { 12.0 } else { 16.5 }
                Write-Output ('Following 8 frames: wrist {0:F4} cm, foot {1:F4} cm, angle {2:F4} degrees' -f $handPeak,$footPeak,$anglePeak)
                if ($handPeak -lt 0.5 -or $footPeak -lt 0.5 -or $handPeak -gt 17.0 -or $footPeak -gt $footLimit -or $anglePeak -gt 24.0) {
                    throw "Displayed transition around frame $firstFrame lost live motion or exceeded the follow-through limits."
                }
            }
        }
        Write-Output $expected
        if ($LogicOnly) { return }
    }
    if ($BreakingKick) {
        Select-String -LiteralPath $log -Pattern 'BREAKING_KICK_CONTACT|RESULT=BREAKING_KICK' | ForEach-Object { $_.Line }
        if ($LogicOnly) { return }
    }
    if ($ShoulderBash) {
        $poses = @(Import-Csv -LiteralPath (Join-Path $output 'shoulder-bash-poses.csv'))
        $contactFrames = @($poses.frame | Select-Object -Unique)
        $bones = @('upperarm_r', 'hand_r', 'hand_l', 'foot_r', 'foot_l')
        if ($contactFrames.Count -ne 1 -or $poses.Count -ne 2 * $bones.Count) {
            throw 'Expected one first-damage frame and complete live shoulder poses.'
        }
        foreach ($mesh in @('manny','display')) {
            foreach ($bone in $bones) {
                if (@($poses | Where-Object { $_.mesh -eq $mesh -and $_.bone -eq $bone }).Count -ne 1) {
                    throw "Missing unique first-damage pose for $mesh $bone."
                }
            }
        }
        Select-String -LiteralPath $log -Pattern 'SHOULDER_BASH_CONTACT|RESULT=SHOULDER_BASH' | ForEach-Object { $_.Line }
        if ($LogicOnly) { return }
    }

    if ($CapstoneBrace -and -not $CapstoneBraceRender) {
        $evidence = @(Import-Csv -LiteralPath (Join-Path $output 'capstone-brace.csv'))
        foreach ($required in @('stock:release','brace:release','early:early_special',
            'pitch_cancel:pitch_zero','pitch_cancel:pitch_high','pitch_cancel:pitch_low','pitch_cancel:cancelled')) {
            $case, $phase = $required -split ':'
            if (-not ($evidence | Where-Object { $_.case -eq $case -and $_.phase -eq $phase })) {
                throw "Missing capstone sampling evidence for $required."
            }
        }
        Select-String -LiteralPath $log -Pattern 'CAPSTONE_BRACE (HOLD|FEET|DAMAGE|RELEASE)' | ForEach-Object { $_.Line }
        Write-Output "Capstone brace numerical gates passed using simulated RMB input. Evidence is under $output."
        return
    }

    $captures = @(Import-Csv -LiteralPath (Join-Path $output 'captures.csv'))
    $requests = @($captures | Where-Object event -eq 'request')
    $processed = @($captures | Where-Object event -eq 'processed')
    $expectedCaptures = if ($focusedKnuckle) { 3 } elseif ($SwordEquipMovingBoth) { 5 } elseif ($SwordEquipAppearance) { 4 } elseif ($CapstoneBraceRender) { 2 } elseif ($LogicOnly) { 0 } elseif ($KnuckleJabDischarge) { 63 } elseif ($KnuckleComboStep) { 59 } elseif ($KnuckleVolume) { 53 } else { 46 }
    if ($KnuckleFinisherRelease) { $expectedCaptures += 8 }
    if ($KnuckleFinisherImpact) { $expectedCaptures += 2 }
    if ($requests.Count -ne $expectedCaptures -or $processed.Count -ne $expectedCaptures -or
        ($expectedCaptures -gt 0 -and @($requests.file | Select-Object -Unique).Count -ne $expectedCaptures)) {
        throw "Expected $expectedCaptures unique requested and processed screenshots."
    }
    foreach ($capture in $processed) {
        if ([long]$capture.bytes -lt 1024 -or (Get-Item -LiteralPath $capture.file).Length -ne [long]$capture.bytes) {
            throw "Invalid rendered capture: $($capture.file)"
        }
    }
    if ($KnuckleComboStep) {
        $steps = @(Import-Csv -LiteralPath (Join-Path $output 'knuckle-combo-step.csv'))
        $stepCases = @('5', '6', '15', '16')
        if ($KnuckleJabDischarge) { $stepCases += '17' }
        foreach ($case in $stepCases) {
            if (@($steps | Where-Object case -eq $case).Count -lt 8) { throw "Missing travel and foot samples for combo step case $case." }
            $marker = @(Select-String -LiteralPath $log -SimpleMatch "KNUCKLE_STEP RESULT case=$case ")
            if ($marker.Count -ne 1) { throw "Missing unique combo step result for case $case." }
            Write-Output $marker[0].Line
        }
    }
    if ($KnuckleVolume -and -not $LogicOnly) {
        $flightSamples = @($processed | Where-Object phase -eq 'launch_in_flight')
        $flightSkills = @('DA_Attack_Knuckle_Primary01','DA_Attack_Knuckle_Primary02','DA_Attack_Knuckle_Primary03','DA_Attack_Knuckle_Primary02_Outside')
        if ($KnuckleJabDischarge) { $flightSkills += 'DA_Attack_Knuckle_Primary01_ForwardOutside' }
        foreach ($skill in $flightSkills) {
            $sample = @($flightSamples | Where-Object skill -eq $skill)
            if ($sample.Count -ne 1) { throw "Expected one mid-flight launch capture for $skill." }
            Write-Output $sample[0].file
        }
    }
    if ($KnuckleJabDischarge) {
        $launches = @(Import-Csv -LiteralPath (Join-Path $output 'knuckle-jab-discharge.csv'))
        $hit = @($launches | Where-Object case -eq '5')
        $miss = @($launches | Where-Object case -eq '17')
        if ($launches.Count -ne 2 -or $hit.Count -ne 1 -or $miss.Count -ne 1 -or
            $hit[0].target_overlap -ne '1' -or $hit[0].damage_pulses -ne '1' -or
            $miss[0].target_overlap -ne '0' -or $miss[0].damage_pulses -ne '0' -or
            $hit[0].active_launch_asset -ne $miss[0].active_launch_asset) {
            throw 'Expected one matched release for a real Jab hit and a direct forward miss outside the query.'
        }
        foreach ($launch in $launches) {
            $age = [double]$launch.actual_sim_age_s
            $request = @($requests | Where-Object { $_.file -eq $launch.file -and $_.fixture_frame -eq $launch.frame })
            if ($age -lt .080 -or $age -gt .105 -or $request.Count -ne 1) {
                throw "Missing timed Jab launch evidence for case $($launch.case)."
            }
        }
    }
    if ($KnuckleFinisherRelease) {
        $missCase = if ($KnuckleJabDischarge) { 18 } else { 17 }
        $checks = @(
            @{ Case = 7; Miss = 0; Damage = 6; Impact = 1; Phase = 'launch_finisher_in_flight'; OrbitPhase = 'finisher_orbit_peak'; AftermathPhase = 'finisher_aftermath'; AftermathAnchor = 'sixth_damage' },
            @{ Case = $missCase; Miss = 1; Damage = 0; Impact = 0; Phase = 'launch_finisher_miss_in_flight'; OrbitPhase = 'finisher_orbit_miss_peak'; AftermathPhase = 'finisher_miss_aftermath'; AftermathAnchor = 'last_launch' }
        )
        foreach ($check in $checks) {
            $capture = @($processed | Where-Object phase -eq $check.Phase)
            $marker = "KNUCKLE_FINISHER_RELEASE case=$($check.Case) miss=$($check.Miss) base_launches=5 final_launches=1 damage_pulses=$($check.Damage) impact=$($check.Impact) ground_wake=$($check.Impact)"
            $resultLine = @(Select-String -LiteralPath $log -SimpleMatch $marker)
            if ($capture.Count -ne 1 -or $resultLine.Count -ne 1 -or
                $resultLine[0].Line -notmatch 'age=(?<age>\d+\.\d+) asset=\S*NS_KnuckleEnergy_FlurryFinisherLaunch\b' -or
                [double]$Matches.age -lt .045 -or [double]$Matches.age -gt .095) {
                throw "Missing terminal Flurry release evidence for case $($check.Case)."
            }
            Write-Output $resultLine[0].Line
            Write-Output $capture[0].file
            $orbitCapture = @($processed | Where-Object phase -eq $check.OrbitPhase)
            $orbitMarker = "KNUCKLE_FINISHER_ORBIT case=$($check.Case) miss=$($check.Miss) "
            $orbitLine = @(Select-String -LiteralPath $log -SimpleMatch $orbitMarker)
            if ($orbitCapture.Count -ne 1 -or $orbitLine.Count -ne 1 -or
                $orbitLine[0].Line -notmatch 'peak_elapsed=(?<peak>\d+\.\d+) peak_triangles=[1-9]\d* flight_empty=1' -or
                [double]$Matches.peak -lt 1.22 -or [double]$Matches.peak -gt 1.30) {
                throw "Missing timed Flurry orbit and cleanup evidence for case $($check.Case)."
            }
            Write-Output $orbitLine[0].Line
            Write-Output $orbitCapture[0].file
            if ($KnuckleFinisherImpact) {
                $baseImpactCount = if ($check.Miss) { 0 } else { 5 }
                $impactMarker = "KNUCKLE_FINISHER_IMPACT case=$($check.Case) miss=$($check.Miss) base_impacts=$baseImpactCount final_impacts=$($check.Impact) "
                $impactLine = @(Select-String -LiteralPath $log -SimpleMatch $impactMarker)
                if ($impactLine.Count -ne 1 -or
                    $impactLine[0].Line -notmatch 'capture_age=(?<impactAge>-?\d+\.\d+) asset=\S*NS_KnuckleEnergy_FlurryFinisherImpact\b' -or
                    ($check.Miss -and [double]$Matches.impactAge -ge 0) -or
                    (-not $check.Miss -and [double]$Matches.impactAge -le 0)) {
                    throw "Missing dedicated Flurry impact evidence for case $($check.Case)."
                }
                Write-Output $impactLine[0].Line
                $hazeMarker = "KNUCKLE_FINISHER_GROUND_HAZE case=$($check.Case) miss=$($check.Miss) "
                $hazeLine = @(Select-String -LiteralPath $log -SimpleMatch $hazeMarker)
                if ($hazeLine.Count -ne 1 -or
                    $hazeLine[0].Line -notmatch 'peak_sites=(?<sites>\d+) first_after_sixth=(?<delay>-?\d+\.\d+) remaining=0\s*$' -or
                    ($check.Miss -and ([int]$Matches.sites -ne 0 -or [double]$Matches.delay -ge 0)) -or
                    (-not $check.Miss -and ([int]$Matches.sites -le 0 -or [double]$Matches.delay -le 0))) {
                    throw "Missing Flurry ground haze timing and cleanup evidence for case $($check.Case)."
                }
                $aftermathRequest = @($requests | Where-Object phase -eq $check.AftermathPhase)
                $aftermathCapture = @($processed | Where-Object phase -eq $check.AftermathPhase)
                $aftermathMarker = "KNUCKLE_FINISHER_AFTERMATH case=$($check.Case) miss=$($check.Miss) anchor=$($check.AftermathAnchor) "
                $aftermathLine = @(Select-String -LiteralPath $log -SimpleMatch $aftermathMarker)
                if ($aftermathRequest.Count -ne 1 -or $aftermathCapture.Count -ne 1 -or $aftermathLine.Count -ne 1 -or
                    $aftermathLine[0].Line -notmatch 'frame=(?<frame>\d+) elapsed=(?<elapsed>\d+\.\d+) active_sites=(?<sites>\d+) filament_triangles=(?<triangles>\d+)\s*$' -or
                    $aftermathRequest[0].file -ne $aftermathCapture[0].file -or
                    [int]$aftermathRequest[0].fixture_frame -ne [int]$Matches.frame -or
                    [double]$Matches.elapsed -lt .20 -or [double]$Matches.elapsed -gt .25 -or
                    ($check.Miss -and ([int]$Matches.sites -ne 0 -or [int]$Matches.triangles -ne 0)) -or
                    (-not $check.Miss -and ([int]$Matches.sites -le 0 -or [int]$Matches.triangles -le 0))) {
                    throw "Missing timed Flurry aftermath capture for case $($check.Case)."
                }
                $filamentMarker = "KNUCKLE_FINISHER_GROUND_FILAMENTS case=$($check.Case) miss=$($check.Miss) "
                $filamentLine = @(Select-String -LiteralPath $log -SimpleMatch $filamentMarker)
                if ($filamentLine.Count -ne 1 -or $filamentLine[0].Line -notmatch 'remaining_indices=0\s*$') {
                    throw "Missing Flurry ground filament cleanup evidence for case $($check.Case)."
                }
                Write-Output $hazeLine[0].Line
                Write-Output $aftermathLine[0].Line
                Write-Output $filamentLine[0].Line
                Write-Output $aftermathCapture[0].file
            }
        }
    }
    if ($focusedKnuckle) {
        foreach ($phase in @('ready','after_first_damage','recovery')) {
            $request = @($requests | Where-Object phase -eq $phase)
            $saved = @($processed | Where-Object phase -eq $phase)
            if ($request.Count -ne 1 -or $saved.Count -ne 1 -or [int]$request[0].fixture_frame -ne [int]$saved[0].fixture_frame) {
                throw "Expected a same-frame $result capture for $phase."
            }
            if ($ShoulderBash -and $phase -eq 'after_first_damage' -and $saved[0].fixture_frame -ne $contactFrames[0]) {
                throw 'The shoulder capture does not match the first HP drop.'
            }
            Write-Output $saved[0].file
        }
        return
    }
    if ($SwordEquipAppearance) {
        $equipPhases = @('before_equip','first_equip','sword_guard','first_unequip')
        if ($SwordEquipMovingBoth) { $equipPhases += 'walk_recovered' }
        foreach ($phase in $equipPhases) {
            $request = @($requests | Where-Object phase -eq $phase)
            $saved = @($processed | Where-Object phase -eq $phase)
            if ($request.Count -ne 1 -or $saved.Count -ne 1 -or [int]$request[0].fixture_frame -ne [int]$saved[0].fixture_frame) {
                throw "Expected a same-frame capture for $phase."
            }
            Write-Output $saved[0].file
        }
        return
    }
    if ($CapstoneBraceRender) {
        $evidence = @(Import-Csv -LiteralPath (Join-Path $output 'capstone-brace.csv'))
        $culture = [Globalization.CultureInfo]::InvariantCulture
        foreach ($case in @('stock','brace')) {
            $peaks = @($evidence | Where-Object { $_.case -eq $case -and $_.phase -eq 'hold_peak' })
            $sampled = @($processed | Where-Object { $_.skill -eq $case -and $_.phase -eq 'hold_peak' })
            $request = @($requests | Where-Object { $_.skill -eq $case -and $_.phase -eq 'hold_peak' })
            if ($peaks.Count -ne 1 -or $sampled.Count -ne 1 -or $request.Count -ne 1 -or
                [int]$request[0].fixture_frame -ne [int]$peaks[0].frame -or
                [math]::Abs([double]::Parse($peaks[0].hold_s, $culture) - 20.0 / 60.0) -gt .001 -or
                [math]::Abs([int]$sampled[0].fixture_frame - [int]$request[0].fixture_frame) -gt 1) {
                throw "Missing matched peak capture for capstone case $case."
            }
            Write-Output "Capstone brace $case hold $($peaks[0].hold_s)s captured at $($sampled[0].file)"
        }
        return
    }
    Get-Content -LiteralPath (Join-Path $output 'metrics.txt') | Select-Object -First 8
    Select-String -LiteralPath $log -Pattern 'MELEE_VFX CASE' | ForEach-Object { $_.Line }
    if ($LogicOnly) { Write-Output "Melee VFX numeric gates passed without rendering. Evidence is under $output." }
    else { Write-Output "Melee VFX numerical and rendered capture gates passed. Visual inspection uses raw screenshots under $output." }
} finally {
    if ($process -and -not $process.HasExited) {
        $owned = Get-Process -Id $process.Id -ErrorAction SilentlyContinue
        if ($owned -and $owned.StartTime -eq $started -and $owned.Path -eq $editor) {
            Stop-Process -InputObject $owned -Force
            $null = $process.WaitForExit(10000)
        }
    }
    $after = Get-SaveHashes
    foreach ($path in $before.Keys) {
        if ($before[$path] -ne $after[$path]) { throw "Existing save modified during verification: $path" }
    }
    Write-Output "Existing saves preserved=$($before.Count)"
}
