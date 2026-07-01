# Image2WebP

Aplicación de escritorio para comprimir imágenes a formato **WebP** y redimensionarlas manteniendo la proporción. Construida con **Python + CustomTkinter + Pillow**.

## Características

- Interfaz gráfica moderna con tema claro/oscuro.
- Selección múltiple de imágenes (JPG, PNG, BMP, TIFF, GIF, WebP).
- Vista previa en miniatura de cada imagen cargada.
- Panel de previsualización grande al seleccionar una imagen (muestra dimensiones y tamaño).
- Control deslizante de calidad WebP (1-100).
- Redimensionamiento opcional con ancho/alto máximo y proporción conservada.
- Carpeta de salida configurable (por defecto: misma carpeta del archivo).
- Barra de progreso y registro detallado de cada conversión.
- Conversión en segundo plano para no bloquear la interfaz.

## Requisitos

- Python 3.8+
- CustomTkinter
- Pillow

## Instalación

```bash
pip install -r requirements.txt
```

## Uso

```bash
python app.py
```

1. Haz clic en **Añadir imágenes** y selecciona los archivos.
2. Ajusta la **calidad WebP** deseada.
3. (Opcional) Activa el redimensionado e indica ancho/alto máximo.
4. (Opcional) Selecciona una **carpeta de salida**.
5. Presiona **Convertir a WebP**.

## Estructura

```
.
├── app.py              # Aplicación principal
├── requirements.txt    # Dependencias
└── README.md           # Documentación
```

## Atajos útiles

- El botón **Limpiar** vacía la lista de archivos seleccionados.
- Puedes cambiar entre tema claro/oscuro desde el menú inferior izquierdo.
