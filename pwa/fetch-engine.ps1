# Telecharge le moteur Pocket TTS navigateur (tts-web) dans pwa/engine et pwa/pkg.
# Lancer : .\pwa\fetch-engine.cmd   (ou powershell -ExecutionPolicy Bypass -File .\pwa\fetch-engine.ps1)
#
# Pourquoi le site deploye et non le depot : le worker de la branche gh-pages est
# une version anglaise (voix dans embeddings_v2, pas de parametre de langue).
# Le site en ligne sert un build multilingue, celui qui annonce « Pocket
# Multilingual ». On prend donc exactement les fichiers que le navigateur
# utiliserait, et on verifie leur contenu avant de valider.

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$racinePwa = $PSScriptRoot
$engine = Join-Path $racinePwa 'engine'
$pkg = Join-Path $racinePwa 'pkg'
$site = 'https://idle-intelligence.github.io/tts-web'

$fichiers = @(
  @{ Url = "$site/web/worker.js";          Cible = (Join-Path $engine 'worker.js');     Requis = @('voiceBaseUrl', 'languages/') },
  @{ Url = "$site/web/tts-client.js";      Cible = (Join-Path $engine 'tts-client.js'); Requis = @() },
  @{ Url = "$site/pkg/tts_wasm.js";        Cible = (Join-Path $pkg 'tts_wasm.js');      Requis = @() },
  @{ Url = "$site/pkg/tts_wasm_bg.wasm";   Cible = (Join-Path $pkg 'tts_wasm_bg.wasm'); Requis = @() }
)

New-Item -ItemType Directory -Force -Path $engine, $pkg | Out-Null

foreach ($f in $fichiers) {
  $nom = Split-Path $f.Cible -Leaf
  Write-Host "-> $nom"
  Invoke-WebRequest -Uri $f.Url -OutFile $f.Cible -UseBasicParsing
  $taille = (Get-Item $f.Cible).Length
  $hash = (Get-FileHash $f.Cible -Algorithm SHA256).Hash.ToLower()
  Write-Host ("   {0} octets  sha256 {1}" -f $taille, $hash.Substring(0, 16))

  if ($f.Requis.Count -gt 0) {
    $contenu = Get-Content -Raw -LiteralPath $f.Cible
    foreach ($motif in $f.Requis) {
      if ($contenu -notmatch [regex]::Escape($motif)) {
        throw "$nom ne contient pas '$motif' : ce build ne gere pas les langues. " +
              "Il faut alors reconstruire le moteur depuis la branche main (wasm-pack) " +
              "ou revenir sur un moteur de secours."
      }
    }
    Write-Host "   API multilingue detectee (voiceBaseUrl + languages/)"
  }
}

Write-Host ""
Write-Host "Moteur installe. Rechargez http://127.0.0.1:8787/pwa/ puis cliquez sur 'Charger le moteur'."
Write-Host "Le modele francais (134 Mo) et la voix estelle (8 Mo) seront telecharges au premier usage,"
Write-Host "puis conserves dans le stockage du navigateur."
Write-Host ""
Write-Host "Pour la tracabilite, reporter les empreintes ci-dessus dans pwa/NOTICE-engine.txt."
