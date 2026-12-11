# El Castillo del Guardián — versión web

Proyecto Flask que conserva el escenario Three.js del archivo original y añade:

- enlaces individuales `/c/<token>` para cada carta;
- almacenamiento de cartas en SQLite;
- opción para compartir el enlace desde el navegador;
- opción para que quien recibe una carta cree otra;
- voz fija generada por Microsoft Azure Speech desde el servidor (`es-MX-JorgeNeural`).

## Prueba local

1. Instala Python 3.10 o superior.
2. En esta carpeta ejecuta `python -m venv .venv`.
3. Activa el entorno virtual y ejecuta `pip install -r requirements.txt`.
4. Ejecuta `python app.py`.
5. Abre `http://127.0.0.1:5000`.

Las cartas y enlaces solo serán accesibles desde otros dispositivos cuando la aplicación esté publicada en un servidor público. No compartas cartas con información privada o sensible: cualquiera que tenga el enlace puede leerla.

## Configurar la voz fija

La voz no usa las voces del iPhone/Android/PC. El servidor solicita el audio a Azure Speech con una sola voz y los mismos ajustes para todos. Crea un recurso Speech en Azure y configura `AZURE_SPEECH_KEY` y `AZURE_SPEECH_REGION` como variables secretas del hosting. Nunca pegues la clave en `index.html`, en GitHub ni en un chat.

Voz configurada: `es-MX-JorgeNeural`, con velocidad y tono reducidos para una interpretación más grave y pausada. La disponibilidad y el costo dependen de la cuenta y región de Azure; revisa el panel antes de habilitar el servicio. Si no se configura la clave, las cartas siguen funcionando, pero el botón de voz avisará que falta configurar el servicio.

## Publicación

Este proyecto necesita un hosting que ejecute Flask y mantenga el archivo SQLite en almacenamiento persistente. GitHub sirve para guardar el código, pero GitHub Pages por sí solo no ejecuta Flask ni guarda las cartas. Configura un disco persistente en el hosting y establece `DATABASE_PATH` a una ruta dentro de ese disco antes de publicar.
