## 🇪🇸 Español

## v1.5.0

- Menú y superposición adaptados al tamaño de pantalla, con desplazamiento vertical.
- Selección múltiple de minerales favoritos, aviso emergente ante coincidencias y banner flotante y desplazable con hasta 13 firmas por mineral, de menor a mayor. Usa **Limpiar filtros** para deseleccionar todos los favoritos. El escáner sigue mostrando las demás detecciones de los modos activos.
- En **Ubicaciones**, selecciona un mineral y pulsa **Consultar**. La tabla ordena los lugares por el porcentaje de aparición entre los depósitos de cada método, según Star Citizen Wiki. UEX aporta ubicaciones de respaldo. Los porcentajes sin datos aparecen como «—».

Esta actualización está disponible como código fuente. Ejecuta `python Pitipen_Mining_System_V1.5.0.py` con Python, Tkinter y Tesseract instalados y con `Minerales.csv` en la misma carpeta. Instala las dependencias de Python con `python -m pip install opencv-python mss numpy pytesseract requests keyboard`.

La validación dentro del juego en Windows y el ajuste del OCR para fondos planetarios están pendientes.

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

- Screen-aware menu and overlay sizing with vertical scrolling.
- Multi-select mineral favorites, a pop-up for possible matches, and an optional movable banner with up to 13 signatures per mineral, ordered from lowest to highest. Use **Clear filters** to deselect all favorites. The scanner continues to show other detections for active modes.
- In **Locations**, select a mineral and click **Look up**. Locations are ranked by spawn share among deposits for each mining method, using Star Citizen Wiki. UEX provides fallback locations. Missing percentages appear as “—”.

This update is available as source code. Run `python Pitipen_Mining_System_V1.5.0.py` with Python, Tkinter, and Tesseract installed and `Minerales.csv` in the same folder. Install the Python dependencies with `python -m pip install opencv-python mss numpy pytesseract requests keyboard`.

In-game testing on Windows and OCR tuning for planetary backgrounds are pending.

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
