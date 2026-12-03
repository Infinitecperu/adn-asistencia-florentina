# ADN GESTIÓN — Control de asistencia | Edificio Florentina

Aplicación web Python/Flask configurada inicialmente para:
- Centro de trabajo: **Edificio Florentina**
- Radio geográfico: **50 metros**
- Modalidad: **web responsive para celular**
- Marcación de entrada y salida con foto y GPS
- Panel administrativo, registro de personal y exportación CSV compatible con Excel

## Paso obligatorio: colocar las coordenadas exactas del edificio
Por seguridad, el sistema viene bloqueado para marcaciones hasta configurar las coordenadas GPS reales. No se ha supuesto una dirección ni un punto GPS.

Coordenadas recibidas para Edificio Florentina: latitud `-12.085108847580427`, longitud `-77.06970654585267`. Confirme que el punto corresponde al acceso o lugar exacto donde el personal debe marcar.

## Instalación en computadora
Requiere Python 3.10 o superior.

```bash
python -m venv venv
```
Windows:
```powershell
venv\Scripts\activate
pip install -r requirements.txt
$env:WORKPLACE_NAME="Edificio Florentina"
$env:WORKPLACE_LAT="-12.085108847580427"
$env:WORKPLACE_LON="-77.06970654585267"
$env:GEOFENCE_METERS="50"
$env:ADMIN_PASSWORD="reemplace-por-una-clave-segura"
$env:SECRET_KEY="reemplace-por-una-clave-larga-y-aleatoria"
python app.py
```

Las coordenadas predeterminadas ya corresponden al punto GPS que indicó para el Edificio Florentina. Puede sobrescribirlas mediante variables de entorno si cambia el punto de marcación. Luego abra `http://127.0.0.1:5000` para pruebas en la computadora.

## Publicación web
Para que el personal marque desde cualquier lugar con sus celulares, debe desplegarse en un servicio que admita Python/Flask y HTTPS. La cámara y geolocalización del navegador requieren HTTPS cuando se accede desde internet. Configure en el hosting las mismas variables de entorno indicadas arriba.

## Primer acceso
Contraseña inicial local: `cambiar123`. Cambiarla mediante `ADMIN_PASSWORD` antes de cualquier uso real. Ingrese por “Acceso administración”, registre códigos y nombres del personal.

## Seguridad y uso laboral
- La ubicación del navegador puede ser manipulada; GPS no constituye por sí solo una prueba infalible de presencia.
- Use HTTPS, contraseñas robustas, protección CSRF, copias de seguridad y control de acceso antes de producción.
- Informe al personal sobre el tratamiento de fotografías y datos de ubicación, finalidad, acceso y plazo de conservación; cumpla la normativa peruana de protección de datos personales.
- Las fotos quedan en `static/fotos` y los registros en `asistencia.db`.
- Esta entrega es una versión inicial funcional para pruebas, no una certificación de identidad ni un sistema biométrico.
