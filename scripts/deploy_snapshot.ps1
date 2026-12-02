param(
  [string]$Server = "user@example.com",
  [string]$TargetRoot = "/opt/youtube_channel_summarization",
  [string]$ServiceName = "youtube-rag-api",
  [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$dataRoot = Join-Path $ProjectRoot "data"
$knowledgeRoot = Join-Path $dataRoot "knowledge"

if (-not $SkipBuild) {
  Write-Host "[1/4] Updating local knowledge pipeline..."
  uv run python -m youtube_rag.main update --channel-url "https://www.youtube.com/@zrzjpl"
  uv run python -m youtube_rag.main knowledge
}

Write-Host "[2/4] Preparing server snapshot directories..."
ssh $Server "mkdir -p $TargetRoot/data $TargetRoot/data/knowledge $TargetRoot/data/knowledge/graph"

Write-Host "[3/4] Uploading local snapshot..."
scp "$dataRoot/project.db" "${Server}:$TargetRoot/data/project.db"
scp -r "$dataRoot/chroma_db" "${Server}:$TargetRoot/data/"
scp -r "$dataRoot/processed" "${Server}:$TargetRoot/data/"
scp -r "$knowledgeRoot" "${Server}:$TargetRoot/data/"

Write-Host "[4/4] Restarting backend service..."
ssh $Server "sudo systemctl restart $ServiceName && sudo systemctl status $ServiceName --no-pager"

Write-Host "Done. Your hosted snapshot is updated." 
