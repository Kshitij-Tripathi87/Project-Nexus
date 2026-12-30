#requires -Version 7.3
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Push-Location (Split-Path $PSScriptRoot)
try {
    $pins = @{
        workflo = '9782c2bd62de38c40d6e1b94506ea85b807cd2df'
        Handrail = '6f291be591c60b85b387d02263c781d0f201995f833a9bbf4282c772bbe404fa'
    }
    foreach ($repo in $pins.Keys) {
        $folder = ".engines/" + $repo.ToLowerInvariant()
        if (-not (Test-Path -LiteralPath $folder)) {
            git clone --revision=$($pins[$repo]) --depth 1 "https://github.com/Kshitij-Tripathi87/$repo.git" $folder
        }
        if ((git -C $folder rev-parse HEAD) -ne $pins[$repo]) {
            throw "Unexpected revision in $folder. Existing checkout left intact."
        }
        $patch = Join-Path $PSScriptRoot ($repo.ToLowerInvariant() + '.patch')
        $current = Join-Path $PWD (".engines/" + $repo + ".current.diff")
        git -C $folder diff --no-ext-diff --ignore-cr-at-eol --full-index "--output=$current" HEAD --
        if ((Get-Item -LiteralPath $current).Length -eq 0) {
            git -C $folder apply --check $patch
            git -C $folder apply $patch
        } elseif ((Get-FileHash $current).Hash -ne (Get-FileHash $patch).Hash) {
            throw "Unexpected local changes in $folder. Review before applying the Nexus patch."
        }
        git -C $folder apply --reverse --check $patch
    }
    if (-not (Test-Path .venv/Scripts/python.exe)) { uv venv .venv --python 3.12 }
    uv pip install --python .venv/Scripts/python.exe -c integration/constraints.txt PyJWT `
        -e .engines/workflo/packages/workflo-schema -e .engines/workflo/packages/workflo-utils `
        -e .engines/workflo/worker -e .engines/workflo/packages/probe-engine `
        -e .engines/workflo/workflo-ai-integration -e .engines/workflo/apps/worker-engine `
        -e .engines/workflo/packages/sandbox-isolation -e .engines/workflo/apps/sandbox-executor `
        -e ".engines/workflo/apps/control-plane[dev,postgres]"
    pnpm.cmd --dir .engines/handrail install --frozen-lockfile --ignore-scripts
    pnpm.cmd --dir .engines/handrail -r build
} finally {
    Pop-Location
}
