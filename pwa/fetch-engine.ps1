# Telecharge le moteur Pocket TTS navigateur (tts-web) dans pwa/engine et pwa/pkg.
# A lancer une seule fois : ./pwa/fetch-engine.ps1
# Necessite un acces reseau (le bac a sable DSH ne l'autorise pas).

$ErrorActionPreference = 'Stop'

$racinePwa = $PSScriptRoot
$engine = Join-Path $racinePwa 'engine'
$pkg = Join-Path $racinePwa 'pkg'

$MAIN = '4ac4680af1dbe02dfbc78bf85f51e8523d614caf'
$PAGES = 'df4713e0389d090e2c4c5547b1f0303d59d084d1'
$BASE_GH = "https://raw.githubusercontent.com/idle-intelligence/tts-web/$MAIN/web"
$BASE_PKG = "https://raw.githubusercontent.com/idle-intelligence/tts-web/$PAGES/pkg"

$fichiers = @(
  @{ Url = "$BASE_GH/worker.js";     Cible = (Join-Path $engine 'worker.js');     Taille = 5612 },
  @{ Url = "$BASE_GH/tts-client.js"; Cible = (Join-Path $engine 'tts-client.js'); Taille = 5946 },
  @{ Url = "$BASE_PKG/tts_wasm.js";  Cible = (Join-Path $pkg 'tts_wasm.js');      Taille = 12763 },
  @{ Url = "$BASE_PKG/tts_wasm_bg.wasm"; Cible = (Join-Path $pkg 'tts_wasm_bg.wasm'); Taille = 1820081 }
)

New-Item -ItemType Directory -Force -Path $engine, $pkg | Out-Null

foreach ($f in $fichiers) {
  $nom = Split-Path $f.Cible -Leaf
  Write-Host "-> $nom"
  Invoke-WebRequest -Uri $f.Url -OutFile $f.Cible -UseBasicParsing
  $taille = (Get-Item $f.Cible).Length
  if ($taille -ne $f.Taille) {
    Write-Warning "$nom : $taille octets recus, $($f.Taille) attendus (revision differente ?)"
  } else {
    Write-Host "   $taille octets, conforme"
  }
}

Write-Host ""
Write-Host "Moteur installe. Rechargez http://127.0.0.1:8787/pwa/ puis cliquez sur 'Charger le moteur'."
Write-Host "Le modele francais (134 Mo) et la voix estelle (8 Mo) seront telecharges au premier usage,"
Write-Host "puis conserves dans le stockage du navigateur."
