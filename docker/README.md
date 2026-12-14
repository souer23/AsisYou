# AsisYou — Docker (demostración)

Base revisada: feature/asisyou-final, commit 6bb163d. No modifica el asistente ni el entorno de desarrollo habitual. Los servicios son frontend (React compilado + Nginx), backend (Django + Gunicorn), db (PostgreSQL 16) y ollama (CPU por defecto). Solo Nginx publica un puerto, 127.0.0.1:8080. El acceso remoto se hará inicialmente mediante túnel SSH; HTTP público con credenciales no es un despliegue de producción seguro.

## Desde la raíz del repositorio

1. `python docker/preparar_env.py` (en Ubuntu usar python3 si corresponde). No copiar el .env de backend; el nuevo contiene secretos propios. No subirlo.
2. `docker compose config --quiet`
3. `docker compose up -d --build --wait` y `docker compose ps`.
4. `docker compose exec ollama ollama pull qwen3:4b-instruct` (el modelo se descarga una vez al volumen). `docker compose exec ollama ollama list`.
5. En una base nueva, una sola vez: `docker compose exec backend python manage.py shell -c "exec(open('cargar_datos_demo.py', encoding='utf-8').read())"`. Esto crea los datos ficticios de Camila, no copia datos del PostgreSQL local. No ejecutar sobre una base real. Luego `docker compose exec backend python manage.py changepassword alumno_demo` (contraseña por entrada interactiva; no guardarla en Git).
6. `docker compose exec backend python manage.py cargar_reglamentos` y `docker compose exec backend python manage.py cargar_avisos_demo`.
7. `docker compose exec backend python manage.py check` y `docker compose exec backend python -m unittest discover -s api/asistente -t . -v`.
8. Abrir http://localhost:8080 e iniciar sesión con alumno_demo. Probar promedio, asistencia, simulación, reglamento con fuentes, avisos y privacidad. Crear admin solo si hace falta con `docker compose exec backend python manage.py createsuperuser`.

## Operación

- `docker compose logs -f backend` muestra métricas [ASISYOU]; debug de contenidos apagado. Ctrl+C sale de la vista sin parar los servicios.
- `docker stats --no-stream` muestra CPU y RAM de los contenedores. Para Ollama: `docker compose exec ollama ollama ps`.
- `docker compose down` detiene sin borrar volúmenes; no usar `down -v` ni eliminar los volúmenes. La contraseña de Postgres del .env debe mantenerse tras inicializar el volumen.
- Actualización: commit y push, pull en servidor, `docker compose up -d --build --wait`. Las migraciones y collectstatic se ejecutan al iniciar el backend. Respaldar PostgreSQL antes de migraciones; volver a cargar reglamentos solo si cambian.
- Ollama inicia en CPU para reproducir EC2 sin GPU. Esto puede ser mucho más lento que Windows con GPU. Contexto de 4096 tokens, una inferencia concurrente y un modelo cargado para limitar memoria. Gunicorn tiene timeout 720 s y Nginx 750 s; el cliente conserva 150 s por llamada y 90 s para reintento. No garantizan una latencia concreta.
- Los tags de base de Python, Node, Nginx y PostgreSQL son ramas de versión, no hashes inmutables. Registrar los digests después de validar.
- Para AWS, mantener bind local y acceder con SSH `-L 8080:127.0.0.1:8080` (ajustar puerto local si está ocupado); limitar SSH a IP autorizada. Antes de acceso público configurar HTTPS, hosts, cookies seguras y firewall. No abrir 5432/11434/8000.
