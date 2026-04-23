param(
    [string]$BaseUrl = "http://127.0.0.1:8000",
    [string]$PublicMenuUrl = "http://menu.localhost:8000/",
    [string]$UserEmail = "admin@restopub.local",
    [string]$OutputDir = "artifacts/ux-screenshots",
    [switch]$SkipAudit
)

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$outPath = Join-Path $root $OutputDir
New-Item -ItemType Directory -Force -Path $outPath | Out-Null

$statePath = Join-Path $outPath "storage-state.json"

Push-Location $root
try {
    try {
        Invoke-WebRequest -Uri $BaseUrl -UseBasicParsing -TimeoutSec 5 | Out-Null
    }
    catch {
        throw "No se pudo conectar a $BaseUrl. Levanta el servidor con: python manage.py runserver 127.0.0.1:8000"
    }

    $sessionKey = @"
import json
import os
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY, get_user_model
from django.contrib.sessions.backends.db import SessionStore

user = get_user_model().objects.get(email="$UserEmail")
session = SessionStore()
session[SESSION_KEY] = str(user.pk)
session[BACKEND_SESSION_KEY] = "django.contrib.auth.backends.ModelBackend"
session[HASH_SESSION_KEY] = user.get_session_auth_hash()
session.save()

state = {
    "cookies": [{
        "name": "sessionid",
        "value": session.session_key,
        "domain": "127.0.0.1",
        "path": "/",
        "expires": -1,
        "httpOnly": True,
        "secure": False,
        "sameSite": "Lax",
    }],
    "origins": [],
}
Path(r"$statePath").write_text(json.dumps(state), encoding="utf-8")
print(session.session_key)
"@ | python -

    $sessionKey = $sessionKey.Trim()
    $pages = @(
        @{ Name = "login"; Url = "$BaseUrl/login/"; Auth = $false },
        @{ Name = "public-menu"; Url = $PublicMenuUrl; Auth = $false },
        @{ Name = "dashboard"; Url = "$BaseUrl/dashboard/"; Auth = $true },
        @{ Name = "reportes"; Url = "$BaseUrl/reportes/"; Auth = $true },
        @{ Name = "comandas"; Url = "$BaseUrl/comandas/"; Auth = $true },
        @{ Name = "cocina"; Url = "$BaseUrl/comandas/cocina/"; Auth = $true },
        @{ Name = "productos"; Url = "$BaseUrl/productos/"; Auth = $true },
        @{ Name = "usuario-form"; Url = "$BaseUrl/usuarios/nuevo/"; Auth = $true },
        @{ Name = "reserva-form"; Url = "$BaseUrl/reservas/nueva/"; Auth = $true }
    )

    $detailPages = @'
import json
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from empleados.models import Empleado
from mesas.models import Mesa
from productos.models import Producto
from reservas.models import Reserva
from usuarios.models import Usuario

models = [
    ("producto-detail", Producto, "/productos/{pk}/"),
    ("mesa-detail", Mesa, "/mesas/{pk}/"),
    ("reserva-detail", Reserva, "/reservas/{pk}/"),
    ("empleado-detail", Empleado, "/empleados/{pk}/"),
    ("usuario-detail", Usuario, "/usuarios/{pk}/"),
]

pages = []
for name, model, pattern in models:
    obj = model.objects.first()
    if obj:
        pages.append({"Name": name, "Url": pattern.format(pk=obj.pk), "Auth": True})

print(json.dumps(pages))
'@ | python - | ConvertFrom-Json

    foreach ($detailPage in $detailPages) {
        $pages += @{ Name = $detailPage.Name; Url = "$BaseUrl$($detailPage.Url)"; Auth = $detailPage.Auth }
    }

    $viewports = @(
        @{ Name = "desktop"; Size = "1440,1000" },
        @{ Name = "mobile"; Size = "390,844" }
    )

    foreach ($viewport in $viewports) {
        foreach ($page in $pages) {
            $target = $page.Url
            $file = Join-Path $outPath "$($page.Name)-$($viewport.Name).png"
            if ($page.Auth) {
                npx playwright screenshot --load-storage $statePath --viewport-size $viewport.Size --full-page $target $file
            }
            else {
                npx playwright screenshot --viewport-size $viewport.Size --full-page $target $file
            }
            if ($LASTEXITCODE -ne 0) {
                throw "Playwright no pudo capturar $target"
            }
        }
    }

    if (-not $SkipAudit) {
        if (-not (Test-Path (Join-Path $root "node_modules/@playwright/test"))) {
            npm install --no-save --no-package-lock @playwright/test@1.59.1
            if ($LASTEXITCODE -ne 0) {
                throw "No se pudo instalar @playwright/test para la auditoria UX."
            }
        }
        $env:UX_BASE_URL = $BaseUrl
        $env:UX_PUBLIC_MENU_URL = $PublicMenuUrl
        $env:UX_STORAGE_STATE = $statePath
        npx playwright test scripts/ux_audit.spec.js --reporter=line
        if ($LASTEXITCODE -ne 0) {
            throw "La auditoria UX detecto problemas visuales."
        }
    }
}
finally {
    if (Test-Path $statePath) {
        @"
import json
import os
from pathlib import Path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
django.setup()

from django.contrib.sessions.models import Session

state_path = Path(r"$statePath")
state = json.loads(state_path.read_text(encoding="utf-8"))
keys = [cookie["value"] for cookie in state.get("cookies", []) if cookie.get("name") == "sessionid"]
Session.objects.filter(session_key__in=keys).delete()
state_path.unlink()
"@ | python -
    }
    Pop-Location
}
