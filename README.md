## 🇪🇸 Español

## v1.5.0

Overlay de minería para Star Citizen. Lee firmas de radar y ayuda a elegir dónde minar, comparar minerales y refinar.

- **OCR del HUD.** Zona ajustable, detección por contraste para distintos colores y corrección de inclinación cuando la lectura lo requiere.
- **Escáner y avisos.** Ventana redimensionable y minimizable, arrastre entre monitores y avisos de cuatro segundos con posición configurable.
- **Favoritos.** Selección múltiple, aviso con pulso verde para posibles coincidencias y banner movible con hasta 13 firmas por mineral.
- **Ubicaciones y refinado.** Porcentajes de aparición de Star Citizen Wiki, filtros para Stanton, Pyro y Nyx, y hasta tres refinerías por bonificación de rendimiento según UEX.
- **Comparar minerales.** Hasta cuatro ubicaciones por mineral y cuatro destinos compartidos, ordenados por cobertura y media de los datos disponibles.
- **Correcciones.** Guardado del historial, cierre de ventanas y lectura de líneas con OpenCV.

### Windows

El instalador se distribuye en [Releases](../../releases). Consulta el [manual bilingüe 1.5.0](README.pdf) para calibrar la zona y configurar el overlay.

Para ejecutar el código fuente, instala Python con Tkinter, Tesseract con `eng.traineddata` y las dependencias con `python -m pip install opencv-python mss numpy pytesseract requests keyboard`. Deja `Minerales.csv` junto a `Pitipen_Mining_System_V1.5.0.py` y ejecuta `python Pitipen_Mining_System_V1.5.0.py`.

## v1.4 — Mejoras de usabilidad, OCR y sistema

**Fecha de lanzamiento:** Abril 2026  
**Autor:** danypolo  

### ✨ Novedades

#### 🧠 OCR mejorado y configurable
- Sistema de OCR más estable y preciso  
- Sensibilidad configurable desde la interfaz  
- Mejor detección de números pequeños y HUD variables  
- Adaptación a colores dinámicos (no solo amarillo)  
- Mejor interpretación de valores con separadores (ej: 51,000)  
- Mayor robustez frente a ruido visual  

#### ⚙️ Sistema y rendimiento
- Eliminación automática de logs al iniciar  
- Mejor gestión de errores en OCR  
- Corrección de conflictos entre modos (material / hand)  
- Mejora en la detección de múltiplos de minerales  

#### 🎮 Interfaz y experiencia de usuario
- Hotkey global para calibración (sin botones)  
- Eliminado popup de confirmación al calibrar  
- Mejora del comportamiento tras ALT+TAB  
- Corrección del overlay “always on top”  
- Ajustes visuales (texto ya no se corta)  
- Visualización de la versión actual en pantalla (v1.4)  

#### 🔄 Sistema de actualizaciones
- Comprobación de versión online integrada  
- Lectura automática de `version.json` desde GitHub  
- Notificación cuando hay nueva versión disponible  
- Visualización de cambios dentro de la aplicación  

#### 🛠️ Instalación y distribución
- Mejor integración en el `.exe` (incluyendo hotkeys)  
- Corrección de problemas de permisos  
- Instalador optimizado usando la estructura completa de `dist`  
- Mejor compatibilidad con la librería `keyboard`  

#### 🐛 Correcciones
- Hotkeys que no respondían correctamente  
- Error con `ctypes.wintypes`  
- Problemas al cambiar de ventana (ALT+TAB)  
- Fallos en detección manual de valores  
- Inconsistencias en algunos minerales  


---

### ☕ Apoya el proyecto

Si te gusta este proyecto y quieres apoyarlo:

👉 https://www.paypal.com/paypalme/Danielpolopradanos  


---

## 🇬🇧 English

## v1.5.0

A mining overlay for Star Citizen. Read radar signatures, compare mining locations and find refinery bonuses.

- **HUD OCR.** Adjustable capture area, contrast-based detection across HUD colors and deskewing when needed.
- **Scanner and alerts.** Resize, minimize or move the scanner between monitors. Four-second alerts can be placed anywhere on screen.
- **Favorites.** Select multiple minerals, receive a green pulse for possible matches and open a movable banner with up to 13 signatures per mineral.
- **Locations and refining.** Star Citizen Wiki spawn rates, Stanton, Pyro and Nyx filters, and up to three refinery stations ranked by UEX yield bonus.
- **Mineral comparison.** Up to four locations per mineral and four shared destinations, ranked by coverage and mean of available percentages.
- **Fixes.** History settings, window teardown and OpenCV line detection.

### Windows

The installer is distributed under [Releases](../../releases). See the [bilingual 1.5.0 manual](README.pdf) for calibration and overlay setup.

To run from source, install Python with Tkinter, Tesseract with `eng.traineddata` and the Python dependencies with `python -m pip install opencv-python mss numpy pytesseract requests keyboard`. Keep `Minerales.csv` next to `Pitipen_Mining_System_V1.5.0.py` and run `python Pitipen_Mining_System_V1.5.0.py`.

## v1.4 — Usability, OCR and system improvements

**Release date:** April 2026  
**Author:** danypolo  

### ✨ What's new

#### 🧠 Improved and configurable OCR
- More stable and accurate OCR system  
- Configurable OCR sensitivity from the UI  
- Better detection of small HUD numbers  
- Improved handling of dynamic HUD colors (not only yellow)  
- Better parsing of values like 51,000  
- Increased robustness against visual noise  

#### ⚙️ System and performance
- Automatic log cleanup on startup  
- Improved OCR error handling  
- Fixed conflicts between modes (material / hand)  
- Improved mineral multiple detection  

#### 🎮 UI & user experience
- Global hotkey for calibration (no buttons required)  
- Removed calibration confirmation popup  
- Improved ALT+TAB behavior  
- Fixed always-on-top overlay issues  
- UI adjustments (text clipping fixed)  
- Display of current version (v1.4)  

#### 🔄 Update system
- Integrated online version checking  
- Reads `version.json` from GitHub  
- Notifies when a new version is available  
- Displays changelog inside the app  

#### 🛠️ Installation & distribution
- Improved `.exe` packaging (including hotkeys)  
- Fixed permission issues  
- Optimized installer using full `dist` structure  
- Better compatibility with `keyboard` library  

#### 🐛 Fixes
- Non-working hotkeys  
- `ctypes.wintypes` error  
- ALT+TAB issues  
- Manual input detection bugs  
- Minor mineral detection inconsistencies  


---

### ☕ Support the project

If you like this project and want to support it:

👉 https://www.paypal.com/paypalme/Danielpolopradanos  


---

### 💬 Contact & support

Created by **[danypolo](https://discord.com/users/danypolo)**  
For feedback or bug reports, open an [Issue](../../issues).
