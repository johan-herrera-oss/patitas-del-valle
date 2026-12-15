# Patitas del Valle: instalar y ejecutar en otro computador

## Datos del proyecto

- Sitio publicado: https://patitas-del-valle-7aht.onrender.com
- Panel administrativo: https://patitas-del-valle-7aht.onrender.com/admin/
- Codigo en GitHub: https://github.com/johan-herrera-oss/patitas-del-valle
- Despliegue: Render
- Base de datos: Neon PostgreSQL
- Usuario administrador: `admin_patitas`

## Parte 1: ejecutar con el ZIP

### 1. Instalar Python

Instala Python 3.13 para Windows. Verifica:

```powershell
python --version
```

Debe mostrar una version de Python 3.13.

### 2. Descomprimir

Descomprime `Patitas_del_valle_codigo.zip`.

Abre PowerShell dentro de la carpeta donde aparezca `manage.py` y ejecuta:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py test
python manage.py runserver
```

Abre:

http://127.0.0.1:8000/

### 3. Crear datos de ejemplo

En un navegador abierto con el proyecto local, inicia sesion o usa el panel:

http://127.0.0.1:8000/admin/

El usuario y la contrasena del administrador publicado no estan incluidos en el ZIP.
Para crear otro administrador local:

```powershell
python manage.py createsuperuser
```

Luego abre `/catalogo/inicializar/` con ese administrador para cargar categorias,
productos y servicios.

## Parte 2: conectar el mismo codigo al sitio publicado

El ZIP no incluye el entorno virtual, `db.sqlite3`, secretos ni fotos locales.
El sitio publicado ya usa:

- Render como servicio web.
- Neon como base PostgreSQL.
- GitHub como repositorio.
- WhiteNoise para los archivos CSS.

No publiques contrasenas ni la cadena `DATABASE_URL` en GitHub.

### 1. Clonar el repositorio

En otro computador:

```powershell
git clone https://github.com/johan-herrera-oss/patitas-del-valle.git
cd patitas-del-valle
```

Si Git solicita autorizacion, inicia sesion con GitHub en el navegador.

### 2. Instalar y ejecutar localmente

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Por defecto local usa SQLite. No cambiara los datos publicados en Neon.

## Parte 3: actualizar el sitio publicado

Para cambiar el codigo:

```powershell
git add .
git commit -m "Actualizacion del proyecto"
git push origin main
```

Render detectara el cambio, ejecutara `bash build.sh`, aplicara migraciones y
publicara una nueva version automaticamente.

## Parte 4: verificar el despliegue

Esperar a que Render muestre `Deploy succeeded | Live`.

Ejecutar:

```powershell
python revisar_despliegue.py
python verificar_sitio.py https://patitas-del-valle-7aht.onrender.com
```

La primera visita puede tardar hasta un minuto porque el plan gratuito de Render
apaga el servicio durante periodos de inactividad.

El sitio debe responder:

- `/`: 200
- `/catalogo/`: 200
- `/catalogo/servicios/`: 200
- `/usuarios/login/`: 200
- `/admin/login/`: 200
- `/static/css/estilos.css`: 200
- `/tienda/mis-pedidos/`: 302 sin sesion
- ruta inexistente: 404

## Parte 5: cambiar variables de Render

En Render abre el servicio `patitas-del-valle`, entra en `Environment` y mantén:

- `DEBUG=False`
- `DATABASE_URL` con la cadena de Neon
- `SECRET_KEY` configurada
- `WEB_CONCURRENCY=2`
- `DJANGO_SUPERUSER_USERNAME`
- `DJANGO_SUPERUSER_EMAIL`
- `DJANGO_SUPERUSER_PASSWORD`
- `EMAIL_HOST_USER`
- `DEFAULT_FROM_EMAIL`
- `GMAIL_API_CLIENT_ID`
- `GMAIL_API_CLIENT_SECRET`
- `GMAIL_API_REFRESH_TOKEN`

No cambies `DATABASE_URL` salvo que quieras conectar otra base.
No copies ni subas claves a GitHub.
Las credenciales OAuth deben guardarse como variables privadas en Render. La
aplicación usa Gmail API por HTTPS. Habilita Gmail API en Google Cloud y
autoriza el alcance `https://www.googleapis.com/auth/gmail.send`; la contraseña
de aplicación SMTP no sirve para este método. Con `DEBUG=True`, el enlace de
verificación se muestra en la salida del servidor local. Si el usuario omite el
correo, no se requiere verificación.

Después de cambiar una variable, usa `Manual Deploy -> Deploy latest commit`.

## Parte 6: recuperar la cadena de Neon

En Neon:

1. Abre `my-neon-project`.
2. Selecciona la rama `production`.
3. Pulsa `Connect`.
4. Copia la cadena PostgreSQL correspondiente a Django.
5. Pegala solamente en el campo `DATABASE_URL` de Render.

No compartas la cadena completa en GitHub, capturas ni mensajes.

## Errores frecuentes

- `Invalid requirement`: vuelve a guardar `requirements.txt` como UTF-8.
- `bash\r: No such file`: convierte `build.sh` a saltos de línea LF.
- Error 403 al iniciar sesión: verifica `CSRF_TRUSTED_ORIGINS` y
  `SECURE_PROXY_SSL_HEADER`.
- Sitio sin CSS: verifica `collectstatic` y `Whitenoise`.
- `Bad Request (400)`: revisa `ALLOWED_HOSTS`.
- Fotos perdidas: el disco gratuito de Render es temporal. Las fotos subidas
  pueden desaparecer al redesplegar.

## Recomendacion de entrega

Entrega al menos:

1. Esta guia.
2. `Patitas_del_valle_codigo.zip`.
3. URL pública.
4. Repositorio de GitHub.
5. `revision_despliegue.csv`.
6. `verificacion_sitio.csv`.
