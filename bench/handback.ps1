# Pack one WrightBench run for scoring, on Windows: the run's folder and the Claude Code session
# that made it, into %USERPROFILE%\wrightbench\<run id>.tar.gz. Run it after the session has
# ended (/exit), in PowerShell, as the user that ran it:
#   powershell -ExecutionPolicy Bypass -File $HOME\wrightbench\<run id>\.ludwright\bench\handback.ps1 <run id>
# Every session that mentions the run id comes, with its subagents' transcripts; the scorer keeps
# only the one the run's prompt started. .ludwright\ and Godot's caches are left out: the scorer brings its own Ludwright.
# Uses tar.exe, which Windows 10 and 11 include.
param([Parameter(Mandatory = $true)][string]$Run)
$ErrorActionPreference = "Stop"
if ($Run -notmatch '^[a-z0-9]+(-[a-z0-9]+)+-[0-9]+$') { throw "not a run id: '$Run' (like t1-pong-plain-1)" }
$Base = Join-Path $HOME "wrightbench"
if (-not (Test-Path (Join-Path $Base $Run) -PathType Container)) { throw "no run folder $Base\$Run" }
$Out = Join-Path $Base "$Run.tar.gz"
if (Test-Path $Out) { throw "$Out already exists" }

$Stage = Join-Path ([IO.Path]::GetTempPath()) ("wrightbench-" + [guid]::NewGuid())
$Transcript = Join-Path $Stage "$Run\transcript"
$Work = Join-Path $Stage "$Run\work"
New-Item -ItemType Directory -Force -Path $Transcript, $Work | Out-Null
try {
  $sessions = @(Get-ChildItem -Path (Join-Path $HOME ".claude\projects\*\*.jsonl") -ErrorAction SilentlyContinue |
    Where-Object { Select-String -Path $_.FullName -SimpleMatch -Pattern $Run -Quiet })
  if ($sessions.Count -eq 0) { throw "no Claude Code session names $Run under $HOME\.claude\projects" }
  foreach ($f in $sessions) {
    Copy-Item $f.FullName $Transcript
    $sub = Join-Path $f.DirectoryName $f.BaseName
    if (Test-Path $sub -PathType Container) { Copy-Item $sub $Transcript -Recurse }
  }
  tar -C $Base --exclude "$Run/.ludwright" --exclude "*/.godot" -cf (Join-Path $Stage "work.tar") $Run
  if ($LASTEXITCODE -ne 0) { throw "tar could not read $Base\$Run" }
  tar -C $Work --strip-components 1 -xf (Join-Path $Stage "work.tar")
  Remove-Item (Join-Path $Stage "work.tar")
  tar -C $Stage -czf $Out $Run
  if ($LASTEXITCODE -ne 0) { throw "tar could not write $Out" }
  Write-Output ("packed {0}: {1} session(s), {2:N0} KB -> {3}" -f $Run, $sessions.Count, ((Get-Item $Out).Length / 1KB), $Out)
} finally {
  Remove-Item -Recurse -Force $Stage -ErrorAction SilentlyContinue
}
