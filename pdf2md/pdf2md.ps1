# pdf2md.ps1 - Windows wrapper for pdf2md.py (converts every PDF in a folder to notes\<name>.md + notes\<name>.img\)
# Usage: powershell -ExecutionPolicy Bypass -File pdf2md.ps1 [-Dir <pdf folder>] [-OutDir <out>] [-Format jpg|png]
#                                                           [-Dpi 150] [-MinSize 300] [-Lite] [-Force]
# NOTE: keep this file ASCII-only (Windows PowerShell 5.1 reads BOM-less UTF-8 as ANSI).
param(
    [string]$Dir = (Get-Location).Path,
    [string]$OutDir = '',
    [int]$Dpi = 150,
    [ValidateSet('png','jpg')][string]$Format = 'jpg',
    [int]$MinSize = 300,
    [switch]$Lite,
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$worker = Join-Path $PSScriptRoot 'pdf2md.py'

$argv = @($worker, $Dir, '--format', $Format, '--dpi', $Dpi, '--min-size', $MinSize)
if ($OutDir) { $argv += @('--out-dir', $OutDir) }
if ($Lite)   { $argv += '--lite' }
if ($Force)  { $argv += '--force' }

# -I: isolated mode (do not import code from the PDF folder); -X utf8: UTF-8 I/O regardless of console code page
& python -I -X utf8 @argv
exit $LASTEXITCODE
