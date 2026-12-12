import csv
import glob
import os
import re
import subprocess
import sys


carpeta = os.path.dirname(os.path.abspath(__file__))
resultados = []


def anotar(revision, estado, que_hacer=""):
    resultados.append((revision, estado, que_hacer))


def leer(nombre):
    ruta = os.path.join(carpeta, nombre)
    if not os.path.exists(ruta):
        return None
    with open(ruta, "rb") as archivo:
        return archivo.read()


if os.path.exists(os.path.join(carpeta, "manage.py")):
    anotar("Carpeta correcta", "OK")
else:
    anotar("Carpeta correcta", "FALTA", "Ejecute este script junto a manage.py.")

datos = leer("requirements.txt")
if datos is None:
    anotar("requirements.txt", "FALTA", "Genere el archivo con pip freeze.")
else:
    texto = datos.decode("utf-8-sig").lower().replace("_", "-")
    anotar("requirements.txt se lee como UTF-8", "OK")
    for paquete in ("django", "gunicorn", "whitenoise", "dj-database-url", "psycopg"):
        anotar(
            f"requirements.txt incluye {paquete}",
            "OK" if paquete in texto else "FALTA",
            "" if paquete in texto else f"Instale {paquete} y regenere requirements.txt.",
        )

datos = leer("build.sh")
if datos is None:
    anotar("Archivo build.sh", "FALTA", "Creelo junto a manage.py.")
else:
    primera = datos.splitlines()[0].decode("utf-8", "ignore") if datos.splitlines() else ""
    anotar("build.sh tiene LF", "OK" if b"\r" not in datos else "FALTA", "Cambie CRLF por LF en VS Code.")
    anotar("build.sh usa el shebang correcto", "OK" if primera == "#!/usr/bin/env bash" else "FALTA")
    for orden in ("collectstatic", "migrate"):
        anotar(
            f"build.sh ejecuta {orden}",
            "OK" if orden.encode() in datos else "FALTA",
            "" if orden.encode() in datos else f"Agregue python manage.py {orden}.",
        )

anotar("Archivo .python-version", "OK" if leer(".python-version") is not None else "ALERTA")

datos = leer(".gitignore")
if datos is None:
    anotar("Archivo .gitignore", "FALTA")
else:
    texto = datos.decode("utf-8", "ignore")
    for patron in ("db.sqlite3", ".env", "venv", "__pycache__", "staticfiles"):
        anotar(
            f".gitignore excluye {patron}",
            "OK" if patron in texto else "ALERTA",
            "" if patron in texto else f"Agregue {patron} a .gitignore.",
        )

rutas = glob.glob(os.path.join(carpeta, "*", "settings.py"))
if not rutas:
    anotar("settings.py encontrado", "FALTA")
else:
    texto = open(rutas[0], encoding="utf-8").read()
    comprobaciones = (
        ("SECRET_KEY", "SECRET_KEY se lee del entorno"),
        ("WhiteNoiseMiddleware", "WhiteNoise esta en MIDDLEWARE"),
        ("dj_database_url", "La base se lee de DATABASE_URL"),
        ("RENDER_EXTERNAL_HOSTNAME", "ALLOWED_HOSTS usa RENDER_EXTERNAL_HOSTNAME"),
        ("CSRF_TRUSTED_ORIGINS", "CSRF_TRUSTED_ORIGINS configurado"),
        ("STORAGES", "STORAGES configurado"),
    )
    for trozo, nombre in comprobaciones:
        anotar(nombre, "OK" if trozo in texto else "FALTA")
    anotar(
        "Sin STATICFILES_STORAGE obsoleto",
        "FALTA" if "STATICFILES_STORAGE" in texto else "OK",
    )

entorno = dict(
    os.environ,
    DEBUG="False",
    SECRET_KEY="clave-de-prueba-solo-para-revisar-" + "x" * 30,
    RENDER_EXTERNAL_HOSTNAME="prueba.onrender.com",
)
if os.path.exists(os.path.join(carpeta, "manage.py")):
    revision = subprocess.run(
        [sys.executable, "manage.py", "check", "--deploy"],
        cwd=carpeta,
        env=entorno,
        capture_output=True,
        text=True,
        timeout=120,
    )
    anotar(
        "Simulacro Django check --deploy",
        "OK" if revision.returncode == 0 else "FALTA",
        (revision.stdout + revision.stderr).strip().splitlines()[-1][:200] if revision.returncode else "",
    )
    migraciones = subprocess.run(
        [sys.executable, "manage.py", "makemigrations", "--check", "--dry-run"],
        cwd=carpeta,
        env=entorno,
        capture_output=True,
        text=True,
        timeout=120,
    )
    anotar(
        "No hay migraciones pendientes",
        "OK" if migraciones.returncode == 0 else "FALTA",
        "Ejecute python manage.py makemigrations.",
    )

iconos = {"OK": "[OK]", "ALERTA": "[ALERTA]", "FALTA": "[FALTA]"}
print("REVISION PREVIA AL DESPLIEGUE\n")
for revision, estado, que_hacer in resultados:
    linea = f"{iconos[estado]} {estado:<6} {revision}"
    if que_hacer and estado != "OK":
        linea += f"\n           -> {que_hacer}"
    print(linea)

faltas = sum(estado == "FALTA" for _, estado, _ in resultados)
alertas = sum(estado == "ALERTA" for _, estado, _ in resultados)
print(f"\nResumen: {len(resultados)} revisiones · {faltas} por corregir · {alertas} alertas")

with open("revision_despliegue.csv", "w", newline="", encoding="utf-8-sig") as archivo:
    escritor = csv.writer(archivo, delimiter=";")
    escritor.writerow(["Revision", "Resultado", "Que hacer"])
    escritor.writerows(resultados)
print("Informe guardado en revision_despliegue.csv")
sys.exit(1 if faltas else 0)
