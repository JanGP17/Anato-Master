# Anato Master

Skill de producción audiovisual educativa en anatomía y biomecánica, con composición por capas, controles de calidad y renderizado reproducible.

**Estado de esta publicación:** arranque del repositorio para v0.2.0. La documentación inicial se encuentra aquí; el paquete de motores y recursos todavía debe importarse mediante el procedimiento siguiente. No afirmar que el motor está instalado o que los tests remotos han pasado antes de completar esa carga.

## Importar el paquete íntegro v0.2.0

Descarga el archivo `Anato_Master_v0.2.0_GitHub.zip` facilitado en el chat de producción. Contiene el código, los perfiles, los recursos gráficos y sonoros autorizados, las referencias, los tests y CI. No incluye atlas ni bancos clínicos de terceros.

```bash
git clone https://github.com/JanGP17/Anato-Master.git
cd Anato-Master
python import_release.py /ruta/Anato_Master_v0.2.0_GitHub.zip
git add anato-master .github/workflows/anato-ci.yml
git commit -m "Publicar Anato Master v0.2.0 completo"
git push origin main
```

El importador verifica SHA-256, estructura y conflictos antes de escribir. No sobreescribe archivos diferentes. SHA-256 del paquete: `80fcae1f695e44ba5aa0ede29abdceed96dfe91bf402129b1b78379c3a692c6a`.

## Ejecutar después de importar

Requisitos: Python 3.10+, FFmpeg y FFprobe con libx264/AAC en PATH, una fuente local autorizada para las composiciones.

```bash
python -m pip install -r anato-master/requirements.txt
cd anato-master
python -m unittest discover -s tests -v
python scripts/anato.py init ../proyectos/Joemi_V01 --cliente joemi --tema "Tracto iliotibial"
```

Completar los manifiestos con recursos, identidad, guion y narración reales antes de continuar:

```bash
python scripts/anato.py preflight ../proyectos/Joemi_V01
python scripts/studio.py masks ../proyectos/Joemi_V01
python scripts/studio.py compose ../proyectos/Joemi_V01
python scripts/anato.py render ../proyectos/Joemi_V01
python scripts/anato.py samples ../proyectos/Joemi_V01
python scripts/anato.py evidence ../proyectos/Joemi_V01
# Completar QA después de revisar efectivamente las evidencias.
python scripts/anato.py audit ../proyectos/Joemi_V01
python scripts/studio.py compress ../proyectos/Joemi_V01 --mb 75
```

El motor no reconoce fonemas desde cero, no reconstruye anatomía de forma autónoma y no certifica la precisión clínica ni la estética. El audit exige evidencias, pero no reemplaza su inspección. La identidad de cada cliente se mantiene separada. No se deben publicar archivos privados, materiales de terceros sin permisos, fuentes tipográficas, narraciones ni videos de clientes en este repositorio público.

## Uso como Skill

Una vez importado el paquete, copiar la carpeta completa `anato-master/` a un directorio de habilidades reconocido por el entorno que utilices, o cargar el ZIP correspondiente donde exista soporte de instalación. Abrir el archivo `anato-master/SKILL.md` y seguir sus referencias. Invocar `$anato-master` con cliente, tema y archivos reales. Clonar el repositorio no instala la habilidad por sí solo.

## Versionado

Mantener una versión funcional por commit. Ejecutar pruebas antes de subir cambios y documentarlos en `anato-master/CHANGELOG.md`. Conservar las entregas cerradas fuera del repositorio.
