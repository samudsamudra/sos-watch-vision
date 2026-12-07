$ErrorActionPreference = 'Stop'
$modelPath = Join-Path $PSScriptRoot 'hts-hand-pose.onnx'
$expected = 'BB30B4FE016DB42764DD9FD8A1D809828C3BC897043EAE750230545AF5E71AAA'
if ((Test-Path -LiteralPath $modelPath) -and
    (Get-FileHash -LiteralPath $modelPath -Algorithm SHA256).Hash -eq $expected) {
    Write-Output $modelPath
    return
}
$temporary = "$modelPath.download"
$url = 'https://huggingface.co/poptoz/yolo26-hand-pose-face-detection/resolve/2abb91a7030e1aa5231ec900ccb2c07ab3f03460/models/yolo26_hand_pose_fp32.onnx'
try {
    Invoke-WebRequest -Uri $url -OutFile $temporary
    if ((Get-FileHash -LiteralPath $temporary -Algorithm SHA256).Hash -ne $expected) {
        throw 'Model gagal diverifikasi. Unduhan tidak akan digunakan.'
    }
    Move-Item -LiteralPath $temporary -Destination $modelPath -Force
    Write-Output $modelPath
} finally {
    if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary }
}
