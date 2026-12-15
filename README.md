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

- Para crear una cuenta local, ejecuta `python manage.py createsuperuser`.
- Panel local: <http://127.0.0.1:8000/admin/>

En Render, configura `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL` y
`DJANGO_SUPERUSER_PASSWORD` como variables privadas del servicio. No guardes contraseñas
ni otros secretos en el repositorio.

Si una contraseña real estuvo publicada, cámbiala antes de volver a usarla.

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
- Para enviar verificaciones en Render Free, configura `EMAIL_HOST_USER` y
  `DEFAULT_FROM_EMAIL` con la misma cuenta Gmail, y guarda `GMAIL_API_CLIENT_ID`,
  `GMAIL_API_CLIENT_SECRET` y `GMAIL_API_REFRESH_TOKEN` como variables privadas.
  Habilita Gmail API en Google Cloud y autoriza el alcance
  `https://www.googleapis.com/auth/gmail.send`. La aplicación usa Gmail API por
  HTTPS; la contraseña de aplicación SMTP no sirve para este método. No guardes
  credenciales OAuth en el repositorio.
- En desarrollo (`DEBUG=True`), Django muestra el enlace de verificación en la
  salida del servidor local en lugar de enviarlo por correo.
- Si se omite el correo, el registro continúa disponible sin verificación; con
  correo, la cuenta se activa al abrir el enlace enviado.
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

- El registro exige usuario, nombre, apellido, correo, teléfono celular de 10 dígitos, dirección, barrio y contraseñas válidas.
- Las mascotas tienen una especie permitida y una edad entre 0 y 40 años.
- Los precios, cantidades y totales se validan en los formularios y en la base de datos.
- Un pedido debe alcanzar $20.000; guarda el método de pago, el total y el nombre y precio de cada producto al momento de la compra.
- Los pedidos pertenecen al usuario que los creó.
- La confirmación descuenta el inventario dentro de una transacción.
- Las citas solo son de lunes a sábado, entre 8:00 a. m. y 5:00 p. m.
- Las citas comienzan a horas en punto o a los treinta minutos.
- Una mascota solo puede pertenecer a su usuario.
