from PySide6.QtWidgets import (
    QApplication, QMainWindow, QPushButton, QWidget, QVBoxLayout, QHBoxLayout,
    QFrame, QLabel, QStackedWidget, QCheckBox, QLineEdit, QTextEdit, QFileDialog,
    QTableWidget, QTableWidgetItem, QMessageBox, QScrollArea, QComboBox
)

from PySide6.QtCore import QPropertyAnimation, QEasingCurve, Qt, Signal, QTimer, QUrl, QSize
from PySide6.QtGui import QPixmap, QFont, QIcon
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput
import sys
import os
import json
from recetario import conectar, crear_tablas
import logica

def resource_path(relative_path):
    import sys, os
    if hasattr(sys, '_MEIPASS'):  # cuando está empaquetado con PyInstaller
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

class PaginaPrincipal(QWidget):
    ver_receta_signal = Signal(logica.Receta)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        self.titulo = QLabel("¡La Receta del Día!")
        self.titulo.setFont(QFont("Segoe UI", 48, QFont.Bold))
        self.titulo.setAlignment(Qt.AlignCenter)

        self.lbl_nombre = QLabel("Cargando...")
        self.lbl_nombre.setFont(QFont("Segoe UI", 32))
        self.lbl_nombre.setAlignment(Qt.AlignCenter)

        self.lbl_img = QLabel()
        self.lbl_img.setFixedSize(500, 500)
        self.lbl_img.setAlignment(Qt.AlignCenter)

        self.btn_ver = QPushButton("Ver Receta Completa")
        self.btn_ver.setStyleSheet('''            QPushButton {
                background-color: #8A2BE2;
                color: white;
                border: none;
                padding: 15px 30px;
                border-radius: 20px;
                font-size: 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #9966CC;
            }
        ''')
        self.btn_ver.clicked.connect(self.ver_receta)

        layout.addWidget(self.titulo)
        layout.addWidget(self.lbl_nombre)
        layout.addWidget(self.lbl_img)
        layout.addWidget(self.btn_ver)
        self.receta_del_dia = None

    def set_receta_del_dia(self, receta):
        self.receta_del_dia = receta
        if receta:
            self.lbl_nombre.setText(receta.nombre)
            ruta_img = resource_path(receta.imagen) if receta.imagen else ""
            if ruta_img and os.path.exists(ruta_img):
                pix = QPixmap(ruta_img).scaled(500, 500, Qt.KeepAspectRatio)
                self.lbl_img.setPixmap(pix)
            else:
                self.lbl_img.setText("Imagen no encontrada")
        else:
            self.lbl_nombre.setText("No hay recetas disponibles")
            self.lbl_img.setText("Agrega una receta para empezar")

    def ver_receta(self):
        if self.receta_del_dia:
            self.ver_receta_signal.emit(self.receta_del_dia)

class PaginaRecetas(QWidget):
    editar_receta_signal = Signal(logica.Receta)

    def __init__(self):
        super().__init__()
        self.categoria_actual = "Todas"
        self.theme = {}
        self.filter_buttons = {}
        layout = QVBoxLayout(self)
        
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("🔍 Buscar receta...")
        self.search_bar.textChanged.connect(self.on_search_text_changed)
        layout.addWidget(self.search_bar)

        self.filter_layout = QHBoxLayout()
        layout.addLayout(self.filter_layout)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.container = QWidget()
        self.scroll_layout = QVBoxLayout(self.container)
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll)
        
        self.setup_filter_buttons()
        self.mostrar_recetas()

    def setup_filter_buttons(self):
        categorias = ["Todas", "Favoritos"] + logica.obtener_todos_los_tags()
        self.filter_buttons = {}
        for categoria in categorias:
            btn = QPushButton(categoria)
            btn.clicked.connect(lambda _, c=categoria: self.filtrar_por_categoria(c))
            self.filter_layout.addWidget(btn)
            self.filter_buttons[categoria] = btn

    def update_theme(self, theme):
        self.theme = theme
        self.search_bar.setStyleSheet(f'''            QLineEdit {{
                border: 2px solid {theme["boton_menu_fondo"]};
                border-radius: 8px;
                padding: 5px;
                background-color: {theme["search_fondo"]};
                color: {theme["texto_principal"]};
            }}
        ''')
        self.actualizar_estilo_filtros()

    def actualizar_estilo_filtros(self):
        if not self.theme:
            return
        for categoria, btn in self.filter_buttons.items():
            if categoria == self.categoria_actual:
                btn.setStyleSheet(f'''                    QPushButton {{
                        background-color: {self.theme["boton_activo_fondo"]};
                        color: {self.theme.get("boton_activo_texto", self.theme["filtro_texto"])};
                        border: none;
                        padding: 8px 16px;
                        border-radius: 15px;
                        font-weight: bold;
                    }}
                ''')
            else:
                btn.setStyleSheet(f'''                    QPushButton {{
                        background-color: {self.theme["filtro_fondo"]};
                        color: {self.theme["filtro_texto"]};
                        border: none;
                        padding: 8px 16px;
                        border-radius: 15px;
                        font-weight: bold;
                    }}
                    QPushButton:hover {{
                        background-color: {self.theme["filtro_hover"]};
                    }}
                ''')

    def filtrar_por_categoria(self, categoria):
        self.categoria_actual = categoria
        self.actualizar_estilo_filtros()
        self.mostrar_recetas()

    def on_search_text_changed(self):
        self.mostrar_recetas()

    def toggle_favorito_clicked(self, receta_id):
        logica.toggle_favorito(receta_id)
        self.mostrar_recetas()

    def mostrar_recetas(self, receta_especifica=None):
        while self.scroll_layout.count():
            item = self.scroll_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if receta_especifica:
            recetas = [receta_especifica]
        else:
            search_text = self.search_bar.text()
            recetas = logica.obtener_recetas(search_text, self.categoria_actual)

        if not recetas:
            self.scroll_layout.addWidget(QLabel("No se encontraron recetas 🍳"))
            return

        for receta in recetas:
            frame = QFrame()
            frame.setStyleSheet("background-color:#3A3A3A; border-radius:22px; padding:8px;")
            vbox_frame = QVBoxLayout(frame)

            h_titulo = QHBoxLayout()
            lbl_nombre = QLabel(f"🧾 {receta.nombre}")
            lbl_nombre.setFont(QFont("Segoe UI", 38, QFont.Bold))
            lbl_nombre.setStyleSheet("color: white;")
            
            btn_favorito = QPushButton("❤️" if receta.favorito else "🤍")
            btn_favorito.setFixedSize(50, 50)
            btn_favorito.setStyleSheet(f"font-size: 24px; border: none; background-color: transparent; color: {'red' if receta.favorito else 'white'};")
            btn_favorito.clicked.connect(lambda _, r_id=receta.id: self.toggle_favorito_clicked(r_id))

            btn_editar = QPushButton("✏️")
            btn_editar.setFont(QFont("Segoe UI", 8))
            btn_editar.setFixedSize(50, 30)
            btn_editar.setStyleSheet("background-color: white; color: black; border-radius: 8px;")
            btn_editar.clicked.connect(lambda _, r=receta: self.editar_receta(r))

            btn_borrar = QPushButton("❌")
            btn_borrar.setFont(QFont("Segoe UI", 8))
            btn_borrar.setFixedSize(50, 30)
            btn_borrar.setStyleSheet("background-color: white; color: black; border-radius: 8px;")
            btn_borrar.clicked.connect(lambda _, id_receta=receta.id: self.borrar_receta(id_receta))
            
            h_titulo.addWidget(lbl_nombre)
            h_titulo.addWidget(btn_favorito)
            h_titulo.addStretch()
            h_titulo.addWidget(btn_editar)
            h_titulo.addWidget(btn_borrar)
            vbox_frame.addLayout(h_titulo)

            h_contenido = QHBoxLayout()

            ruta_img = resource_path(receta.imagen) if receta.imagen else ""
            if ruta_img and os.path.exists(ruta_img):
                pix = QPixmap(ruta_img).scaled(500, 500, Qt.KeepAspectRatio)
                lbl_img = QLabel()
                lbl_img.setPixmap(pix)
                h_contenido.addWidget(lbl_img)
            else:
                lbl_img = QLabel("Imagen no encontrada")
                lbl_img.setStyleSheet("color: white;")
                h_contenido.addWidget(lbl_img)

            v_texto = QVBoxLayout()
            lbl_ingt = QLabel("🧂 Ingredientes:")
            lbl_ingt.setFont(QFont("Segoe UI", 24, QFont.Bold))
            lbl_ingt.setStyleSheet("color: white;")
            
            ingredientes_texto = "\n".join(f"• {ing}" for ing in receta.ingredientes)
            lbl_ing = QLabel(ingredientes_texto)
            lbl_ing.setFont(QFont("Segoe UI", 20))
            lbl_ing.setStyleSheet("color: white;")
            lbl_ing.setWordWrap(True)
            lbl_ing.setAlignment(Qt.AlignLeft)
            v_texto.addWidget(lbl_ingt)
            v_texto.addWidget(lbl_ing)

            h_contenido.addLayout(v_texto)
            vbox_frame.addLayout(h_contenido)

            lbl_pasost = QLabel("👨‍🍳 Pasos:")
            lbl_pasost.setFont(QFont("Segoe UI", 24, QFont.Bold))
            lbl_pasost.setStyleSheet("color: white;")
            vbox_frame.addWidget(lbl_pasost)

            pasos_texto = "\n".join(f"{i+1}. {paso}" for i, paso in enumerate(receta.pasos))
            lbl_pasos = QLabel(pasos_texto)
            lbl_pasos.setFont(QFont("Segoe UI", 20))
            lbl_pasos.setStyleSheet("color: white;")
            lbl_pasos.setWordWrap(True)
            lbl_pasos.setAlignment(Qt.AlignLeft)
            vbox_frame.addWidget(lbl_pasos)

            self.scroll_layout.addWidget(frame)

    def editar_receta(self, receta):
        self.editar_receta_signal.emit(receta)

    def borrar_receta(self, id_receta):
        resp = QMessageBox.question(
            self, "Eliminar receta",
            "¿Seguro que quieres eliminar esta receta?",
            QMessageBox.Yes | QMessageBox.No
        )
        if resp == QMessageBox.Yes:
            exito, mensaje = logica.borrar_receta(id_receta)
            if exito:
                QMessageBox.information(self, "Eliminado", mensaje)
                self.mostrar_recetas()
            else:
                QMessageBox.warning(self, "Error", mensaje)

class PaginaInventario(QWidget):
    editar_ingrediente_signal = Signal(logica.Ingrediente)

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        self.tabla = QTableWidget()
        layout.addWidget(self.tabla)
        self.cargar_ingredientes()

    def cargar_ingredientes(self):
        ingredientes = logica.obtener_ingredientes()

        self.tabla.setRowCount(len(ingredientes))
        self.tabla.setColumnCount(5)
        self.tabla.setHorizontalHeaderLabels(["Nombre", "Cantidad", "Vencimiento", "", ""])

        for i, ingrediente in enumerate(ingredientes):
            self.tabla.setItem(i, 0, QTableWidgetItem(ingrediente.nombre))
            self.tabla.setItem(i, 1, QTableWidgetItem(str(ingrediente.cantidad)))
            self.tabla.setItem(i, 2, QTableWidgetItem(ingrediente.fecha_vencimiento))

            btn_editar = QPushButton("✏️")
            btn_editar.clicked.connect(lambda _, ing=ingrediente: self.editar_ingrediente(ing))
            self.tabla.setCellWidget(i, 3, btn_editar)

            btn_borrar = QPushButton("❌")
            btn_borrar.clicked.connect(lambda _, id_ing=ingrediente.id: self.borrar_ingrediente(id_ing))
            self.tabla.setCellWidget(i, 4, btn_borrar)

    def editar_ingrediente(self, ingrediente):
        self.editar_ingrediente_signal.emit(ingrediente)

    def borrar_ingrediente(self, id_ing):
        resp = QMessageBox.question(self, "Confirmar", "¿Seguro que quieres eliminar este ingrediente?",
                                    QMessageBox.Yes | QMessageBox.No)
        if resp == QMessageBox.Yes:
            exito, mensaje = logica.borrar_ingrediente(id_ing)
            if exito:
                self.cargar_ingredientes()
            else:
                QMessageBox.warning(self, "Error", mensaje)

class PaginaNuevaReceta(QWidget):
    receta_agregada = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        self.nombre = QLineEdit(); self.nombre.setPlaceholderText("Nombre de la receta")
        self.nombre.textChanged.connect(self._actualizar_estado_boton_guardar)

        self.tags_layout = QHBoxLayout()
        self.tags_checkboxes = []
        all_tags = logica.obtener_todos_los_tags()
        for tag in all_tags:
            checkbox = QCheckBox(tag)
            checkbox.setStyleSheet("""                QCheckBox {
                    spacing: 5px;
                }
                QCheckBox::indicator {
                    width: 18px;
                    height: 18px;
                    border-radius: 4px;
                    border: 2px solid #8A2BE2;
                    background-color: transparent;
                }
                QCheckBox::indicator:checked {
                    background-color: #8A2BE2;
                    border: 2px solid #8A2BE2;
                    border-radius: 4px;
                }
            """)
            self.tags_layout.addWidget(checkbox)
            self.tags_checkboxes.append(checkbox)

        self.lbl_img = QLabel("Sin imagen seleccionada")
        self.btn_img = QPushButton("🖼 Seleccionar imagen")
        self.btn_img.setStyleSheet("""
                    QPushButton {
                        background-color: #C2C2C2;
                        color: white;
                        font-weight: bold;
                        border: none;
                        border-radius: 8px;
                        padding: 8px 16px;
                    }
                    QPushButton:hover {
                        background-color: #A1A1A1;
                    }
                """)
        self.btn_img.clicked.connect(self.seleccionar_imagen)
        
        self.ingredientes_layout = QVBoxLayout()
        self.ingredientes_container = QWidget()
        self.ingredientes_container.setLayout(self.ingredientes_layout)
        scroll_ingredientes = QScrollArea()
        scroll_ingredientes.setWidgetResizable(True)
        scroll_ingredientes.setWidget(self.ingredientes_container)
        self.btn_add_ingrediente = QPushButton("➕ Añadir Ingrediente")
        self.btn_add_ingrediente.setStyleSheet("""
                            QPushButton {
                                background-color: #C364ED;
                                color: white;
                                font-weight: bold;
                                border: none;
                                border-radius: 8px;
                                padding: 8px 16px;
                            }
                            QPushButton:hover {
                                background-color: #E199FF;
                            }
                        """)
        self.btn_add_ingrediente.clicked.connect(lambda: self.add_ingrediente_input())

        self.pasos_layout = QVBoxLayout()
        self.pasos_container = QWidget()
        self.pasos_container.setLayout(self.pasos_layout)
        scroll_pasos = QScrollArea()
        scroll_pasos.setWidgetResizable(True)
        scroll_pasos.setWidget(self.pasos_container)
        self.btn_add_paso = QPushButton("➕ Añadir Paso")
        self.btn_add_paso.setStyleSheet("""
                                    QPushButton {
                                        background-color: #C364ED;
                                        color: white;
                                        font-weight: bold;
                                        border: none;
                                        border-radius: 8px;
                                        padding: 8px 16px;
                                    }
                                    QPushButton:hover {
                                        background-color: #E199FF;
                                    }
                                """)
        self.btn_add_paso.clicked.connect(lambda: self.add_paso_input())

        self.btn_guardar = QPushButton()
        self.btn_guardar.setStyleSheet("""
                                            QPushButton {
                                                background-color: #4CAF50;
                                                color: white;
                                                font-weight: bold;
                                                border: none;
                                                border-radius: 8px;
                                                padding: 8px 16px;
                                            }
                                            QPushButton:hover {
                                                background-color: #6EBF70;
                                            }
                                        """)
        self.btn_guardar.clicked.connect(self.guardar)
        self.titulo = QLabel()
        layout.addWidget(self.titulo)
        layout.addWidget(self.nombre)
        layout.addLayout(self.tags_layout) # Añadimos el layout de tags
        layout.addWidget(self.btn_img)
        layout.addWidget(self.lbl_img)
        layout.addWidget(QLabel("Ingredientes:"))
        layout.addWidget(scroll_ingredientes)
        layout.addWidget(self.btn_add_ingrediente)
        layout.addWidget(QLabel("Pasos:"))
        layout.addWidget(scroll_pasos)
        layout.addWidget(self.btn_add_paso)
        layout.addWidget(self.btn_guardar)
        layout.addStretch()
        self.id_receta_actual = None
        self.imagen_ruta = None
        self.reset()

    def _actualizar_estado_boton_guardar(self):
        self.btn_guardar.setEnabled(bool(self.nombre.text().strip()))

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item is None:
                continue
            widget = item.widget()
            if widget:
                widget.deleteLater()
            elif item.layout() is not None:
                self._clear_layout(item.layout())

    def add_ingrediente_input(self, texto=""):
        ing_layout = QHBoxLayout()
        line_edit = QLineEdit(texto)
        line_edit.setPlaceholderText("Ingrediente")
        btn_remove = QPushButton("➖")
        ing_layout.addWidget(line_edit)
        ing_layout.addWidget(btn_remove)
        self.ingredientes_layout.addLayout(ing_layout)
        btn_remove.clicked.connect(lambda: self.remove_dynamic_input(ing_layout, self.ingredientes_layout))

    def add_paso_input(self, texto=""):
        paso_layout = QHBoxLayout()
        num_paso = self.pasos_layout.count() + 1
        line_edit = QLineEdit(texto)
        line_edit.setPlaceholderText(f"Paso {num_paso}")
        btn_remove = QPushButton("➖")
        paso_layout.addWidget(line_edit)
        paso_layout.addWidget(btn_remove)
        self.pasos_layout.addLayout(paso_layout)
        btn_remove.clicked.connect(lambda: self.remove_dynamic_input(paso_layout, self.pasos_layout))

    def remove_dynamic_input(self, layout_item, parent_layout):
        if parent_layout.count() > 1:
            self._clear_layout(layout_item)
            parent_layout.removeItem(layout_item)

    def cargar_datos_receta(self, receta):
        self.reset()
        self.id_receta_actual = receta.id
        self.nombre.setText(receta.nombre)

        for checkbox in self.tags_checkboxes:
            if checkbox.text() in receta.tags:
                checkbox.setChecked(True)
            else:
                checkbox.setChecked(False)

        self._clear_layout(self.ingredientes_layout)
        if receta.ingredientes:
            for ing in receta.ingredientes:
                self.add_ingrediente_input(ing)
        else:
            self.add_ingrediente_input()

        self._clear_layout(self.pasos_layout)
        if receta.pasos:
            for paso in receta.pasos:
                self.add_paso_input(paso)
        else:
            self.add_paso_input()

        self.imagen_ruta = receta.imagen
        if receta.imagen and os.path.exists(resource_path(receta.imagen)):
            self.lbl_img.setText(os.path.basename(receta.imagen))
        else:
            self.lbl_img.setText("Sin imagen seleccionada")
        
        self.titulo.setText("📝 Editar Receta")
        self.btn_guardar.setText("💾 Actualizar Receta")
        self._actualizar_estado_boton_guardar()

    def seleccionar_imagen(self):
        archivo,_ = QFileDialog.getOpenFileName(self,"Seleccionar imagen","","Imágenes (*.png *.jpg *.jpeg)")
        if archivo:
            try:
                carpeta_imagenes = "imagenes"
                os.makedirs(carpeta_imagenes, exist_ok=True)
                destino = os.path.join(carpeta_imagenes, os.path.basename(archivo))
                if not os.path.exists(destino):
                    with open(archivo, "rb") as src, open(destino, "wb") as dst:
                        dst.write(src.read())
                self.imagen_ruta = destino
                self.lbl_img.setText(os.path.basename(archivo))
            except Exception as e:
                QMessageBox.warning(self, "Error", f"No se pudo guardar la imagen: {e}")

    def guardar(self):
        nombre = self.nombre.text()
        tags_seleccionados = [cb.text() for cb in self.tags_checkboxes if cb.isChecked()]

        ingredientes = []
        for i in range(self.ingredientes_layout.count()):
            line_edit = self.ingredientes_layout.itemAt(i).itemAt(0).widget()
            if line_edit and line_edit.text().strip():
                ingredientes.append(line_edit.text().strip())
        pasos = []
        for i in range(self.pasos_layout.count()):
            line_edit = self.pasos_layout.itemAt(i).itemAt(0).widget()
            if line_edit and line_edit.text().strip():
                pasos.append(line_edit.text().strip())

        if self.id_receta_actual:
            exito, mensaje = logica.actualizar_receta(self.id_receta_actual, nombre, self.imagen_ruta, ingredientes, pasos, tags_seleccionados)
        else:
            exito, mensaje = logica.agregar_nueva_receta(nombre, self.imagen_ruta, ingredientes, pasos, tags_seleccionados)

        if exito:
            self.receta_agregada.emit()
            QMessageBox.information(self, "Guardado", mensaje)
            self.reset()
            self.parent().parent().setCurrentWidget(self.parent().parent().pagina_recetas)
        else:
            QMessageBox.warning(self, "Error", mensaje)
    
    def reset(self):
        self.id_receta_actual = None
        self.nombre.clear()
        for checkbox in self.tags_checkboxes:
            checkbox.setChecked(False)

        self._clear_layout(self.ingredientes_layout)
        self._clear_layout(self.pasos_layout)

        self.lbl_img.setText("Sin imagen seleccionada")
        self.imagen_ruta = None
        self.titulo.setText("➕ Nueva Receta")
        self.btn_guardar.setText("💾 Guardar Receta")
        self.add_ingrediente_input()
        self.add_paso_input()
        self._actualizar_estado_boton_guardar()

class PaginaAgregarIngrediente(QWidget):
    ingrediente_agregado = Signal()

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        self.nombre = QLineEdit(); self.nombre.setPlaceholderText("Nombre del ingrediente")
        self.nombre.textChanged.connect(self._actualizar_estado_boton_guardar)
        self.cantidad = QLineEdit(); self.cantidad.setPlaceholderText("Cantidad")
        self.fecha = QLineEdit(); self.fecha.setPlaceholderText("Fecha de vencimiento (YYYY-MM-DD)")
        self.btn_guardar = QPushButton()
        self.btn_guardar.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #6EBF70;
            }
        """)
        self.btn_guardar.clicked.connect(self.guardar)

        self.titulo = QLabel()
        layout.addWidget(self.titulo)
        layout.addWidget(self.nombre)
        layout.addWidget(self.cantidad)
        layout.addWidget(self.fecha)
        layout.addWidget(self.btn_guardar)
        layout.addStretch()
        self.id_ingrediente_actual = None
        self.reset()

    def _actualizar_estado_boton_guardar(self):
        self.btn_guardar.setEnabled(bool(self.nombre.text().strip()))

    def cargar_datos_ingrediente(self, ingrediente):
        self.id_ingrediente_actual = ingrediente.id
        self.nombre.setText(ingrediente.nombre)
        self.cantidad.setText(str(ingrediente.cantidad))
        self.fecha.setText(ingrediente.fecha_vencimiento)
        self.titulo.setText("📝 Editar Ingrediente")
        self.btn_guardar.setText("💾 Actualizar Ingrediente")
        self._actualizar_estado_boton_guardar()

    def guardar(self):
        nombre = self.nombre.text()
        cantidad = self.cantidad.text()
        fecha = self.fecha.text()

        if self.id_ingrediente_actual:
            exito, mensaje = logica.actualizar_ingrediente(self.id_ingrediente_actual, nombre, cantidad, fecha)
        else:
            exito, mensaje = logica.agregar_nuevo_ingrediente(nombre, cantidad, fecha)

        if exito:
            self.ingrediente_agregado.emit()
            QMessageBox.information(self, "Guardado", mensaje)
            self.reset()
            self.parent().parent().setCurrentWidget(self.parent().parent().pagina_inventario)
        else:
            QMessageBox.warning(self, "Error", mensaje)

    def reset(self):
        self.id_ingrediente_actual = None
        self.nombre.clear()
        self.cantidad.clear()
        self.fecha.clear()
        self.titulo.setText("🧄 Agregar Ingrediente")
        self.btn_guardar.setText("💾 Guardar Ingrediente")
        self._actualizar_estado_boton_guardar()

class PaginaTemporizador(QWidget):
    def __init__(self):
        super().__init__()
        layout_timer = QVBoxLayout(self)
        layout_timer.setSpacing(10)
        layout_timer.setAlignment(Qt.AlignCenter)

        lbl_timer = QLabel("Temporizador")
        lbl_timer.setFont(QFont("Segoe UI", 34, QFont.Bold))
        lbl_timer.setAlignment(Qt.AlignCenter)
        layout_timer.addWidget(lbl_timer)

        input_layout = QHBoxLayout()
        self.input_minutos = QLineEdit()
        self.input_minutos.setPlaceholderText("Minutos 0 - 1440")
        self.input_segundos = QLineEdit()
        self.input_segundos.setPlaceholderText("Segundos 00 - 59")
        input_layout.addWidget(self.input_minutos)
        input_layout.addWidget(self.input_segundos)
        layout_timer.addLayout(input_layout)

        self.lbl_cuenta = QLabel("00:00")
        self.lbl_cuenta.setFont(QFont("Segoe UI", 48, QFont.Bold))
        self.lbl_cuenta.setAlignment(Qt.AlignCenter)
        layout_timer.addWidget(self.lbl_cuenta)

        btn_layout = QHBoxLayout()
        self.btn_iniciar = QPushButton("▶ Iniciar")
        self.btn_detener = QPushButton("⏹ Detener")
        self.btn_iniciar.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #6EBF70;
            }
        """)
        self.btn_detener.setStyleSheet("""
    QPushButton {
        background-color: #F4320B;
        color: white;
        font-weight: bold;
        border: none;
        border-radius: 8px;
        padding: 8px 16px;
    }
    QPushButton:hover {
        background-color: #A82D14;
    }
""")
        btn_layout.addWidget(self.btn_iniciar)
        btn_layout.addWidget(self.btn_detener)
        layout_timer.addLayout(btn_layout)

        self.timer = QTimer()
        self.timer.setInterval(1000)
        self.tiempo_restante = 0

        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()
        self.player.setAudioOutput(self.audio_output)
        ruta_sonido = resource_path("orb.mp3")
        if os.path.exists(ruta_sonido):
            self.player.setSource(QUrl.fromLocalFile(ruta_sonido))
            self.player.setLoops(QMediaPlayer.Infinite)

        self.timer.timeout.connect(self.actualizar_cuenta)
        self.btn_iniciar.clicked.connect(self.iniciar_timer)
        self.btn_detener.clicked.connect(self.detener_timer)

    def actualizar_cuenta(self):
        if self.tiempo_restante > 0:
            self.tiempo_restante -= 1
            minutos = self.tiempo_restante // 60
            segundos = self.tiempo_restante % 60
            self.lbl_cuenta.setText(f"{minutos:02d}:{segundos:02d}")
        else:
            self.timer.stop()
            self.lbl_cuenta.setText("00:00")
            if os.path.exists(resource_path("orb.mp3")):
                self.player.play()
            msg = QMessageBox(self)
            msg.setWindowTitle("Temporizador")
            msg.setText("¡Tiempo terminado!")
            msg.setStandardButtons(QMessageBox.Ok)
            msg.buttonClicked.connect(lambda _: self.player.stop())
            self.input_segundos.clear()
            self.input_minutos.clear()
            msg.exec()

    def iniciar_timer(self):
        try:
            minutos = int(self.input_minutos.text() or 0)
            if minutos <= 1440:
                segundos = int(self.input_segundos.text() or 0)
                if segundos <= 59:
                    self.tiempo_restante = (minutos * 60) + segundos
                    if self.tiempo_restante > 0:
                        self.lbl_cuenta.setText(f"{minutos:02d}:{segundos:02d}")
                        self.timer.start()
                else:
                    self.input_segundos.clear()
                    self.input_minutos.clear()
                    return QMessageBox.warning(self, "Error", "Ingresa números válidos para minutos y/o segundos")
            else:
                self.input_minutos.clear()
                self.input_segundos.clear()
                return QMessageBox.warning(self, "Error", "Ingresa números válidos para minutos y/o segundos")
        except ValueError:
            self.input_minutos.clear()
            self.input_segundos.clear()
            QMessageBox.warning(self, "Error", "Ingresa números válidos para minutos y/o segundos")

    def detener_timer(self):
        self.timer.stop()
        self.tiempo_restante = 0
        self.lbl_cuenta.setText("00:00")
        self.player.stop()
        self.input_segundos.clear()
        self.input_minutos.clear()

class Switch(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(50, 25)
        self.checkbox = QCheckBox(self)
        self.checkbox.setGeometry(0, 0, 50, 25)
        self.checkbox.setStyleSheet('''            QCheckBox::indicator {
                width: 50px;
                height: 25px;
            }
            QCheckBox::indicator:unchecked {
                background-color: #ccc;
                border-radius: 12px;
            }
            QCheckBox::indicator:checked {
                background-color: #4CAF50;
                border-radius: 12px;
            }
        ''')

    def isChecked(self):
        return self.checkbox.isChecked()

    def stateChanged(self, func):
        self.checkbox.stateChanged.connect(func)

class PaginaAjustes(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        layout_ajustes = QVBoxLayout(self)
        layout_ajustes.setContentsMargins(20, 20, 20, 20)
        layout_ajustes.setSpacing(15)

        lbl_titulo = QLabel("<h2>⚙️ Ajustes</h2>")
        layout_ajustes.addWidget(lbl_titulo)

        layout_fullscreen = QHBoxLayout()
        lbl_fullscreen = QLabel("PANTALLA COMPLETA")
        lbl_fullscreen.setFont(QFont("Segoe UI", 24, QFont.Bold))
        layout_fullscreen.addWidget(lbl_fullscreen, alignment=Qt.AlignLeft)
        layout_fullscreen.addStretch()
        self.switch_fullscreen = Switch()
        self.switch_fullscreen.checkbox.setChecked(False)
        self.switch_fullscreen.stateChanged(self.main_window.toggle_fullscreen)
        layout_fullscreen.addWidget(self.switch_fullscreen, alignment=Qt.AlignRight)
        layout_ajustes.addLayout(layout_fullscreen)

        layout_theme = QHBoxLayout()
        lbl_theme = QLabel("MODO OSCURO")
        lbl_theme.setFont(QFont("Segoe UI", 24, QFont.Bold))
        layout_theme.addWidget(lbl_theme, alignment=Qt.AlignLeft)
        layout_theme.addStretch()
        self.switch_theme = Switch()
        self.switch_theme.checkbox.setChecked(True)
        self.switch_theme.stateChanged(self.main_window.toggle_theme)
        layout_theme.addWidget(self.switch_theme, alignment=Qt.AlignRight)
        layout_ajustes.addLayout(layout_theme)

        layout_ajustes.addStretch()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("RECETARIO ESCARPIN ")
        self.setWindowIcon(QIcon(resource_path("iconos/-meal_89750.png")))

        self.MODO_OSCURO = {
            "fondo_principal": "#1e1e1e",
            "texto_principal": "white",
            "fondo_menu": "#3A3A3A",
            "boton_menu_fondo": "#8A2BE2",
            "boton_menu_texto": "white",
            "boton_menu_hover": "#9966CC",
            "boton_activo_fondo": "#9966CC",
            "boton_activo_texto": "white",
            "filtro_fondo": "#8A2BE2",
            "filtro_texto": "white",
            "filtro_hover": "#9966CC",
            "search_fondo": "#2D2D44",
        }

        self.MODO_CLARO = {
            "fondo_principal": "#f0f0f0",
            "texto_principal": "black",
            "fondo_menu": "#e0e0e0",
            "boton_menu_fondo": "#8A2BE2",
            "boton_menu_texto": "white",
            "boton_menu_hover": "#9966CC",
            "boton_activo_fondo": "#D7BDE2",
            "boton_activo_texto": "black",
            "filtro_fondo": "#8A2BE2",
            "filtro_texto": "white",
            "filtro_hover": "#9966CC",
            "search_fondo": "#e0e0e0",
        }

        self.setFixedSize(1280, 800)
        qt_rectangle = self.frameGeometry()
        centro_pantalla = QApplication.primaryScreen().availableGeometry().center()
        qt_rectangle.moveCenter(centro_pantalla)
        self.move(qt_rectangle.topLeft())

        self.central = QWidget()
        self.setCentralWidget(self.central)
        self.layout = QHBoxLayout(self.central)
        self.layout.setContentsMargins(0, 0, 0, 0)

        self.menu_lateral = QFrame()
        self.menu_lateral.setFixedWidth(0)
        self.menu_layout = QVBoxLayout(self.menu_lateral)
        self.menu_layout.setContentsMargins(0, 20, 0, 5)

        self.botones = {
            "Inicio": QPushButton("INICIO"),
            "Recetas": QPushButton("RECETAS"),
            "Inventario": QPushButton("INVENTARIO"),
            "Nueva Receta": QPushButton("NUEVA RECETA"),
            "Agregar Ingrediente": QPushButton("NUEVO INGREDIENTE"),
            "Temporizador": QPushButton("TEMPORIZADOR"),
            "Ajustes": QPushButton("AJUSTES"),
            "Salir": QPushButton("SALIR")
        }

        self.botones["Inicio"].setIcon(QIcon(resource_path("iconos/Inicio.png")))
        self.botones["Recetas"].setIcon(QIcon(resource_path("iconos/Recetas.png")))
        self.botones["Inventario"].setIcon(QIcon(resource_path("iconos/Inventario.png")))
        self.botones["Nueva Receta"].setIcon(QIcon(resource_path("iconos/Nueva receta.png")))
        self.botones["Agregar Ingrediente"].setIcon(QIcon(resource_path("iconos/Nuevo ingrediente.png")))
        self.botones["Temporizador"].setIcon(QIcon(resource_path("iconos/Temporizador.png")))
        self.botones["Ajustes"].setIcon(QIcon(resource_path("iconos/Ajustes.png")))
        self.botones["Salir"].setIcon(QIcon(resource_path("iconos/Salir.png")))

        for boton in self.botones.values():
            boton.setIconSize(QSize(24, 24))
            boton.setMinimumSize(QSize(250,40))

        for nombre, boton in self.botones.items():
            if nombre != "Salir":
                self.menu_layout.addWidget(boton)
            else:
                self.menu_layout.addStretch()
                self.menu_layout.addWidget(boton)

        self.contenido = QWidget()
        self.content_layout = QVBoxLayout(self.contenido)
        self.btn_menu = QPushButton("☰")
        self.btn_menu.setFixedSize(40, 40)
        self.btn_menu.setStyleSheet('''            QPushButton {
                background-color: #8A2BE2;
                color: white;
                border: none;
                border-radius: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #9966CC;
            }
        ''')
        self.btn_menu.clicked.connect(self.toggle_menu)
        self.content_layout.addWidget(self.btn_menu, alignment=Qt.AlignLeft)

        self.paginas = QStackedWidget()
        self.content_layout.addWidget(self.paginas)

        self.pagina_principal = PaginaPrincipal()
        self.pagina_recetas = PaginaRecetas()
        self.pagina_inventario = PaginaInventario()
        self.pagina_nueva = PaginaNuevaReceta()
        self.pagina_agregar = PaginaAgregarIngrediente()
        self.pagina_temporizador = PaginaTemporizador()
        self.pagina_ajustes = PaginaAjustes(self)

        self.paginas.addWidget(self.pagina_principal)
        self.paginas.addWidget(self.pagina_recetas)
        self.paginas.addWidget(self.pagina_inventario)
        self.paginas.addWidget(self.pagina_nueva)
        self.paginas.addWidget(self.pagina_agregar)
        self.paginas.addWidget(self.pagina_temporizador)
        self.paginas.addWidget(self.pagina_ajustes)

        self.pagina_principal.ver_receta_signal.connect(self.mostrar_receta_especifica)
        self.pagina_agregar.ingrediente_agregado.connect(self.pagina_inventario.cargar_ingredientes)
        self.pagina_nueva.receta_agregada.connect(self.pagina_recetas.mostrar_recetas)
        self.pagina_recetas.editar_receta_signal.connect(self.abrir_editor_receta)
        self.pagina_inventario.editar_ingrediente_signal.connect(self.abrir_editor_ingrediente)

        self.layout.addWidget(self.menu_lateral)
        self.layout.addWidget(self.contenido)

        self.boton_activo = "Inicio"

        self.botones["Inicio"].clicked.connect(lambda: self.cambiar_pagina("Inicio", self.pagina_principal))
        self.botones["Recetas"].clicked.connect(lambda: self.cambiar_pagina("Recetas", self.pagina_recetas))
        self.botones["Inventario"].clicked.connect(lambda: self.cambiar_pagina("Inventario", self.pagina_inventario))
        self.botones["Nueva Receta"].clicked.connect(lambda: self.cambiar_pagina("Nueva Receta", self.pagina_nueva, self.pagina_nueva.reset))
        self.botones["Agregar Ingrediente"].clicked.connect(lambda: self.cambiar_pagina("Agregar Ingrediente", self.pagina_agregar, self.pagina_agregar.reset))
        self.botones["Temporizador"].clicked.connect(lambda: self.cambiar_pagina("Temporizador", self.pagina_temporizador))
        self.botones["Ajustes"].clicked.connect(lambda: self.cambiar_pagina("Ajustes", self.pagina_ajustes))
        self.botones["Salir"].clicked.connect(self.close)

        self.anim = QPropertyAnimation(self.menu_lateral, b"maximumWidth")
        self.anim.setDuration(300)
        self.anim.setEasingCurve(QEasingCurve.InOutQuart)

        self.paginas.setCurrentWidget(self.pagina_principal)
        self.aplicar_configuracion_guardada()

    def cambiar_pagina(self, nombre_boton, pagina, callback=None):
        self.boton_activo = nombre_boton
        if callback:
            callback()
        self.paginas.setCurrentWidget(pagina)
        self.actualizar_estilo_botones()

    def actualizar_estilo_botones(self):
        theme = self.MODO_OSCURO if self.pagina_ajustes.switch_theme.isChecked() else self.MODO_CLARO
        for nombre, boton in self.botones.items():
            if nombre == self.boton_activo:
                boton.setStyleSheet(f'''                    QPushButton {{
                        background-color: {theme["boton_activo_fondo"]};
                        border: none;
                        color: {theme["boton_activo_texto"]};
                        font-size: 18px;
                        padding: 10px 20px;
                        text-align: left;
                        border-radius: 8px;
                    }}
                ''')
            else:
                boton.setStyleSheet(f'''                    QPushButton {{
                        background-color: {theme["boton_menu_fondo"]};
                        border: none;
                        color: {theme["boton_menu_texto"]};
                        font-size: 18px;
                        padding: 10px 20px;
                        text-align: left;
                        border-radius: 8px;
                    }}
                    QPushButton:hover {{
                        background-color: {theme["boton_menu_hover"]};
                    }}
                ''')

    def cargar_receta_del_dia(self):
        receta = logica.obtener_receta_del_dia()
        self.pagina_principal.set_receta_del_dia(receta)

    def mostrar_receta_especifica(self, receta):
        self.pagina_recetas.mostrar_recetas(receta_especifica=receta)
        self.paginas.setCurrentWidget(self.pagina_recetas)

    def abrir_editor_receta(self, receta):
        self.pagina_nueva.cargar_datos_receta(receta)
        self.paginas.setCurrentWidget(self.pagina_nueva)

    def abrir_editor_ingrediente(self, ingrediente):
        self.pagina_agregar.cargar_datos_ingrediente(ingrediente)
        self.paginas.setCurrentWidget(self.pagina_agregar)

    def aplicar_configuracion_guardada(self):
        config = self._leer_config()
        modo_oscuro = config.get('modo_oscuro', True)
        pantalla_completa = config.get('pantalla_completa', False)

        self.pagina_ajustes.switch_theme.checkbox.blockSignals(True)
        self.pagina_ajustes.switch_fullscreen.checkbox.blockSignals(True)
        
        self.pagina_ajustes.switch_theme.checkbox.setChecked(modo_oscuro)
        self.pagina_ajustes.switch_fullscreen.checkbox.setChecked(pantalla_completa)
        
        self.pagina_ajustes.switch_theme.checkbox.blockSignals(False)
        self.pagina_ajustes.switch_fullscreen.checkbox.blockSignals(False)

        theme = self.MODO_OSCURO if modo_oscuro else self.MODO_CLARO
        self._aplicar_tema(theme)

        if pantalla_completa:
            self.showFullScreen()
        
        self.cargar_receta_del_dia()

    def _leer_config(self):
        try:
            with open("config.json", "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _guardar_config(self, key, value):
        config = self._leer_config()
        config[key] = value
        with open("config.json", "w") as f:
            json.dump(config, f, indent=4)

    def _aplicar_tema(self, theme):
        self.setStyleSheet(f"background-color: {theme['fondo_principal']}; color: {theme['texto_principal']};")
        self.menu_lateral.setStyleSheet(f"background-color: {theme['fondo_menu']};")
        self.actualizar_estilo_botones()
        self.pagina_recetas.update_theme(theme)

    def toggle_menu(self):
        new_width = 250 if self.menu_lateral.width() == 0 else 0
        self.anim.stop()
        self.anim.setStartValue(self.menu_lateral.width())
        self.anim.setEndValue(new_width)
        self.anim.start()

    def toggle_fullscreen(self, state):
        is_checked = bool(state)
        if is_checked:
            self.showFullScreen()
        else:
            self.showNormal()
            self.setFixedSize(1280, 800)
            qt_rectangle = self.frameGeometry()
            centro_pantalla = QApplication.primaryScreen().availableGeometry().center()
            qt_rectangle.moveCenter(centro_pantalla)
            self.move(qt_rectangle.topLeft())
        self._guardar_config('pantalla_completa', is_checked)

    def toggle_theme(self, state):
        is_checked = bool(state)
        theme = self.MODO_OSCURO if is_checked else self.MODO_CLARO
        self._aplicar_tema(theme)
        self._guardar_config('modo_oscuro', is_checked)

if __name__ == "__main__":
    crear_tablas()
    os.makedirs("imagenes", exist_ok=True)
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
