# Patitas del Valle

Proyecto integrador desarrollado como actividad del curso de Desarrollo web con Python y Django.

## Descripción

Patitas del Valle es una tienda local para mascotas de Cali. Permite registrar clientes y mascotas,
consultar productos y servicios, guardar un carrito por sesión, confirmar pedidos, revisar el stock
y agendar peluquería, veterinaria o paseos.

## Tecnologías

- Python 3.13
- Django 5.2 LTS
- SQLite
- Pillow
- HTML y CSS propio

## Preparación en Windows

```powershell
py -3.13 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Abrir <http://127.0.0.1:8000/>.

## Cuenta administrativa

Para crear una cuenta administrativa local, ejecuta `python manage.py createsuperuser` y sigue
las instrucciones. Abre el panel en <http://127.0.0.1:8000/admin/>.

En producción, configura las credenciales mediante variables de entorno y no las guardes en el
repositorio. Si una contraseña real estuvo publicada, cámbiala antes de volver a usarla.

## Datos de ejemplo

La ruta `/catalogo/inicializar/` carga categorías, productos y servicios. Solo puede usarla una cuenta
marcada como administradora o con permisos de staff.

## Pruebas

```powershell
python manage.py test
```

## Preparacion para Render + Neon

El proyecto incluye configuracion para desarrollo local y produccion:

- `DATABASE_URL` activa PostgreSQL; sin ella se usa SQLite.
- `DEBUG=False` activa WhiteNoise y `staticfiles`.
- `SECRET_KEY`, `RENDER_EXTERNAL_HOSTNAME`, `DATABASE_URL` y las variables
  `DJANGO_SUPERUSER_*` se configuran fuera del codigo.
- `build.sh` instala dependencias, recopila estaticos, aplica migraciones y crea
  el superusuario.

Antes de desplegar:

```powershell
python revisar_despliegue.py
```

Despues de publicar:

```powershell
python verificar_sitio.py https://su-servicio.onrender.com
```

## Estructura

- `app_usuarios`: perfiles y mascotas.
- `app_catalogo`: categorías, productos y servicios.
- `app_pedidos`: carrito y pedidos.
- `app_agenda`: citas.
- `templates`: plantillas compartidas.
- `static/css`: diseño visual propio.

## Reglas principales

- Los pedidos pertenecen al usuario que los creó.
- La confirmación descuenta el inventario dentro de una transacción.
- Las citas solo son de lunes a sábado, entre 8:00 a. m. y 5:00 p. m.
- Las citas comienzan a horas en punto o a los treinta minutos.
- Una mascota solo puede pertenecer a su usuario.
