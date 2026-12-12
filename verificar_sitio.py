import csv
import sys
import time
import urllib.error
import urllib.request


if len(sys.argv) != 2:
    print("Uso: python verificar_sitio.py https://su-servicio.onrender.com")
    sys.exit(2)

base = sys.argv[1].rstrip("/")
pruebas = [
    ("/", 200, "Pagina de inicio"),
    ("/catalogo/", 200, "Catalogo de productos"),
    ("/catalogo/servicios/", 200, "Lista de servicios"),
    ("/usuarios/login/", 200, "Formulario de ingreso"),
    ("/admin/login/", 200, "Ingreso al panel de administracion"),
    ("/static/css/estilos.css", 200, "Archivo de diseño con WhiteNoise"),
    ("/tienda/mis-pedidos/", 302, "Pedidos sin sesion: envia al ingreso"),
    ("/esta-ruta-no-existe/", 404, "Pagina 404 propia"),
]


class SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


abridor = urllib.request.build_opener(SinRedireccion)
filas = []
for ruta, esperado, descripcion in pruebas:
    inicio = time.time()
    try:
        with abridor.open(base + ruta, timeout=120) as respuesta:
            codigo = respuesta.status
    except urllib.error.HTTPError as error:
        codigo = error.code
    except (urllib.error.URLError, TimeoutError) as error:
        codigo = f"Sin respuesta ({error})"
    segundos = round(time.time() - inicio, 2)
    estado = "PASO" if codigo == esperado else "FALLO"
    filas.append([ruta, descripcion, esperado, codigo, segundos, estado])
    print(f"{estado:<6} {ruta:<26} esperado {esperado} obtenido {codigo!s:<4} {segundos:>5} s")

with open("verificacion_sitio.csv", "w", newline="", encoding="utf-8-sig") as archivo:
    escritor = csv.writer(archivo, delimiter=";")
    escritor.writerow(["Direccion", "Que se comprueba", "Codigo esperado", "Codigo obtenido", "Segundos", "Estado"])
    escritor.writerows(filas)

fallaron = sum(fila[-1] == "FALLO" for fila in filas)
print(f"\n{len(filas)} comprobaciones: {len(filas) - fallaron} pasaron, {fallaron} fallaron.")
sys.exit(1 if fallaron else 0)
