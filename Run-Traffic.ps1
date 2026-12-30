$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .venv\Scripts\python.exe)) {
    uv venv --python 3.10 .venv
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
.\.venv\Scripts\python.exe -c "import cv2, numpy" 2>$null
if ($LASTEXITCODE) {
    uv pip install --python .venv\Scripts\python.exe -r requirements-vision.txt
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
.\.venv\Scripts\python.exe traffic.py --train-parking
exit $LASTEXITCODE
