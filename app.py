#!/usr/bin/env python3
"""
Image2WebP - Aplicación gráfica para comprimir imágenes a WebP
y redimensionarlas manteniendo la proporción.

Tecnologías: Python + CustomTkinter + Pillow
"""

import os
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageSequence

# Compatibilidad con versiones antiguas de Pillow
try:
    LANCZOS = Image.Resampling.LANCZOS
except AttributeError:
    LANCZOS = Image.LANCZOS


# Configuración global de apariencia
ctk.set_appearance_mode("System")  # "System", "Dark" o "Light"
ctk.set_default_color_theme("blue")  # "blue", "green", "dark-blue"


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".gif", ".webp"}
THUMB_SIZE = 48
PREVIEW_SIZE = 220


class Image2WebPApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Image2WebP - Compresor y redimensionador")
        self.geometry("1000x800")
        self.minsize(900, 700)

        self.files = []
        self.output_dir = ""
        self.selected_index = -1
        self.thumbnail_images = {}  # path -> CTkImage pequeño
        self.preview_image = None   # CTkImage grande
        self.file_item_widgets = [] # widgets de la lista

        self._build_ui()
        self._update_stats()

    # ------------------------------------------------------------------
    # Interfaz
    # ------------------------------------------------------------------
    def _build_ui(self):
        # Grid principal
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ---------- Panel lateral izquierdo (controles) ----------
        self.sidebar = ctk.CTkFrame(self, width=320, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_rowconfigure(10, weight=1)

        ctk.CTkLabel(
            self.sidebar,
            text="Image2WebP",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, padx=20, pady=(25, 5), sticky="w")

        ctk.CTkLabel(
            self.sidebar,
            text="Comprime y redimensiona imágenes a WebP",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        ).grid(row=1, column=0, padx=20, pady=(0, 20), sticky="w")

        # Calidad
        ctk.CTkLabel(
            self.sidebar, text="Calidad WebP", font=ctk.CTkFont(weight="bold")
        ).grid(row=2, column=0, padx=20, pady=(10, 0), sticky="w")

        self.quality_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.quality_frame.grid(row=3, column=0, padx=20, pady=5, sticky="ew")
        self.quality_frame.grid_columnconfigure(0, weight=1)

        self.quality_var = ctk.IntVar(value=85)
        self.quality_slider = ctk.CTkSlider(
            self.quality_frame,
            from_=1,
            to=100,
            number_of_steps=100,
            variable=self.quality_var,
            command=self._on_quality_changed,
        )
        self.quality_slider.grid(row=0, column=0, padx=(0, 10), sticky="ew")

        self.quality_label = ctk.CTkLabel(self.quality_frame, text="85", width=30)
        self.quality_label.grid(row=0, column=1)

        # Redimensionar
        ctk.CTkLabel(
            self.sidebar, text="Redimensionar", font=ctk.CTkFont(weight="bold")
        ).grid(row=4, column=0, padx=20, pady=(15, 0), sticky="w")

        self.resize_checkbox = ctk.CTkCheckBox(
            self.sidebar,
            text="Activar redimensionado",
            command=self._toggle_resize,
        )
        self.resize_checkbox.grid(row=5, column=0, padx=20, pady=(5, 5), sticky="w")

        self.resize_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.resize_frame.grid(row=6, column=0, padx=20, pady=5, sticky="ew")
        self.resize_frame.grid_columnconfigure((1, 3), weight=1)

        ctk.CTkLabel(self.resize_frame, text="Ancho máx:").grid(row=0, column=0, padx=(0, 5))
        self.width_entry = ctk.CTkEntry(self.resize_frame, width=80, state="disabled")
        self.width_entry.grid(row=0, column=1, padx=(0, 15), sticky="ew")
        self.width_entry.insert(0, "1920")

        ctk.CTkLabel(self.resize_frame, text="Alto máx:").grid(row=0, column=2, padx=(0, 5))
        self.height_entry = ctk.CTkEntry(self.resize_frame, width=80, state="disabled")
        self.height_entry.grid(row=0, column=3, sticky="ew")
        self.height_entry.insert(0, "1080")

        # Carpeta de salida
        ctk.CTkLabel(
            self.sidebar, text="Carpeta de salida", font=ctk.CTkFont(weight="bold")
        ).grid(row=7, column=0, padx=20, pady=(15, 0), sticky="w")

        self.output_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.output_frame.grid(row=8, column=0, padx=20, pady=5, sticky="ew")
        self.output_frame.grid_columnconfigure(0, weight=1)

        self.output_label = ctk.CTkLabel(
            self.output_frame,
            text="Misma carpeta que el origen",
            anchor="w",
            text_color="gray",
        )
        self.output_label.grid(row=0, column=0, sticky="ew")

        ctk.CTkButton(
            self.output_frame,
            text="Cambiar",
            width=80,
            command=self._choose_output_dir,
        ).grid(row=0, column=1, padx=(10, 0))

        # Botón convertir
        self.convert_btn = ctk.CTkButton(
            self.sidebar,
            text="Convertir a WebP",
            font=ctk.CTkFont(size=14, weight="bold"),
            height=40,
            command=self._start_conversion,
        )
        self.convert_btn.grid(row=9, column=0, padx=20, pady=(25, 10), sticky="ew")

        # Botón tema
        self.appearance_option = ctk.CTkOptionMenu(
            self.sidebar,
            values=["System", "Light", "Dark"],
            command=ctk.set_appearance_mode,
            width=120,
        )
        self.appearance_option.grid(row=11, column=0, padx=20, pady=(10, 20), sticky="sw")

        # ---------- Panel derecho (archivos, preview y log) ----------
        self.main_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=15, pady=15)
        self.main_frame.grid_columnconfigure(0, weight=2)
        self.main_frame.grid_columnconfigure(1, weight=1)
        self.main_frame.grid_rowconfigure(1, weight=2)
        self.main_frame.grid_rowconfigure(3, weight=1)

        # Header de archivos
        self.files_header = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.files_header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 5))
        self.files_header.grid_columnconfigure(0, weight=1)

        self.stats_label = ctk.CTkLabel(
            self.files_header, text="0 archivos", font=ctk.CTkFont(weight="bold")
        )
        self.stats_label.grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            self.files_header,
            text="Añadir imágenes",
            width=120,
            command=self._add_files,
        ).grid(row=0, column=1, padx=(5, 0))

        ctk.CTkButton(
            self.files_header,
            text="Limpiar",
            width=80,
            fg_color="transparent",
            border_width=2,
            command=self._clear_files,
        ).grid(row=0, column=2, padx=(5, 0))

        # Lista de archivos con scroll
        self.files_list_frame = ctk.CTkScrollableFrame(self.main_frame, label_text="Archivos cargados")
        self.files_list_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 10), pady=(0, 10))
        self.files_list_frame.grid_columnconfigure(0, weight=1)

        # Panel de previsualización
        self.preview_frame = ctk.CTkFrame(self.main_frame)
        self.preview_frame.grid(row=1, column=1, sticky="nsew", pady=(0, 10))
        self.preview_frame.grid_columnconfigure(0, weight=1)
        self.preview_frame.grid_rowconfigure(0, weight=1)

        self.preview_container = ctk.CTkFrame(self.preview_frame, fg_color="transparent")
        self.preview_container.grid(row=0, column=0, sticky="nsew", padx=15, pady=15)
        self.preview_container.grid_rowconfigure(0, weight=1)
        self.preview_container.grid_columnconfigure(0, weight=1)

        self.preview_label = ctk.CTkLabel(
            self.preview_container,
            text="Selecciona una imagen\npara ver la vista previa",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self.preview_label.grid(row=0, column=0, sticky="nsew")

        self.preview_info = ctk.CTkLabel(
            self.preview_container,
            text="",
            font=ctk.CTkFont(size=11),
            justify="center",
        )
        self.preview_info.grid(row=1, column=0, pady=(10, 0))

        # Progreso
        self.progress = ctk.CTkProgressBar(self.main_frame, mode="determinate")
        self.progress.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        self.progress.set(0)

        # Log / resultados
        self.log_box = ctk.CTkTextbox(self.main_frame, wrap="word", state="disabled")
        self.log_box.grid(row=3, column=0, columnspan=2, sticky="nsew")

    # ------------------------------------------------------------------
    # Eventos de UI
    # ------------------------------------------------------------------
    def _on_quality_changed(self, value):
        self.quality_label.configure(text=f"{int(value)}")

    def _toggle_resize(self):
        state = "normal" if self.resize_checkbox.get() else "disabled"
        self.width_entry.configure(state=state)
        self.height_entry.configure(state=state)

    def _choose_output_dir(self):
        directory = filedialog.askdirectory(title="Seleccionar carpeta de salida")
        if directory:
            self.output_dir = directory
            display = directory if len(directory) < 45 else "..." + directory[-42:]
            self.output_label.configure(text=display, text_color="white")

    # ------------------------------------------------------------------
    # Gestión de archivos
    # ------------------------------------------------------------------
    def _add_files(self):
        filetypes = [
            ("Imágenes", "*.jpg *.jpeg *.png *.bmp *.tiff *.tif *.gif *.webp"),
            ("Todos los archivos", "*.*"),
        ]
        selected = filedialog.askopenfilenames(
            title="Seleccionar imágenes",
            filetypes=filetypes,
        )
        added = 0
        for path in selected:
            if Path(path).suffix.lower() in SUPPORTED_EXTENSIONS and path not in self.files:
                self.files.append(path)
                added += 1

        if added:
            self._refresh_files_list()

    def _clear_files(self):
        self.files.clear()
        self.thumbnail_images.clear()
        self.selected_index = -1
        self.preview_image = None
        self._refresh_files_list()
        self._clear_preview()

    def _remove_file(self, index: int):
        if 0 <= index < len(self.files):
            path = self.files.pop(index)
            self.thumbnail_images.pop(path, None)
            if self.selected_index == index:
                self.selected_index = -1
                self._clear_preview()
            elif self.selected_index > index:
                self.selected_index -= 1
            self._refresh_files_list()

    def _refresh_files_list(self):
        # Limpiar widgets existentes
        for widget in self.file_item_widgets:
            widget.destroy()
        self.file_item_widgets.clear()

        for index, path in enumerate(self.files):
            item = self._create_file_item(index, path)
            item.grid(row=index, column=0, sticky="ew", pady=2)
            self.file_item_widgets.append(item)

        self._update_stats()

    def _create_file_item(self, index: int, path: str) -> ctk.CTkFrame:
        frame = ctk.CTkFrame(self.files_list_frame)
        frame.grid_columnconfigure(1, weight=1)

        # Miniatura
        thumb = self._load_thumbnail(path, THUMB_SIZE)
        thumb_label = ctk.CTkLabel(frame, image=thumb, text="")
        thumb_label.grid(row=0, column=0, padx=(8, 10), pady=6)

        # Nombre del archivo
        name_label = ctk.CTkLabel(
            frame,
            text=Path(path).name,
            anchor="w",
            font=ctk.CTkFont(size=12),
        )
        name_label.grid(row=0, column=1, sticky="ew", padx=(0, 10))

        # Botón eliminar
        remove_btn = ctk.CTkButton(
            frame,
            text="✕",
            width=28,
            height=28,
            fg_color="transparent",
            hover_color=("#e5e5e5", "#3a3a3a"),
            text_color=("gray10", "gray90"),
            command=lambda idx=index: self._remove_file(idx),
        )
        remove_btn.grid(row=0, column=2, padx=(0, 8))

        # Selección al hacer clic en cualquier parte del item
        for widget in (frame, thumb_label, name_label):
            widget.bind("<Button-1>", lambda event, idx=index: self._select_file(idx))
            widget.configure(cursor="hand2")

        # Resaltar si está seleccionado
        if index == self.selected_index:
            frame.configure(fg_color=("#d6e4ff", "#2b3a5c"), border_width=2)

        return frame

    def _select_file(self, index: int):
        if not (0 <= index < len(self.files)):
            return
        self.selected_index = index
        self._refresh_files_list()  # actualiza resaltado
        self._show_preview(self.files[index])

    # ------------------------------------------------------------------
    # Thumbnails y previsualización
    # ------------------------------------------------------------------
    def _load_thumbnail(self, path: str, size: int) -> ctk.CTkImage:
        if path in self.thumbnail_images:
            return self.thumbnail_images[path]

        try:
            with Image.open(path) as img:
                # Usar primer frame para GIFs animados
                if getattr(img, "is_animated", False):
                    img = next(iter(ImageSequence.Iterator(img)))
                if img.mode not in ("RGB", "RGBA"):
                    img = img.convert("RGB")
                img.thumbnail((size, size), LANCZOS)
                ctk_image = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
        except Exception:
            # Thumbnail de fallback
            fallback = Image.new("RGB", (size, size), color=(80, 80, 80))
            ctk_image = ctk.CTkImage(light_image=fallback, dark_image=fallback, size=(size, size))

        self.thumbnail_images[path] = ctk_image
        return ctk_image

    def _show_preview(self, path: str):
        try:
            with Image.open(path) as img:
                if getattr(img, "is_animated", False):
                    img = next(iter(ImageSequence.Iterator(img)))
                if img.mode not in ("RGB", "RGBA"):
                    img = img.convert("RGB")

                original_size = img.size
                img.thumbnail((PREVIEW_SIZE, PREVIEW_SIZE), LANCZOS)

                self.preview_image = ctk.CTkImage(
                    light_image=img, dark_image=img, size=img.size
                )
                self.preview_label.configure(image=self.preview_image, text="")

                file_size = Path(path).stat().st_size
                info_text = (
                    f"{Path(path).name}\n"
                    f"{original_size[0]} × {original_size[1]} px  •  "
                    f"{self._human_size(file_size)}"
                )
                self.preview_info.configure(text=info_text, text_color=("gray10", "gray90"))
        except Exception as exc:
            self._clear_preview()
            self.preview_info.configure(text=f"No se pudo cargar la vista previa\n{exc}")

    def _clear_preview(self):
        self.preview_label.configure(image=None, text="Selecciona una imagen\npara ver la vista previa")
        self.preview_info.configure(text="")
        self.preview_image = None

    def _update_stats(self):
        self.stats_label.configure(text=f"{len(self.files)} archivo(s)")

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------
    def _log(self, message: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", message + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("0.0", "end")
        self.log_box.configure(state="disabled")

    # ------------------------------------------------------------------
    # Conversión
    # ------------------------------------------------------------------
    def _start_conversion(self):
        if not self.files:
            messagebox.showwarning("Sin archivos", "Añade al menos una imagen.")
            return

        resize_enabled = bool(self.resize_checkbox.get())
        max_width = None
        max_height = None

        if resize_enabled:
            try:
                max_width = int(self.width_entry.get())
                max_height = int(self.height_entry.get())
                if max_width <= 0 or max_height <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror(
                    "Error", "Los valores de ancho y alto deben ser números positivos."
                )
                return

        quality = int(self.quality_var.get())

        self.convert_btn.configure(state="disabled", text="Convirtiendo...")
        self.progress.set(0)
        self._clear_log()
        self._log("Iniciando conversión...")

        thread = threading.Thread(
            target=self._convert_worker,
            args=(self.files.copy(), quality, max_width, max_height),
            daemon=True,
        )
        thread.start()

    def _convert_worker(self, files, quality, max_width, max_height):
        total = len(files)
        ok = 0
        errors = 0

        for idx, path in enumerate(files, start=1):
            result = self._process_image(path, quality, max_width, max_height)
            if result:
                ok += 1
                self.after(0, lambda r=result: self._log(f"✅ {r}"))
            else:
                errors += 1
                filename = Path(path).name
                self.after(0, lambda f=filename: self._log(f"❌ Error con {f}"))

            progress = idx / total
            self.after(0, lambda p=progress: self.progress.set(p))

        self.after(0, lambda: self._conversion_finished(ok, errors))

    def _process_image(self, path: str, quality: int, max_width, max_height) -> str | None:
        try:
            source = Path(path)
            output_dir = Path(self.output_dir) if self.output_dir else source.parent
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / f"{source.stem}.webp"

            with Image.open(path) as img:
                # Convertir a RGB/RGBA según corresponda para WebP
                if img.mode in ("P", "L", "LA"):
                    img = img.convert("RGBA" if "A" in img.mode or img.mode == "P" else "RGB")
                elif img.mode not in ("RGB", "RGBA"):
                    img = img.convert("RGB")

                # Para GIFs animados, tomamos el primer frame
                if getattr(img, "is_animated", False):
                    img = next(iter(ImageSequence.Iterator(img)))
                    if img.mode not in ("RGB", "RGBA"):
                        img = img.convert("RGB")

                # Redimensionar manteniendo proporción
                if max_width and max_height:
                    img.thumbnail((max_width, max_height), LANCZOS)

                img.save(output_path, "WEBP", quality=quality, method=6)

            original_size = source.stat().st_size
            new_size = output_path.stat().st_size
            saved = (1 - new_size / original_size) * 100 if original_size else 0

            return (
                f"{source.name}  →  {output_path.name}  "
                f"({self._human_size(original_size)} → {self._human_size(new_size)}, "
                f"ahorro {saved:.1f}%)"
            )
        except Exception as exc:
            self.after(0, lambda e=exc: self._log(f"   Detalle: {e}"))
            return None

    def _conversion_finished(self, ok: int, errors: int):
        self.convert_btn.configure(state="normal", text="Convertir a WebP")
        self._log("-" * 50)
        self._log(f"Completado: {ok} éxito(s), {errors} error(es).")
        if ok and errors == 0:
            messagebox.showinfo("Listo", f"Se convirtieron {ok} imagen(es) correctamente.")
        elif errors:
            messagebox.showwarning(
                "Finalizado con errores",
                f"Éxitos: {ok}\nErrores: {errors}\nRevisa el registro para más detalles.",
            )

    @staticmethod
    def _human_size(size_bytes: int) -> str:
        for unit in ("B", "KB", "MB", "GB"):
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} TB"


def main():
    app = Image2WebPApp()
    app.mainloop()


if __name__ == "__main__":
    main()
