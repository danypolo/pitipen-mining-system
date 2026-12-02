
"""
Pitipen Mining System
- OCR de firmas radar
- Selección múltiple de modos
- Overlay inspirado en Star Citizen
- Integración UEX para precios RAW y REFINADOS
- Caché SQLite local de 12 horas
- Soporte multiidioma: ES / EN / FR / DE / RU
- Configuración de token UEX desde interfaz
- Ayuda / guía de uso / botón de donación
"""

import csv
import json
import os
import re
import sqlite3
import threading
import time
import traceback
import webbrowser
from pathlib import Path
from queue import Empty, Queue

import cv2
import mss
import numpy as np
import pytesseract
import requests
import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk

try:
    import keyboard
except Exception:
    keyboard = None

INTERVAL = 0.02
HISTORY_SIZE = 6
VOTE_THRESHOLD = 1
MAX_MULT = 50
FAVORITE_SIGNATURE_LIMIT = 13
DETECTION_TTL = 30
HOLD_LAST_DETECTION = 2.0

UEX_API_BASE = "https://api.uexcorp.space/2.0"
UEX_CACHE_TTL = 12 * 60 * 60
UEX_HTTP_TIMEOUT = 15
SUPPORT_PROMPT_INTERVAL = 5

PAYPAL_URL = "https://paypal.me/Danielpolopradanos"
DISCORD_URL = "https://discord.com/users/danypolo"

BG = "#0b0f14"
PANEL = "#121820"
PANEL_2 = "#0f141b"
BORDER = "#1f2a35"
TEXT = "#d7e1ea"
MUTED = "#6f889c"
ACCENT = "#00ffc3"
GREEN = "#6cff9a"
RED = "#ff5c5c"
GOLD = "#ffd166"
REFINED_COLOR = "#ffd166"
STAR_FULL = "◆"
STAR_EMPTY = "◆"
STAR_EMPTY_COLOR = "#2a3a4a"

FONT_UI = "Orbitron"
FONT_ALT = "Segoe UI"
FONT_MONO = "Consolas"

DEFAULT_MODES = {"asteroid"}
ROOT_NAME = "Pitipen Mining System"
APP_VERSION = "1.5.0"
APP_VERSION_LABEL = f"V {APP_VERSION}"
VERSION_JSON_URL = "https://raw.githubusercontent.com/danypolo/pitipen-mining-system/main/version.json"

import sys as _sys, os as _os
if getattr(_sys, "_MEIPASS", None):
    _BASE_DIR = Path(_sys.executable).parent
else:
    _BASE_DIR = Path(_os.path.dirname(_os.path.abspath(__file__)))

CONFIG_FILE = _BASE_DIR / "config.json"
CSV_FILE = _BASE_DIR / "Minerales.csv"
PREFS_FILE = _BASE_DIR / "preferences.json"
UEX_DB_FILE = _BASE_DIR / "uex_cache.sqlite3"

# Archivo de log OCR junto al exe para diagnóstico en producción
OCR_LOG_FILE = _BASE_DIR / "ocr_debug.log"

SUPPORTED_LANGS = ["es", "en", "fr", "de", "ru"]
LANG = "es"

OCR_SENSITIVITY_PROFILES = {
    "low": {
        "label": {"es": "Baja", "en": "Low", "fr": "Faible", "de": "Niedrig", "ru": "Низкая"},
        "vote_threshold": 3,
        "upscale": 3,
        "crop_pad_x": 10,
        "crop_pad_y": 6,
        "min_confident_repeats": 3,
    },
    "normal": {
        "label": {"es": "Normal", "en": "Normal", "fr": "Normale", "de": "Normal", "ru": "Обычная"},
        "vote_threshold": 2,
        "upscale": 4,
        "crop_pad_x": 12,
        "crop_pad_y": 7,
        "min_confident_repeats": 2,
    },
    "high": {
        "label": {"es": "Alta", "en": "High", "fr": "Élevée", "de": "Hoch", "ru": "Высокая"},
        "vote_threshold": 1,
        "upscale": 5,
        "crop_pad_x": 14,
        "crop_pad_y": 8,
        "min_confident_repeats": 2,
    },
}
DEFAULT_OCR_SENSITIVITY = "normal"
DEFAULT_CALIBRATION_HOTKEY = "F8"
DEFAULT_SHOW_OVERLAY_HOTKEY = "F7"
HOTKEY_OPTIONS = ["F6", "F7", "F8", "F9", "F10"]


TEXTS = {
    "app_title": {"es":"Pitipen Mining System","en":"Pitipen Mining System","fr":"Pitipen Mining System","de":"Pitipen Mining System","ru":"Pitipen Mining System"},
    "app_subtitle": {
        "es":"Interfaz táctica de firmas radar y mercado",
        "en":"Tactical radar signature and market interface",
        "fr":"Interface tactique de signatures radar et marché",
        "de":"Taktische Radar-Signatur- und Marktoberfläche",
        "ru":"Тактический интерфейс радарных сигнатур и рынка",
    },
    "search_modules":{"es":"Módulos de búsqueda","en":"Search modules","fr":"Modules de recherche","de":"Suchmodule","ru":"Модули поиска"},
    "calibrate_zone":{"es":"⊙ CALIBRAR ZONA","en":"⊙ CALIBRATE AREA","fr":"⊙ CALIBRER LA ZONE","de":"⊙ BEREICH KALIBRIEREN","ru":"⊙ КАЛИБРОВАТЬ ОБЛАСТЬ"},
    "start_system":{"es":"▶ INICIAR SISTEMA","en":"▶ START SYSTEM","fr":"▶ DÉMARRER LE SYSTÈME","de":"▶ SYSTEM STARTEN","ru":"▶ ЗАПУСТИТЬ СИСТЕМУ"},
    "csv_loaded":{"es":"✔ CSV cargado","en":"✔ CSV loaded","fr":"✔ CSV chargé","de":"✔ CSV geladen","ru":"✔ CSV загружен"},
    "csv_error":{"es":"⚠ No se pudo cargar Minerales.csv","en":"⚠ Could not load Minerales.csv","fr":"⚠ Impossible de charger Minerales.csv","de":"⚠ Minerales.csv konnte nicht geladen werden","ru":"⚠ Не удалось загрузить Minerales.csv"},
    "calibration_hint":{
        "es":"Consejo: calibra solo los dígitos, sin iconos ni bordes del HUD.",
        "en":"Tip: calibrate only the digits, without HUD icons or borders.",
        "fr":"Conseil : calibrez uniquement les chiffres, sans icônes ni bordures du HUD.",
        "de":"Tipp: Kalibriere nur die Ziffern, ohne HUD-Symbole oder Ränder.",
        "ru":"Совет: калибруйте только цифры, без значков и границ HUD.",
    },
    "market_uex":{"es":"MERCADO UEX","en":"UEX MARKET","fr":"MARCHÉ UEX","de":"UEX-MARKT","ru":"РЫНОК UEX"},
    "no_material_selected":{"es":"Sin material seleccionado","en":"No material selected","fr":"Aucun matériau sélectionné","de":"Kein Material ausgewählt","ru":"Материал не выбран"},
    "scanning":{"es":"Escaneando firmas...","en":"Scanning signatures...","fr":"Analyse des signatures...","de":"Signaturen werden gescannt...","ru":"Сканирование сигнатур..."},
    "value":{"es":"VALOR","en":"VALUE","fr":"VALEUR","de":"WERT","ru":"ЗНАЧЕНИЕ"},
    "apply":{"es":"CONSULTAR","en":"QUERY","fr":"RECHERCHER","de":"ABFRAGEN","ru":"ЗАПРОСИТЬ"},
    "manual_entry_hint":{"es":"Entrada de datos manual","en":"Manual data entry","fr":"Saisie manuelle","de":"Manuelle Eingabe","ru":"Ручной ввод"},
    "raw":{"es":"RAW","en":"RAW","fr":"BRUT","de":"ROH","ru":"СЫРЬЁ"},
    "refined":{"es":"REFINADO por SCU","en":"REFINED per SCU","fr":"RAFFINÉ par SCU","de":"RAFFINIERT pro SCU","ru":"ПЕРЕРАБОТАННОЕ за SCU"},
    "surface_mining_prices":{"es":"MINERÍA EN SUPERFICIE","en":"SURFACE MINING","fr":"MINAGE DE SURFACE","de":"OBERFLÄCHENABBAU","ru":"ДОБЫЧА НА ПОВЕРХНОСТИ"},
    "salvage_prices":{"es":"CHATARRERÍA","en":"SALVAGE","fr":"RÉCUPÉRATION","de":"BERGUNG","ru":"САЛЬВАЖ"},
    "sell_prices":{"es":"Precios de venta","en":"Sell prices","fr":"Prix de vente","de":"Verkaufspreise","ru":"Цены продажи"},
    "cache":{"es":"caché","en":"cache","fr":"cache","de":"Cache","ru":"кэш"},
    "live":{"es":"live","en":"live","fr":"live","de":"live","ru":"live"},
    "old_cache":{"es":"antigua","en":"old","fr":"ancien","de":"alt","ru":"старый"},
    "no_data":{"es":"Sin dato","en":"No data","fr":"Pas de donnée","de":"Keine Daten","ru":"Нет данных"},
    "invalid_manual":{"es":"Entrada manual no válida.","en":"Invalid manual input.","fr":"Entrée manuelle invalide.","de":"Ungültige manuelle Eingabe.","ru":"Недопустимый ручной ввод."},
    "manual_not_match":{"es":"Ese valor no encaja con los modos activos.","en":"That value does not match the active modes.","fr":"Cette valeur ne correspond pas aux modes actifs.","de":"Dieser Wert passt nicht zu den aktiven Modi.","ru":"Это значение не соответствует активным режимам."},
    "active_modes":{"es":"Modos activos:","en":"Active modes:","fr":"Modes actifs :","de":"Aktive Modi:","ru":"Активные режимы:"},
    "invalid_fast_read":{"es":"Lectura rápida no validada:","en":"Fast unvalidated read:","fr":"Lecture rapide non validée :","de":"Schnelle ungültige Lesung:","ru":"Быстрое неподтверждённое чтение:"},
    "ocr_error":{"es":"Error OCR:","en":"OCR error:","fr":"Erreur OCR :","de":"OCR-Fehler:","ru":"Ошибка OCR:"},
    "no_new_detection_30s":{"es":"Sin nuevas detecciones en 30 s.","en":"No new detections in 30 s.","fr":"Aucune nouvelle détection en 30 s.","de":"Keine neuen Erkennungen seit 30 s.","ru":"Нет новых обнаружений за 30 с."},
    "consulting_market":{"es":"Consultando mercado:","en":"Checking market:","fr":"Consultation du marché :","de":"Markt wird geprüft:","ru":"Проверка рынка:"},
    "market_cache_sqlite":{"es":"caché SQLite 12h","en":"SQLite cache 12h","fr":"cache SQLite 12h","de":"SQLite-Cache 12h","ru":"кэш SQLite 12ч"},
    "language":{"es":"Idioma","en":"Language","fr":"Langue","de":"Sprache","ru":"Язык"},
    "uex_settings":{"es":"UEX Market","en":"UEX Market","fr":"Marché UEX","de":"UEX-Markt","ru":"Рынок UEX"},
    "enable_market":{"es":"Activar precios de mercado","en":"Enable market prices","fr":"Activer les prix du marché","de":"Marktpreise aktivieren","ru":"Включить рыночные цены"},
    "token":{"es":"Token UEX","en":"UEX token","fr":"Jeton UEX","de":"UEX-Token","ru":"Токен UEX"},
    "save":{"es":"Guardar","en":"Save","fr":"Enregistrer","de":"Speichern","ru":"Сохранить"},
    "test":{"es":"Probar","en":"Test","fr":"Tester","de":"Testen","ru":"Проверить"},
    "show":{"es":"Mostrar","en":"Show","fr":"Afficher","de":"Anzeigen","ru":"Показать"},
    "hide":{"es":"Ocultar","en":"Hide","fr":"Masquer","de":"Verbergen","ru":"Скрыть"},
    "token_not_set":{"es":"Token no configurado","en":"Token not set","fr":"Jeton non configuré","de":"Token nicht konfiguriert","ru":"Токен не настроен"},
    "token_saved":{"es":"Token guardado","en":"Token saved","fr":"Jeton enregistré","de":"Token gespeichert","ru":"Токен сохранён"},
    "token_valid":{"es":"Token válido","en":"Valid token","fr":"Jeton valide","de":"Gültiger Token","ru":"Токен действителен"},
    "token_test_error":{"es":"Error al probar token:","en":"Error testing token:","fr":"Erreur lors du test du jeton :","de":"Fehler beim Testen des Tokens:","ru":"Ошибка проверки токена:"},
    "help":{"es":"Ayuda","en":"Help","fr":"Aide","de":"Hilfe","ru":"Помощь"},
    "guide":{"es":"Guía de uso","en":"Usage guide","fr":"Guide d'utilisation","de":"Anleitung","ru":"Руководство"},
    "donate":{"es":"Apoya este proyecto","en":"Support this project","fr":"Soutenez ce projet","de":"Unterstütze dieses Projekt","ru":"Поддержите этот проект"},
    "support_popup_title":{"es":"Apoya este proyecto","en":"Support this project","fr":"Soutenez ce projet","de":"Unterstütze dieses Projekt","ru":"Поддержите этот проект"},
    "support_popup_body":{
        "es":"Desarrollado por un jugador apasionado del juego, este proyecto es totalmente gratuito y requiere tiempo para mantenerse.\n\nSi realmente te está ayudando, considera apoyar el proyecto para poder seguir mejorándolo.\n\nEste mensaje dejará de mostrarse si decides apoyar el proyecto.",
        "en":"Built by a player passionate about the game, this project is completely free and takes time to maintain.\n\nIf it is genuinely helping you, please consider supporting the project so it can keep improving.\n\nThis message will stop appearing if you choose to support the project.",
        "fr":"Créé par un joueur passionné par le jeu, ce projet est entièrement gratuit et demande du temps pour être maintenu.\n\nS'il vous aide vraiment, pensez à soutenir le projet pour qu'il puisse continuer à s'améliorer.\n\nCe message ne s'affichera plus si vous décidez de soutenir le projet.",
        "de":"Dieses Projekt wurde von einem leidenschaftlichen Spieler entwickelt, ist völlig kostenlos und benötigt Zeit für die Pflege.\n\nWenn es dir wirklich hilft, unterstütze das Projekt, damit es weiter verbessert werden kann.\n\nDiese Nachricht wird nicht mehr angezeigt, wenn du dich entscheidest, das Projekt zu unterstützen.",
        "ru":"Этот проект создан увлечённым игроком, полностью бесплатен и требует времени на поддержку.\n\nЕсли он действительно помогает вам, подумайте о поддержке проекта, чтобы его можно было и дальше улучшать.\n\nЭто сообщение больше не будет появляться, если вы решите поддержать проект.",
    },
    "support_popup_continue":{"es":"Continuar","en":"Continue","fr":"Continuer","de":"Weiter","ru":"Продолжить"},
    "help_title":{"es":"Cómo conseguir tu token UEX","en":"How to get your UEX token","fr":"Comment obtenir votre jeton UEX","de":"So erhalten Sie Ihren UEX-Token","ru":"Как получить токен UEX"},
    "help_body":{
        "es":"1. Entra en UEX\n2. Inicia sesión\n3. Ve a My Apps\n4. Crea una app nueva\n5. Copia el token\n6. Pégalo aquí\n7. Guarda y prueba conexión\n\nConsejo: no actives bloqueos raros si no los necesitas.",
        "en":"1. Go to UEX\n2. Sign in\n3. Open My Apps\n4. Create a new app\n5. Copy the token\n6. Paste it here\n7. Save and test connection\n\nTip: do not enable unusual locks unless you need them.",
        "fr":"1. Allez sur UEX\n2. Connectez-vous\n3. Ouvrez My Apps\n4. Créez une nouvelle app\n5. Copiez le jeton\n6. Collez-le ici\n7. Enregistrez et testez la connexion\n\nConseil : n'activez pas de verrous inutiles.",
        "de":"1. Gehen Sie zu UEX\n2. Melden Sie sich an\n3. Öffnen Sie My Apps\n4. Erstellen Sie eine neue App\n5. Kopieren Sie den Token\n6. Fügen Sie ihn hier ein\n7. Speichern und Verbindung testen\n\nTipp: Aktivieren Sie keine unnötigen Sperren.",
        "ru":"1. Перейдите в UEX\n2. Войдите в систему\n3. Откройте My Apps\n4. Создайте новое приложение\n5. Скопируйте токен\n6. Вставьте его сюда\n7. Сохраните и проверьте соединение\n\nСовет: не включайте лишние блокировки без необходимости.",
    },
    "guide_title":{"es":"Guía rápida de uso","en":"Quick usage guide","fr":"Guide d'utilisation rapide","de":"Kurzanleitung","ru":"Краткое руководство"},
    "guide_body":{
        "es":"1. Calibra solo los números.\n2. Marca los modos de búsqueda.\n3. Inicia el sistema.\n4. Si quieres precios, añade tu token UEX.\n5. Los datos de mercado se guardan 12 horas en caché.\n6. Si la API falla, el programa mostrará el fallo y usará caché antigua si existe.",
        "en":"1. Calibrate only the digits.\n2. Select the search modes.\n3. Start the system.\n4. If you want prices, add your UEX token.\n5. Market data is cached for 12 hours.\n6. If the API fails, the program shows the error and uses old cache if available.",
        "fr":"1. Calibrez uniquement les chiffres.\n2. Sélectionnez les modes de recherche.\n3. Démarrez le système.\n4. Si vous voulez les prix, ajoutez votre jeton UEX.\n5. Les données du marché sont mises en cache pendant 12 heures.\n6. Si l'API échoue, le programme affiche l'erreur et utilise l'ancien cache si disponible.",
        "de":"1. Kalibrieren Sie nur die Ziffern.\n2. Wählen Sie die Suchmodi.\n3. Starten Sie das System.\n4. Wenn Sie Preise möchten, fügen Sie Ihren UEX-Token hinzu.\n5. Marktdaten werden 12 Stunden zwischengespeichert.\n6. Wenn die API fehlschlägt, zeigt das Programm den Fehler und verwendet alten Cache, falls vorhanden.",
        "ru":"1. Калибруйте только цифры.\n2. Выберите режимы поиска.\n3. Запустите систему.\n4. Если нужны цены, добавьте токен UEX.\n5. Рыночные данные кэшируются на 12 часов.\n6. Если API недоступен, программа покажет ошибку и использует старый кэш, если он есть.",
    },
    "donate_not_configured":{
        "es":"Configura tu enlace de PayPal en la constante PAYPAL_URL del script.",
        "en":"Set your PayPal link in the PAYPAL_URL constant in the script.",
        "fr":"Configurez votre lien PayPal dans la constante PAYPAL_URL du script.",
        "de":"Konfigurieren Sie Ihren PayPal-Link in der Konstante PAYPAL_URL im Skript.",
        "ru":"Укажите ссылку PayPal в константе PAYPAL_URL в скрипте.",
    },
    "market_disabled":{"es":"Mercado desactivado","en":"Market disabled","fr":"Marché désactivé","de":"Markt deaktiviert","ru":"Рынок отключён"},
    "asteroids":{"es":"Asteroides","en":"Asteroids","fr":"Astéroïdes","de":"Asteroiden","ru":"Астероиды"},
    "ship_mining":{"es":"Minería con nave","en":"Ship mining","fr":"Minage en vaisseau","de":"Schiffsbergbau","ru":"Корабельная добыча"},
    "hand_mining":{"es":"Minería en Superficie","en":"Surface mining","fr":"Minage de surface","de":"Oberflächenbergbau","ru":"Добыча на поверхности"},
    "salvage":{"es":"Chatarrería","en":"Salvage","fr":"Récupération","de":"Bergung","ru":"Сальваж"},
    "possible_materials":{"es":"Materiales posibles:","en":"Possible materials:","fr":"Matériaux possibles :","de":"Mögliche Materialien:","ru":"Возможные материалы:"},
    "contains":{"es":"Contiene:","en":"Contains:","fr":"Contient :","de":"Enthält:","ru":"Содержит:"},
    "history_duration":{"es":"Duración mensajes (s)","en":"Message duration (s)","fr":"Durée des messages (s)","de":"Nachrichtendauer (s)","ru":"Длительность сообщений (с)"},
    "ocr_sensitivity":{"es":"Sensibilidad OCR","en":"OCR sensitivity","fr":"Sensibilité OCR","de":"OCR-Empfindlichkeit","ru":"Чувствительность OCR"},
    "calibration_hotkey":{"es":"Atajo calibración","en":"Calibration hotkey","fr":"Raccourci calibration","de":"Kalibrierungs-Hotkey","ru":"Горячая клавиша калибровки"},
    "hotkey_saved":{"es":"Atajo guardado","en":"Hotkey saved","fr":"Raccourci enregistré","de":"Hotkey gespeichert","ru":"Горячая клавиша сохранена"},
    "hotkeys_unavailable":{"es":"Hotkeys no disponibles","en":"Hotkeys unavailable","fr":"Raccourcis indisponibles","de":"Hotkeys nicht verfügbar","ru":"Горячие клавиши недоступны"},
    "settings_saved":{"es":"Configuración guardada","en":"Settings saved","fr":"Configuration enregistrée","de":"Einstellungen gespeichert","ru":"Настройки сохранены"},
    "loading_market":{"es":"Cargando mercado:","en":"Loading market:","fr":"Chargement du marché :","de":"Markt wird geladen:","ru":"Загрузка рынка:"},
    "click_history_hint":{"es":"Haz clic en el historial para recargar precios","en":"Click history to reload prices","fr":"Cliquez sur l'historique pour recharger les prix","de":"Klicken Sie auf den Verlauf, um Preise neu zu laden","ru":"Нажмите на историю, чтобы перезагрузить цены"},
}

MANUAL_CONTENTS = {
    "3000": ["Hadanite", "Aphorite", "Dolivine", "Janalite"],
    "4000": ["Hadanite", "Aphorite", "Dolivine", "Janalite"],
}

ASTEROID_CONTENTS = {
    "Asteroide Tipo C": {"common": ["Quartz", "Copper", "Tungsten", "Iron"], "rare": ["Quantainium", "Stileron"]},
    "Asteroide Tipo E": {"common": ["Silicon", "Iron", "Tungsten", "Corundum"], "rare": ["Quantainium", "Laranite"]},
    "Asteroide Tipo M": {"common": ["Quartz", "Copper", "Silicon", "Titanium"], "rare": ["Quantainium", "Riccite", "Stileron"]},
    "Asteroide Tipo P": {"common": ["Quartz", "Copper", "Iron", "Titanium"], "rare": ["Quantainium", "Riccite", "Stileron"]},
    "Asteroide Tipo Q": {"common": ["Quartz", "Copper", "Iron", "Titanium"], "rare": ["Quantainium", "Stileron"]},
    "Asteroide Tipo S": {"common": ["Titanium", "Quartz", "Iron", "Tungsten"], "rare": ["Quantainium", "Riccite"]},
}

SURFACE_MINING_MATERIALS = [
    "Janalite", "Hadanite", "Feynmaline", "Beradom", "Dolivine",
    "Glacosite", "Aphorite", "Carinite", "Jaclium", "Saldynium",
]

SALVAGE_MARKET_ITEMS = [
    "Construction Materials",
    "Recycled Material Composite",
]

COMMODITY_ALIASES = {
    "Aluminium": ["Aluminum"],
    "Aslarite": ["Aslarite", "Astatine"],
    "Agricium": ["Agricium"],
    "Beryl": ["Beryl"],
    "Bexalite": ["Bexalite"],
    "Borase": ["Borase"],
    "Copper": ["Copper"],
    "Corundum": ["Corundum"],
    "Gold": ["Gold"],
    "Hephestanite": ["Hephestanite"],
    "Ice": ["Ice"],
    "Iron": ["Iron"],
    "Laranite": ["Laranite"],
    "Quartz": ["Quartz"],
    "Silicon": ["Silicon"],
    "Taranite": ["Taranite"],
    "Titanium": ["Titanium"],
    "Tin": ["Tin"],
    "Torite": ["Torite"],
    "Tungsten": ["Tungsten"],
    "Quantainium": ["Quantainium"],
    "Riccite": ["Riccite"],
    "Lindinium": ["Lindinium"],
    "Ouratite": ["Ouratite"],
    "Savrilum": ["Savrilum"],
    "Stileron": ["Stileron"],
}

def T(key):
    return TEXTS.get(key, {}).get(LANG, TEXTS.get(key, {}).get("en", key))

def ocr_sensitivity_label(key):
    profile = OCR_SENSITIVITY_PROFILES.get(key, OCR_SENSITIVITY_PROFILES[DEFAULT_OCR_SENSITIVITY])
    labels = profile.get("label", {})
    return labels.get(LANG, labels.get("en", key))

def load_ocr_sensitivity():
    val = load_prefs().get("__ocr_sensitivity__", DEFAULT_OCR_SENSITIVITY) if 'load_prefs' in globals() else DEFAULT_OCR_SENSITIVITY
    return val if val in OCR_SENSITIVITY_PROFILES else DEFAULT_OCR_SENSITIVITY

def save_ocr_sensitivity(value):
    prefs = load_prefs()
    prefs["__ocr_sensitivity__"] = value if value in OCR_SENSITIVITY_PROFILES else DEFAULT_OCR_SENSITIVITY
    save_prefs(prefs)

def get_ocr_profile():
    return OCR_SENSITIVITY_PROFILES.get(load_ocr_sensitivity(), OCR_SENSITIVITY_PROFILES[DEFAULT_OCR_SENSITIVITY])


def _parse_version_tuple(version_str):
    cleaned = str(version_str).strip().lower().lstrip('v').replace(' ', '')
    parts = []
    for chunk in cleaned.split('.'):
        digits = ''.join(ch for ch in chunk if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def is_remote_version_newer(remote_version, local_version=APP_VERSION):
    return _parse_version_tuple(remote_version) > _parse_version_tuple(local_version)


def fetch_version_info(timeout=5):
    try:
        response = requests.get(VERSION_JSON_URL, timeout=timeout)
        response.raise_for_status()
        payload = response.json()
        version = str(payload.get('version', '')).strip()
        changes = payload.get('changes', []) or []
        url = str(payload.get('url', '')).strip()
        if not version:
            return None
        return {'version': version, 'changes': changes, 'url': url}
    except Exception as e:
        _ocr_log(f"[update_check] {e}")
        return None



# ---------------------------------------------------------------------------
# Logging OCR para diagnóstico en producción (escribe en ocr_debug.log)
# ---------------------------------------------------------------------------
def _ocr_log(msg):
    """Escribe una línea de log OCR en ocr_debug.log junto al exe."""
    try:
        with open(OCR_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    except Exception:
        pass

def _reset_ocr_log():
    try:
        OCR_LOG_FILE.write_text("", encoding="utf-8")
    except Exception:
        pass

_reset_ocr_log()



# ---------------------------------------------------------------------------
# CORRECCIÓN 1: _find_tesseract — lógica robusta para exe + carpeta integrada
#
# Estructura esperada junto al .exe:
#   MiApp/
#   ├── Pitipen_Mining_System.exe
#   └── tesseract/
#       ├── tesseract.exe
#       └── tessdata/
#           └── eng.traineddata   ← debe ser la versión COMPLETA, no "fast"
# ---------------------------------------------------------------------------
def _find_tesseract():
    import sys, os, shutil

    def _configure_tesseract_dir(tess_dir):
        """
        Configura TESSDATA_PREFIX y PATH para una carpeta de Tesseract.
        tess_dir debe contener tesseract.exe y la subcarpeta tessdata/.
        Devuelve (ruta_exe, ruta_tessdata) si todo está correcto.
        """
        exe_path = os.path.join(tess_dir, "tesseract.exe")
        tessdata_dir = os.path.join(tess_dir, "tessdata")
        traineddata = os.path.join(tessdata_dir, "eng.traineddata")

        if not os.path.exists(exe_path):
            _ocr_log(f"[tesseract] tesseract.exe no encontrado en: {tess_dir}")
            return None, None
        if not os.path.isdir(tessdata_dir):
            _ocr_log(f"[tesseract] carpeta tessdata/ no encontrada en: {tess_dir}")
            return None, None
        if not os.path.exists(traineddata):
            _ocr_log(f"[tesseract] eng.traineddata no encontrado en: {tessdata_dir}")

        # Forzamos la carpeta tessdata real y además la pasaremos por config.
        os.environ["TESSDATA_PREFIX"] = tessdata_dir

        current_path = os.environ.get("PATH", "")
        if tess_dir not in current_path:
            os.environ["PATH"] = tess_dir + os.pathsep + current_path

        _ocr_log(f"[tesseract] configurado OK → {exe_path}")
        _ocr_log(f"[tesseract] TESSDATA_PREFIX → {tessdata_dir}")
        return exe_path, tessdata_dir

    # 1) Caso PyInstaller --onedir: la carpeta tesseract/ está junto al .exe
    app_dir = os.path.dirname(sys.executable) if getattr(sys, "frozen", False)               else os.path.dirname(os.path.abspath(__file__))

    exe, tessdata = _configure_tesseract_dir(os.path.join(app_dir, "tesseract"))
    if exe:
        return exe, tessdata

    # 2) Caso PyInstaller --onefile: recursos en _MEIPASS
    meipass_base = getattr(sys, "_MEIPASS", None)
    if meipass_base:
        exe, tessdata = _configure_tesseract_dir(os.path.join(meipass_base, "tesseract"))
        if exe:
            return exe, tessdata

    # 3) Carpeta del script cuando se ejecuta sin empaquetar (.py directo)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir != app_dir:
        exe, tessdata = _configure_tesseract_dir(os.path.join(script_dir, "tesseract"))
        if exe:
            return exe, tessdata

    # 4) Tesseract instalado en el sistema / PATH
    t = shutil.which("tesseract")
    if t:
        t_dir = os.path.dirname(t)
        tessdata_dir = os.path.join(t_dir, "tessdata")
        if os.path.isdir(tessdata_dir):
            os.environ["TESSDATA_PREFIX"] = tessdata_dir
            current_path = os.environ.get("PATH", "")
            if t_dir not in current_path:
                os.environ["PATH"] = t_dir + os.pathsep + current_path
            _ocr_log(f"[tesseract] TESSDATA_PREFIX → {tessdata_dir}")
        _ocr_log(f"[tesseract] encontrado en PATH → {t}")
        return t, tessdata_dir if os.path.isdir(tessdata_dir) else None

    # 5) Rutas típicas de instalación de Windows
    for c in [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"D:\Tesseract-OCR\tesseract.exe",
    ]:
        if Path(c).exists():
            t_dir = str(Path(c).parent)
            tessdata_dir = os.path.join(t_dir, "tessdata")
            if os.path.isdir(tessdata_dir):
                os.environ["TESSDATA_PREFIX"] = tessdata_dir
                current_path = os.environ.get("PATH", "")
                if t_dir not in current_path:
                    os.environ["PATH"] = t_dir + os.pathsep + current_path
                _ocr_log(f"[tesseract] TESSDATA_PREFIX → {tessdata_dir}")
            _ocr_log(f"[tesseract] encontrado en ruta fija → {c}")
            return c, tessdata_dir if os.path.isdir(tessdata_dir) else None

    _ocr_log("[tesseract] ERROR: no se encontró tesseract en ninguna ruta conocida")
    return "tesseract", None  # último recurso


TESSERACT_CMD, TESSDATA_DIR = _find_tesseract()
pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

def _build_tess_config(oem=1):
    parts = []
    if TESSDATA_DIR:
        # Sin comillas aquí para evitar rutas rotas del tipo:
        # "D:/Pitipen/tesseract/tessdata"/eng.traineddata
        safe_tessdata = Path(TESSDATA_DIR).as_posix()
        parts.append(f'--tessdata-dir {safe_tessdata}')
    parts.append("--psm 7")
    parts.append(f"--oem {oem}")
    parts.append("-c tessedit_char_whitelist=0123456789")
    return " ".join(parts)

# CORRECCIÓN 2: usar solo LSTM (--oem 1).
# El fallback legacy (--oem 0) se desactiva porque suele fallar
# cuando el paquete de idiomas no incluye los datos del motor clásico.
TESS_CONFIG      = _build_tess_config(1)
TESS_CONFIG_FALL = TESS_CONFIG

try:
    v = pytesseract.get_tesseract_version()
    _ocr_log(f"[tesseract] versión detectada: {v}")
    _ocr_log(f"[tesseract] comando usado: {TESSERACT_CMD}")
    _ocr_log(f"[tesseract] tessdata usada: {TESSDATA_DIR}")
except Exception as e:
    _ocr_log(f"[tesseract] ERROR REAL al validar instalación: {e}")


def f_ui(size, weight="normal"): return (FONT_UI, size, weight)
def f_alt(size, weight="normal"): return (FONT_ALT, size, weight)
def f_mono(size, weight="normal"): return (FONT_MONO, size, weight)

def format_price(value):
    try:
        v = float(value)
        if v >= 1_000_000: return f"{v/1_000_000:.1f} M"
        if v >= 1_000: return f"{v/1_000:.0f} k"
        return f"{v:.0f}"
    except Exception: return "—"

def load_prefs():
    if PREFS_FILE.exists():
        try: return json.loads(PREFS_FILE.read_text(encoding="utf-8"))
        except Exception: return {}
    return {}

def save_prefs(prefs):
    try: PREFS_FILE.write_text(json.dumps(prefs, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception: pass

def load_selected_modes():
    prefs = load_prefs()
    modes = set(prefs.get("__selected_modes__", []))
    return modes if modes else set(DEFAULT_MODES)

def save_selected_modes(modes):
    prefs = load_prefs(); prefs["__selected_modes__"] = sorted(list(modes)); save_prefs(prefs)

def load_overlay_geometry(): return load_prefs().get("__overlay_geometry__", "720x900+30+30")
def save_overlay_geometry(geometry):
    prefs = load_prefs(); prefs["__overlay_geometry__"] = geometry; save_prefs(prefs)

def load_lang():
    prefs = load_prefs(); lang = prefs.get("__lang__", "es")
    return lang if lang in SUPPORTED_LANGS else "es"

def save_lang(lang):
    prefs = load_prefs(); prefs["__lang__"] = lang; save_prefs(prefs)

def load_uex_token(): return load_prefs().get("__uex_token__", "")
def save_uex_token(token):
    prefs = load_prefs(); prefs["__uex_token__"] = token; save_prefs(prefs)

def load_market_enabled(): return bool(load_prefs().get("__market_enabled__", False))
def save_market_enabled(enabled):
    prefs = load_prefs(); prefs["__market_enabled__"] = bool(enabled); save_prefs(prefs)

def load_history_duration():
    try:
        val = int(load_prefs().get("__history_duration__", DETECTION_TTL))
    except Exception:
        val = DETECTION_TTL
    return max(5, min(300, val))

def save_history_duration(seconds):
    prefs = load_prefs()
    prefs["__history_duration__"] = int(max(5, min(300, seconds)))
    save_prefs(prefs)

def load_calibration_hotkey():
    val = str(load_prefs().get("__calibration_hotkey__", DEFAULT_CALIBRATION_HOTKEY)).upper()
    return val if val in HOTKEY_OPTIONS else DEFAULT_CALIBRATION_HOTKEY

def save_calibration_hotkey(value):
    prefs = load_prefs()
    value = str(value).upper()
    prefs["__calibration_hotkey__"] = value if value in HOTKEY_OPTIONS else DEFAULT_CALIBRATION_HOTKEY
    save_prefs(prefs)

def save_ocr_sensitivity_setting(value):
    save_ocr_sensitivity(value)

def _support_connect():
    return sqlite3.connect(UEX_DB_FILE)

def _support_init_db():
    con = _support_connect()
    try:
        cur = con.cursor()
        cur.execute(
            "CREATE TABLE IF NOT EXISTS app_support_state ("
            "id INTEGER PRIMARY KEY CHECK (id = 1), "
            "launch_count INTEGER NOT NULL DEFAULT 0, "
            "support_clicked INTEGER NOT NULL DEFAULT 0, "
            "prompt_disabled INTEGER NOT NULL DEFAULT 0, "
            "last_prompt_launch INTEGER NOT NULL DEFAULT 0)"
        )
        cur.execute(
            "INSERT OR IGNORE INTO app_support_state (id, launch_count, support_clicked, prompt_disabled, last_prompt_launch) "
            "VALUES (1, 0, 0, 0, 0)"
        )
        con.commit()
    finally:
        con.close()

def get_support_state():
    _support_init_db()
    con = _support_connect()
    try:
        con.row_factory = sqlite3.Row
        row = con.execute(
            "SELECT launch_count, support_clicked, prompt_disabled, last_prompt_launch "
            "FROM app_support_state WHERE id = 1"
        ).fetchone()
        if not row:
            return {"launch_count": 0, "support_clicked": 0, "prompt_disabled": 0, "last_prompt_launch": 0}
        return {k: int(row[k] or 0) for k in row.keys()}
    finally:
        con.close()

def increment_support_launch():
    _support_init_db()
    con = _support_connect()
    try:
        cur = con.cursor()
        cur.execute("UPDATE app_support_state SET launch_count = launch_count + 1 WHERE id = 1")
        con.commit()
    finally:
        con.close()
    return get_support_state()

def record_support_prompt_shown(launch_count):
    _support_init_db()
    con = _support_connect()
    try:
        con.execute("UPDATE app_support_state SET last_prompt_launch = ? WHERE id = 1", (int(launch_count),))
        con.commit()
    finally:
        con.close()

def mark_support_clicked():
    _support_init_db()
    con = _support_connect()
    try:
        con.execute("UPDATE app_support_state SET support_clicked = 1, prompt_disabled = 1 WHERE id = 1")
        con.commit()
    finally:
        con.close()

class GlobalHotkeyManager:
    def __init__(self):
        self._handles = []

    @property
    def available(self):
        return keyboard is not None

    def clear(self):
        if keyboard is None:
            self._handles.clear()
            return
        for handle in self._handles:
            try:
                keyboard.remove_hotkey(handle)
            except Exception:
                pass
        self._handles.clear()

    def add(self, hotkey, callback, *, exclusive=False):
        if keyboard is None:
            return False
        try:
            handle = keyboard.add_hotkey(str(hotkey).lower(), callback, suppress=exclusive and os.name == "nt",
                                         trigger_on_release=exclusive)
            self._handles.append(handle)
            return True
        except Exception as e:
            _ocr_log(f"[hotkey] error registrando {hotkey}: {e}")
            return False

    def stop(self):
        self.clear()

def _load_icon(root):
    import sys, os
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    ico_path = os.path.join(base, "star_detection.ico")
    try: root.iconbitmap(ico_path)
    except Exception: pass

def stars(rarete):
    try:
        n = int(rarete)
        if 0 <= n <= 3: return n, 3-n
    except Exception: pass
    return None

MODE_INFO = {
    "asteroid":{"label_key":"asteroids","fallback":"Asteroides","color":ACCENT},
    "material":{"label_key":"ship_mining","fallback":"Minería con nave","color":GREEN},
    "hand":{"label_key":"hand_mining","fallback":"Minería en Superficie","color":GOLD},
    "salvage":{"label_key":"salvage","fallback":"Chatarrería","color":RED},
}
BASE_SIGNATURES = {"asteroid":{1700,1720,1750,1850,1870,1900},"hand":{3000,4000},"salvage":{2000}}

def mode_label(mode_key):
    info = MODE_INFO.get(mode_key, {})
    return T(info.get("label_key","")) if info.get("label_key") else info.get("fallback", mode_key)

def _infer_subrol(sig):
    if sig in BASE_SIGNATURES["asteroid"]: return "asteroid"
    if sig in (3000, 4000): return "hand"
    if sig in (2000,1450): return "salvage"
    return "material"

def load_csv(path: Path):
    if not path.exists(): raise FileNotFoundError(f"Archivo no encontrado: {path}")
    mapping = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        sample = f.read(1024); f.seek(0)
        sep = ";" if sample.count(";") > sample.count(",") else ","
        reader = csv.DictReader(f, delimiter=sep)
        for row in reader:
            code = (row.get("signature_radar") or row.get("firma_radar") or "").strip()
            nom = (row.get("nom") or row.get("nombre") or "").strip()
            contenu = (row.get("contenu") or row.get("contenido") or "").strip()
            rarete = (row.get("rarete") or row.get("rareza") or "").strip()
            rol = (row.get("rol") or "").strip() or "ship"
            subrol = (row.get("subrol") or "").strip()
            if not code.isdigit(): continue
            sig = int(code)
            if not subrol: subrol = _infer_subrol(sig)
            mapping[sig] = {"signature":sig,"nom":nom or f"Firma {sig}","contenu":contenu,"rarete":rarete,"rol":rol,"subrol":subrol}
    return mapping

def build_lookup(mapping, max_mult=MAX_MULT):
    lookup = {}
    for sig, item in mapping.items():
        for mult in range(1, max_mult + 1):
            val = str(sig * mult)
            entry = {"signature":sig,"nom":item["nom"],"contenu":item["contenu"],"rarete":item["rarete"],"rol":item["rol"],"subrol":item["subrol"],"mult":mult}
            lookup.setdefault(val, []).append(entry)
    return lookup

def filter_matches_for_modes(matches, active_modes): return [m for m in matches if m["subrol"] in active_modes]

def find_matches(value, lookup, active_modes):
    matches = filter_matches_for_modes(lookup.get(str(value), []), active_modes)
    def _sort_key(m):
        try: r = int(m["rarete"]); has_rarete = 1
        except Exception: r = 0; has_rarete = 0
        return (has_rarete, r, m["mult"], m["nom"])
    return sorted(matches, key=_sort_key)

def allowed_by_modes(value, lookup, active_modes): return bool(find_matches(value, lookup, active_modes))

def capture_region(region):
    with mss.mss() as sct:
        raw = sct.grab(region)
        img = np.frombuffer(raw.bgra, dtype=np.uint8).reshape(raw.height, raw.width, 4)
        return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

def crop_to_number(img):
    """
    Recorte conservador: prioriza no cortar el número aunque deje algo de margen.
    """
    try:
        profile = get_ocr_profile()
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        row_max = np.max(gray, axis=1)
        bright_threshold = max(120, int(np.percentile(row_max, 65)))
        active_rows = np.where(row_max >= bright_threshold)[0]
        if len(active_rows) == 0:
            return img
        pad_y = int(profile.get("crop_pad_y", 7))
        y_min = max(0, active_rows[0] - pad_y)
        y_max = min(h, active_rows[-1] + pad_y + 1)

        region = gray[y_min:y_max, :]
        col_max = np.max(region, axis=0)
        bright_threshold_x = max(120, int(np.percentile(col_max, 60)))
        active_cols = np.where(col_max >= bright_threshold_x)[0]
        if len(active_cols) == 0:
            return img

        pad_x = int(profile.get("crop_pad_x", 12))
        x_min = max(0, active_cols[0] - pad_x)
        x_max = min(w, active_cols[-1] + pad_x + 1)
        cropped = img[y_min:y_max, x_min:x_max]
        if cropped.shape[0] >= 5 and cropped.shape[1] >= 10:
            return cropped
    except Exception as e:
        _ocr_log(f"[crop_to_number] excepción: {e}")
    return img

def _upscale_for_ocr(img):
    h, w = img.shape[:2]
    scale = max(2, int(get_ocr_profile().get("upscale", 4)))
    return cv2.resize(img, (w * scale, h * scale), interpolation=cv2.INTER_CUBIC)

def preprocess_bright(img):
    img = _upscale_for_ocr(img)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    gray = cv2.convertScaleAbs(gray, alpha=1.6, beta=18)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return cv2.morphologyEx(binary, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))

def preprocess_adaptive(img):
    img = _upscale_for_ocr(img)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.bilateralFilter(gray, 5, 35, 35)
    binary = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY, 31, -2)
    return cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8))

def preprocess_support_color(img):
    img = _upscale_for_ocr(img)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask_low_sat = cv2.inRange(hsv, np.array([0, 0, 125]), np.array([180, 120, 255]))
    v = hsv[:, :, 2]
    _, mask_bright = cv2.threshold(v, 150, 255, cv2.THRESH_BINARY)
    mask = cv2.bitwise_or(mask_low_sat, mask_bright)
    return cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))

def preprocess_gray(img):
    img = _upscale_for_ocr(img)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.convertScaleAbs(gray, alpha=1.4, beta=12)

OCR_CONFUSIONS = {"8":["6","3","0"],"6":["8"],"3":["8"],"0":["8"],"5":["6","8"]}

def candidate_corrections(val):
    yielded = set()
    if val not in yielded: yielded.add(val); yield val
    if len(val) >= 4:
        trimmed = val[1:]
        if trimmed not in yielded: yielded.add(trimmed); yield trimmed
    for i, c in enumerate(val):
        for repl in OCR_CONFUSIONS.get(c, []):
            cand = val[:i] + repl + val[i+1:]
            if cand not in yielded: yielded.add(cand); yield cand


def _run_tesseract(proc, config):
    """
    Ejecuta pytesseract con el config dado.
    Devuelve lista de candidatos numéricos (3-6 dígitos).
    Registra cualquier error en el log.
    """
    try:
        text = pytesseract.image_to_string(proc, config=config).strip()
        return re.findall(r"\d{3,6}", text)
    except Exception as e:
        _ocr_log(f"[tesseract] error con config '{config}': {e}")
        return []


# ---------------------------------------------------------------------------
# CORRECCIÓN 3: read_number reescrita
#
# Cambios respecto al original:
#  - El fallback con imagen invertida se ejecuta UNA SOLA VEZ al final,
#    cuando ninguna de las tres versiones produjo candidatos. Ya no está
#    dentro del bucle for (bug del original).
#  - Se añade un segundo intento con TESS_CONFIG_FALL (--oem 0) si --oem 1
#    no devuelve nada, como seguro ante instalaciones sin modelo LSTM completo.
#  - Los errores de Tesseract se registran en ocr_debug.log en lugar de
#    silenciarse con "except: pass".
# ---------------------------------------------------------------------------
def radar_baseline_angle(detail, x, y, width, height, digit_angle):
    # The underline is near the bottom of the small symbol to the left of the digits.
    left = max(0, x - max(10, width))
    top = max(0, y - height)
    bottom = min(detail.shape[0], y + 2 * height)
    if x - left < 6:
        return None
    search = detail[top:bottom, left:x]
    edges = cv2.Canny(search, 30, 75)
    min_length = max(5, round(width * 0.16))
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=min_length,
                            minLineLength=min_length, maxLineGap=2)
    if lines is None:
        return None

    candidates = []
    for x1, y1, x2, y2 in np.asarray(lines).reshape(-1, 4).tolist():
        if x1 > x2:
            x1, y1, x2, y2 = x2, y2, x1, y1
        dx, dy = x2 - x1, y2 - y1
        if not min_length <= dx <= max(8, width * 0.65):
            continue
        angle = float(np.degrees(np.arctan2(dy, dx)))
        if abs(angle) > 40 or abs(angle - digit_angle) > 20:
            continue
        gap = x - (left + x2)
        projected_y = top + y2 + dy * gap / dx
        baseline_distance = abs(projected_y - (y + height))
        if gap > max(6, width * 0.55) or baseline_distance > height * 0.65:
            continue
        score = dx - 0.5 * gap - baseline_distance
        candidates.append((score, angle))
    return max(candidates)[1] if candidates else None


def radar_number_crops(img):
    # The brightest channel retains saturated HUD text of any hue.
    brightness = np.max(img, axis=2)
    detail = cv2.morphologyEx(brightness, cv2.MORPH_TOPHAT, np.ones((11, 11), np.uint8))
    joined = cv2.dilate((detail >= 35).astype(np.uint8), np.ones((2, 3), np.uint8))
    connected = cv2.connectedComponentsWithStats(joined)
    if connected is None or connected[1] is None or connected[2] is None:
        return []
    _, labels, components, _ = connected
    candidates = []
    image_height, image_width = img.shape[:2]
    for index, (x, y, width, height, area) in enumerate(components[1:], 1):
        if not (6 <= height <= 52 and 1.15 * height <= width <= 7 * height):
            continue
        if area < 0.24 * width * height:
            continue
        points = cv2.findNonZero((labels[y:y + height, x:x + width] == index).astype(np.uint8))
        digit_angle = 0.0
        if points is not None and len(points) >= 2:
            line = cv2.fitLine(points, cv2.DIST_L2, 0, 0.01, 0.01)
            if line is not None:
                vx, vy = np.asarray(line).reshape(-1)[:2]
                angle = float((np.degrees(np.arctan2(vy, vx)) + 90) % 180 - 90)
                if abs(angle) <= 40:
                    digit_angle = angle

        pad = max(1, height // 8)
        crop = img[max(0, y - pad):min(image_height, y + height + pad),
                   max(0, x - pad):min(image_width, x + width + pad)]
        baseline = radar_baseline_angle(detail, x, y, width, height, digit_angle)
        angles = []
        if baseline is not None and abs(baseline) >= 3:
            angles.append(baseline)
        if abs(digit_angle) >= 3 and all(abs(digit_angle - angle) >= 3 for angle in angles):
            angles.append(digit_angle)
        candidates.append((area, crop, angles))
    return [(crop, angles) for _, crop, angles in sorted(candidates, key=lambda item: -item[0])[:3]]


def read_radar_crop(crop, lookup, active_modes, angle=0, attempted=None):
    if attempted is None:
        attempted = set()
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    for plane in (gray, *cv2.split(crop)):
        enlarged = cv2.resize(plane, None, fx=8, fy=8, interpolation=cv2.INTER_CUBIC)
        if angle:
            pad = max(enlarged.shape) // 3
            enlarged = cv2.copyMakeBorder(enlarged, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
            height, width = enlarged.shape
            transform = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1.0)
            enlarged = cv2.warpAffine(enlarged, transform, (width, height),
                                      flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            enlarged = enlarged[pad // 2:height - pad // 2, pad // 2:width - pad // 2]
        binary = cv2.adaptiveThreshold(enlarged, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                       cv2.THRESH_BINARY_INV, 31, -4)
        prepared = cv2.copyMakeBorder(binary, 16, 16, 16, 16, cv2.BORDER_CONSTANT, value=255)
        image_key = (prepared.shape, prepared.tobytes())
        if image_key in attempted:
            continue
        attempted.add(image_key)
        text = pytesseract.image_to_string(
            prepared, config="--psm 7 -c tessedit_char_whitelist=0123456789,.").strip()
        if not re.fullmatch(r"[0-9]{3,6}|[0-9]{1,3}[,.][0-9]{3}", text):
            continue
        value = text.replace(",", "").replace(".", "")
        if value in lookup and allowed_by_modes(int(value), lookup, active_modes):
            return value
    return None


def read_radar_area(img, lookup, active_modes):
    attempted = set()
    for crop, angles in radar_number_crops(img):
        for angle in (0, *angles):
            value = read_radar_crop(crop, lookup, active_modes, angle, attempted)
            if value is not None:
                return value
    return None


def read_number(img, lookup, active_modes):
    if img.shape[0] >= 55 and img.shape[1] >= 100:
        return read_radar_area(img, lookup, active_modes)
    img = crop_to_number(img)
    processed_versions = [
        preprocess_bright(img),
        preprocess_adaptive(img),
        preprocess_gray(img),
        preprocess_support_color(img),
    ]

    raw_candidates = []
    for proc in processed_versions:
        raw_candidates.extend(_run_tesseract(proc, TESS_CONFIG))

    if not raw_candidates:
        for proc in processed_versions[:3]:
            inv = cv2.bitwise_not(proc)
            raw_candidates.extend(_run_tesseract(inv, TESS_CONFIG))

    if not raw_candidates:
        _ocr_log("[read_number] sin candidatos tras todos los intentos")
        return None

    validated = []
    numeric_fallback = []
    for raw in raw_candidates:
        for cand in candidate_corrections(raw):
            if cand.isdigit():
                numeric_fallback.append(str(int(cand)))
            if cand in lookup and allowed_by_modes(int(cand), lookup, active_modes):
                validated.append(str(int(cand)))

    if validated:
        counts = {}
        for cand in validated:
            counts[cand] = counts.get(cand, 0) + 1
        return max(counts, key=counts.get)

    _ocr_log(f"[read_number] candidatos no validados descartados: {raw_candidates}")
    return None


class UEXMarketError(Exception): pass

class UEXMarketClient:
    def __init__(self, token="", db_path=UEX_DB_FILE):
        self.token = token.strip()
        self.db_path = Path(db_path)
        self.session = requests.Session()
        self._init_db()

    def set_token(self, token): self.token = token.strip()
    def _connect(self): return sqlite3.connect(self.db_path)

    def _init_db(self):
        con = self._connect()
        try:
            cur = con.cursor()
            cur.execute("CREATE TABLE IF NOT EXISTS commodity_map (detected_name TEXT PRIMARY KEY, commodity_id INTEGER, commodity_name TEXT, updated_at INTEGER)")
            cur.execute("CREATE TABLE IF NOT EXISTS market_prices (detected_name TEXT, price_type TEXT, system_name TEXT, price_sell REAL, terminal_name TEXT, commodity_id INTEGER, commodity_name TEXT, updated_at INTEGER, PRIMARY KEY (detected_name, price_type, system_name))")
            con.commit()
        finally: con.close()

    def _headers(self):
        headers = {"Accept":"application/json"}
        if self.token: headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _get(self, endpoint, params=None):
        url = f"{UEX_API_BASE}/{endpoint}"
        r = self.session.get(url, params=params or {}, headers=self._headers(), timeout=UEX_HTTP_TIMEOUT)
        r.raise_for_status()
        payload = r.json()
        status = payload.get("status")
        if status not in ("ok", None): raise UEXMarketError(f"API status: {status}")
        return payload

    def test_connection(self):
        if not self.token: raise UEXMarketError(T("token_not_set"))
        self._get("commodities", {})
        return True

    def _normalize(self, s): return str(s).strip().lower().replace(" ","").replace("-","").replace("_","")
    def _catalog(self): return self._get("commodities").get("data", [])

    def resolve_commodity(self, detected_name):
        now = int(time.time())
        con = self._connect()
        try:
            cur = con.cursor()
            row = cur.execute("SELECT commodity_id, commodity_name, updated_at FROM commodity_map WHERE detected_name=?", (detected_name,)).fetchone()
            if row and now - int(row[2]) < UEX_CACHE_TTL:
                return {"id": row[0], "name": row[1]}

            commodities = self._catalog()
            alias_candidates = [detected_name] + COMMODITY_ALIASES.get(detected_name, [])
            chosen = None

            for alias in alias_candidates:
                alias_lower = str(alias).strip().lower()
                for c in commodities:
                    if str(c.get("name", "")).strip().lower() == alias_lower:
                        chosen = c; break
                if chosen: break

            if chosen is None:
                for alias in alias_candidates:
                    alias_norm = self._normalize(alias)
                    for c in commodities:
                        if self._normalize(c.get("name", "")) == alias_norm:
                            chosen = c; break
                    if chosen: break

            if chosen is None:
                for alias in alias_candidates:
                    alias_norm = self._normalize(alias)
                    contains = [c for c in commodities if alias_norm and alias_norm in self._normalize(c.get("name", ""))]
                    if contains: chosen = contains[0]; break

            if chosen is None:
                raise UEXMarketError(f"No se pudo resolver commodity: {detected_name}")

            cur.execute(
                "INSERT INTO commodity_map (detected_name, commodity_id, commodity_name, updated_at) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(detected_name) DO UPDATE SET commodity_id=excluded.commodity_id, commodity_name=excluded.commodity_name, updated_at=excluded.updated_at",
                (detected_name, int(chosen["id"]), str(chosen.get("name", detected_name)), now)
            )
            con.commit()
            return {"id": int(chosen["id"]), "name": str(chosen.get("name", detected_name))}
        finally:
            con.close()

    def _fetch_raw_prices(self, commodity_id): return self._get("commodities_raw_prices", {"id_commodity": commodity_id}).get("data", [])
    def _fetch_refined_prices(self, commodity_id): return self._get("commodities_prices", {"id_commodity": commodity_id}).get("data", [])

    def get_best_system_lines(self, detected_name, price_type="refined"):
        commodity = self.resolve_commodity(detected_name)
        cid = commodity["id"]; cname = commodity["name"]

        cached = self._read_cached_block(detected_name, price_type)
        if cached:
            return {"detected_name":detected_name,"commodity_name":cname,"price_type":price_type,
                    "systems":cached.get("systems",[]),"updated_at":cached.get("updated_at"),
                    "cached":True,"stale":cached.get("stale",False),"error":None}

        try:
            rows = self._fetch_raw_prices(cid) if price_type == "raw" else self._fetch_refined_prices(cid)
            systems = self._aggregate_best_by_system(rows)
            self._write_cached_block(detected_name, price_type, cid, cname, systems)
            refreshed = self._read_cached_block(detected_name, price_type, allow_stale=True)
            if refreshed:
                return {"detected_name":detected_name,"commodity_name":cname,"price_type":price_type,
                        "systems":refreshed.get("systems",[]),"updated_at":refreshed.get("updated_at"),
                        "cached":refreshed.get("cached",False),"stale":refreshed.get("stale",False),"error":None}
            return {"detected_name":detected_name,"commodity_name":cname,"price_type":price_type,
                    "systems":systems,"updated_at":int(time.time()),"cached":False,"stale":False,"error":None}
        except Exception as e:
            stale = self._read_cached_block(detected_name, price_type, allow_stale=True)
            if stale:
                return {"detected_name":detected_name,"commodity_name":cname,"price_type":price_type,
                        "systems":stale.get("systems",[]),"updated_at":stale.get("updated_at"),
                        "cached":stale.get("cached",False),"stale":True,"error":str(e)}
            return {"detected_name":detected_name,"commodity_name":cname,"price_type":price_type,
                    "systems":[],"updated_at":None,"cached":False,"stale":False,"error":str(e)}


    def get_top_terminals_by_system(self, detected_name, price_type="refined", top_n=3):
        commodity = self.resolve_commodity(detected_name)
        cid = commodity["id"]; cname = commodity["name"]
        try:
            rows = self._fetch_raw_prices(cid) if price_type == "raw" else self._fetch_refined_prices(cid)
            systems = self._aggregate_top_terminals_by_system(rows, top_n=top_n)
            return {
                "detected_name": detected_name,
                "commodity_name": cname,
                "price_type": price_type,
                "systems": systems,
                "updated_at": int(time.time()),
                "cached": False,
                "stale": False,
                "error": None,
            }
        except Exception as e:
            return {
                "detected_name": detected_name,
                "commodity_name": cname,
                "price_type": price_type,
                "systems": [],
                "updated_at": None,
                "cached": False,
                "stale": False,
                "error": str(e),
            }

    def _aggregate_top_terminals_by_system(self, rows, top_n=3):
        grouped = {}
        for row in rows:
            system_name = (row.get("star_system_name") or "").strip()
            terminal_name = (row.get("terminal_name") or "").strip()
            price_sell = row.get("price_sell")
            if not system_name or not terminal_name or price_sell in (None, "", 0):
                continue
            try:
                price_sell = float(price_sell)
            except Exception:
                continue
            system_map = grouped.setdefault(system_name, {})
            current = system_map.get(terminal_name)
            if current is None or price_sell > current["price_sell"]:
                system_map[terminal_name] = {"terminal_name": terminal_name, "price_sell": price_sell}

        order = {"Stanton": 0, "Pyro": 1, "Nyx": 2}
        result = []
        for system_name, terminals_map in grouped.items():
            terminals = sorted(
                terminals_map.values(),
                key=lambda x: (-x["price_sell"], x["terminal_name"])
            )[:max(1, int(top_n))]
            best_price = terminals[0]["price_sell"] if terminals else 0
            result.append({
                "system_name": system_name,
                "best_price": best_price,
                "terminals": terminals,
            })
        return sorted(result, key=lambda x: (order.get(x["system_name"], 99), -x["best_price"], x["system_name"]))

    def get_multi_market_lines(self, names, price_type="refined"):
        items = []; errors = []
        for name in names:
            res = self.get_best_system_lines(name, price_type=price_type)
            items.append(res)
            if res.get("error"): errors.append(f"{name}: {res['error']}")
        return {"items":items,"error":" | ".join(errors) if errors else None}

    def _aggregate_best_by_system(self, rows):
        best = {}
        for row in rows:
            system_name  = (row.get("star_system_name") or "").strip()
            terminal_name = (row.get("terminal_name") or "").strip()
            price_sell   = row.get("price_sell")
            if not system_name or price_sell in (None,"",0): continue
            try: price_sell = float(price_sell)
            except Exception: continue
            cur = best.get(system_name)
            if cur is None or price_sell > cur["price_sell"]:
                best[system_name] = {"system_name":system_name,"price_sell":price_sell,"terminal_name":terminal_name}
        order = {"Stanton":0,"Pyro":1,"Nyx":2}
        return sorted(best.values(), key=lambda x: (order.get(x["system_name"],99), -x["price_sell"], x["system_name"]))

    def _read_cached_block(self, detected_name, price_type, allow_stale=False):
        now = int(time.time())
        con = self._connect()
        try:
            cur = con.cursor()
            rows = cur.execute("SELECT system_name, price_sell, terminal_name, commodity_id, commodity_name, updated_at FROM market_prices WHERE detected_name=? AND price_type=?", (detected_name, price_type)).fetchall()
            if not rows: return None
            updated_at = max(int(r[5]) for r in rows)
            if not allow_stale and now - updated_at >= UEX_CACHE_TTL: return None
            systems = [{"system_name":r[0],"price_sell":float(r[1]),"terminal_name":r[2] or ""} for r in rows]
            order = {"Stanton":0,"Pyro":1,"Nyx":2}
            systems = sorted(systems, key=lambda x: (order.get(x["system_name"],99), -x["price_sell"], x["system_name"]))
            return {"systems":systems,"updated_at":updated_at,"cached":True,"stale":(now - updated_at >= UEX_CACHE_TTL)}
        finally: con.close()

    def _write_cached_block(self, detected_name, price_type, commodity_id, commodity_name, systems):
        now = int(time.time())
        con = self._connect()
        try:
            cur = con.cursor()
            cur.execute("DELETE FROM market_prices WHERE detected_name=? AND price_type=?", (detected_name, price_type))
            for row in systems:
                cur.execute("INSERT OR REPLACE INTO market_prices (detected_name, price_type, system_name, price_sell, terminal_name, commodity_id, commodity_name, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (detected_name, price_type, row["system_name"], float(row["price_sell"]), row.get("terminal_name",""), int(commodity_id), commodity_name, now))
            con.commit()
        finally: con.close()

    def get_market_summary(self, detected_name):
        commodity = self.resolve_commodity(detected_name)
        cid = commodity["id"]; cname = commodity["name"]
        raw_cached = self._read_cached_block(detected_name, "raw")
        refined_cached = self._read_cached_block(detected_name, "refined")
        if raw_cached and refined_cached:
            return {"detected_name":detected_name,"commodity_name":cname,"raw":raw_cached,"refined":refined_cached,"error":None}

        errors = []; raw_block = raw_cached; refined_block = refined_cached
        try:
            raw_rows = self._fetch_raw_prices(cid)
            raw_systems = self._aggregate_best_by_system(raw_rows)
            self._write_cached_block(detected_name, "raw", cid, cname, raw_systems)
            raw_block = self._read_cached_block(detected_name, "raw", allow_stale=True) or {"systems":raw_systems,"updated_at":int(time.time()),"cached":False,"stale":False}
        except Exception as e:
            errors.append(f"RAW: {e}")
            raw_block = self._read_cached_block(detected_name, "raw", allow_stale=True) or {"systems":[],"updated_at":None,"cached":False,"stale":False}
        try:
            refined_rows = self._fetch_refined_prices(cid)
            refined_systems = self._aggregate_best_by_system(refined_rows)
            self._write_cached_block(detected_name, "refined", cid, cname, refined_systems)
            refined_block = self._read_cached_block(detected_name, "refined", allow_stale=True) or {"systems":refined_systems,"updated_at":int(time.time()),"cached":False,"stale":False}
        except Exception as e:
            errors.append(f"REFINADO: {e}")
            refined_block = self._read_cached_block(detected_name, "refined", allow_stale=True) or {"systems":[],"updated_at":None,"cached":False,"stale":False}
        return {"detected_name":detected_name,"commodity_name":cname,"raw":raw_block,"refined":refined_block,"error":" | ".join(errors) if errors else None}


class RegionSelector:
    def __init__(self, parent, pick_point=False):
        self.result = None; self._start_x = self._start_y = 0; self._rect = None
        with mss.mss() as sct:
            monitor = sct.monitors[0]
            screenshot = sct.grab(monitor) if not pick_point else None
            self._offset_x = monitor["left"]; self._offset_y = monitor["top"]; self._total_w = monitor["width"]; self._total_h = monitor["height"]
        self.win = tk.Toplevel(parent)
        self.win.overrideredirect(True); self.win.attributes("-topmost", True); self.win.attributes("-alpha", 0.25 if pick_point else 1.0)
        self.win.configure(bg="#000010")
        self.win.geometry(f"{self._total_w}x{self._total_h}+{self._offset_x}+{self._offset_y}")
        self.canvas = tk.Canvas(self.win, width=self._total_w, height=self._total_h, bg="#000010", highlightthickness=0, cursor="crosshair")
        self.canvas.pack()
        if screenshot is not None:
            image = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
            self.background = ImageTk.PhotoImage(image, master=self.win)
            self.canvas.create_image(0, 0, image=self.background, anchor="nw")
            instruction = ("Arrastra para marcar la zona · Esc para cancelar" if LANG == "es"
                           else "Drag to select the area · Esc to cancel")
            self.canvas.create_text(20, 20, text=instruction, anchor="nw",
                                    fill=ACCENT, font=f_ui(12, "bold"))
        if pick_point:
            self.canvas.bind("<ButtonRelease-1>", self._on_point)
            mouse_x, mouse_y = parent.winfo_pointerxy()
            instruction = ("Haz clic para colocar el aviso · Esc para cancelar" if LANG == "es"
                           else "Click to place the popup · Esc to cancel")
            self.canvas.create_text(max(12, mouse_x - self._offset_x - 120),
                                    max(12, mouse_y - self._offset_y - 32),
                                    text=instruction, anchor="nw", fill=ACCENT, font=f_ui(12, "bold"))
        else:
            self.canvas.bind("<ButtonPress-1>", self._on_press)
            self.canvas.bind("<B1-Motion>", self._on_drag)
            self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.win.bind("<Escape>", lambda e: self.win.destroy())
        self.win.wait_visibility()
        self.win.grab_set()
        self.win.focus_force()
        parent.wait_window(self.win)

    def _on_point(self, event):
        self.result = [event.x + self._offset_x, event.y + self._offset_y]
        self.win.destroy()

    def _on_press(self, e):
        self._start_x, self._start_y = e.x, e.y
        if self._rect: self.canvas.delete(self._rect)

    def _on_drag(self, e):
        if self._rect: self.canvas.delete(self._rect)
        self._rect = self.canvas.create_rectangle(self._start_x, self._start_y, e.x, e.y, outline=ACCENT, width=2, fill="", dash=(6,3))

    def _on_release(self, e):
        x1 = min(self._start_x, e.x) + self._offset_x; y1 = min(self._start_y, e.y) + self._offset_y
        x2 = max(self._start_x, e.x) + self._offset_x; y2 = max(self._start_y, e.y) + self._offset_y
        if (x2 - x1) > 10 and (y2 - y1) > 10:
            self.result = {"left":x1, "top":y1, "width":x2-x1, "height":y2-y1}
        self.win.destroy()


def _safe_widget_call(widget, fn):
    try:
        if widget is not None and int(widget.winfo_exists()) == 1: fn()
    except Exception: pass


def display_monitors(root):
    try:
        with mss.mss() as capture:
            monitors = capture.monitors[1:]
        if monitors:
            return [(m["left"], m["top"], m["width"], m["height"]) for m in monitors]
    except (OSError, mss.exception.ScreenShotError):
        pass
    return [(0, 0, root.winfo_screenwidth(), root.winfo_screenheight())]


def nearest_monitor(monitors, x, y):
    def distance(monitor):
        left, top, width, height = monitor
        dx = max(left - x, 0, x - (left + width - 1))
        dy = max(top - y, 0, y - (top + height - 1))
        return dx * dx + dy * dy

    return min(monitors, key=distance)


def fit_geometry(root, geometry):
    match = re.fullmatch(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", geometry)
    width, height, x, y = map(int, match.groups()) if match else (720, 680, 30, 30)
    left, top, max_width, max_height = nearest_monitor(
        display_monitors(root), x + width // 2, y + height // 2)
    max_height = max(1, max_height - 40)
    width = min(max(420, width), max_width)
    height = min(max(320, height), max_height)
    x = min(max(left, x), left + max_width - width)
    y = min(max(top, y), top + max_height - height)
    return f"{width}x{height}+{x}+{y}"


def detection_popup_position(monitors, region, width, height, preferred=None):
    if (isinstance(preferred, (list, tuple)) and len(preferred) == 2
            and all(type(value) is int for value in preferred)):
        x, y = preferred
        left, top, screen_width, screen_height = nearest_monitor(monitors, x, y)
        if left <= x < left + screen_width and top <= y < top + screen_height:
            return (min(x, max(left, left + screen_width - width)),
                    min(y, max(top, top + screen_height - height)))
    x, y = region["left"], region["top"]
    right, bottom = x + region["width"], y + region["height"]
    left, top, screen_width, screen_height = nearest_monitor(
        monitors, (x + right) // 2, (y + bottom) // 2)
    x_right = max(left, left + screen_width - width - 18)
    y_bottom = max(top, top + screen_height - height - 55)
    x_left = min(left + 18, x_right)
    y_top = min(top + 18, y_bottom)

    def overlap(position):
        px, py = position
        return (max(0, min(px + width, right) - max(px, x)) *
                max(0, min(py + height, bottom) - max(py, y)))

    corners = ((x_right, y_top), (x_left, y_top), (x_right, y_bottom), (x_left, y_bottom))
    return min(corners, key=overlap)


def scrollable_frame(parent):
    wrapper = tk.Frame(parent, bg=BG)
    wrapper.pack(fill="both", expand=True)
    canvas = tk.Canvas(wrapper, bg=BG, highlightthickness=0)
    scrollbar = ttk.Scrollbar(wrapper, orient="vertical", command=canvas.yview)
    scrollbar.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    canvas.configure(yscrollcommand=scrollbar.set)
    content = tk.Frame(canvas, bg=BG)
    window = canvas.create_window(0, 0, window=content, anchor="nw")
    content.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window, width=event.width))
    def scroll(event):
        widget = event.widget
        if isinstance(widget, tk.Text):
            return
        while widget is not None and widget not in (wrapper, parent):
            widget = widget.master
        if widget is wrapper:
            if event.num in (4, 5):
                steps = -1 if event.num == 4 else 1
            else:
                steps = -1 if event.delta > 0 else 1
            canvas.yview_scroll(steps, "units")
            return "break"

    root = parent.winfo_toplevel()
    root.bind("<MouseWheel>", scroll, add="+")
    root.bind("<Button-4>", scroll, add="+")
    root.bind("<Button-5>", scroll, add="+")
    return content


def mineral_name_key(name):
    name = re.sub(r"\s*\((?:ore|raw)\)\s*$", "", name, flags=re.IGNORECASE)
    key = re.sub(r"[^a-z0-9]", "", name.casefold())
    return {"quantainium": "quantanium", "aluminum": "aluminium"}.get(key, key)


def favorite_signatures(mapping):
    minerals = {}
    for signature, item in mapping.items():
        contents = ASTEROID_CONTENTS.get(item["nom"], {})
        names = contents.get("common", []) + contents.get("rare", [])
        names += MANUAL_CONTENTS.get(str(signature), [])
        if item["subrol"] == "material":
            names.append(item["nom"])
        for name in names:
            minerals.setdefault(mineral_name_key(name), (name, set()))[1].add(signature)
    return minerals


UEX_LOCATION_FIELDS = {
    "star_systems": "ids_star_systems",
    "planets": "ids_planets",
    "moons": "ids_moons",
    "poi": "ids_poi",
    "orbits": "ids_orbits",
}


LOCATION_SYSTEMS = ("Stanton", "Pyro", "Nyx")


def location_system_key(name):
    return re.sub(r"\s+system$", "", (name or "").strip().casefold())


def filter_locations_by_system(locations, system):
    if not system:
        return locations
    return [row for row in locations if location_system_key(row[3]) == system]


def rank_mineral_locations(minerals, system):
    individual = {}
    combined = {}
    for mineral, locations in minerals.items():
        best_places = {}
        for method, place, chance, star_system in filter_locations_by_system(locations, system):
            if chance is None:
                continue
            place_key = (location_system_key(star_system), place.casefold())
            if place_key not in best_places or chance > best_places[place_key][2]:
                best_places[place_key] = (method, place, chance)
            if method:
                rates = combined.setdefault((place_key, method, place), {})
                rates[mineral] = max(chance, rates.get(mineral, chance))
        individual[mineral] = sorted(best_places.values(),
                                     key=lambda row: (-row[2], row[1].casefold(), row[0]))[:4]

    shared = []
    ranked = sorted(combined.items(), key=lambda item: (
        -len(item[1]), -sum(item[1].values()) / len(item[1]), item[0]
    ))
    seen = set()
    for (place_key, method, place), rates in ranked:
        if len(rates) < 2 or place_key in seen:
            continue
        seen.add(place_key)
        shared.append((method, place, rates, sum(rates.values()) / len(rates)))
        if len(shared) == 4:
            break
    return individual, shared


def location_method_label(method):
    labels = {
        "SpaceShip_Mineables": ("Nave", "Ship"),
        "GroundVehicle_Mineables": ("ROC", "ROC"),
        "Vehicle_Mineables": ("ROC", "ROC"),
        "FPS_Mineables": ("A pie", "Hand"),
        "Harvestables": ("Recolección", "Harvesting"),
    }
    return labels.get(method, (method or "—",) * 2)[LANG != "es"]


def location_percent(chance):
    if chance is None:
        return "—"
    number = f"{chance:.3f}".rstrip("0").rstrip(".")
    return (number.replace(".", ",") if LANG == "es" else number) + " %"


def rank_refineries(reports, mineral, system):
    mineral_key = mineral_name_key(mineral)
    stations = {}
    for row in reports:
        if mineral_name_key(row.get("commodity_name") or "") != mineral_key:
            continue
        system_name = row.get("star_system_name") or ""
        if system and location_system_key(system_name) != system:
            continue
        bonus = row.get("value")
        station = (row.get("space_station_name") or row.get("outpost_name") or
                   row.get("city_name") or row.get("terminal_name"))
        if not station or type(bonus) not in (int, float):
            continue
        key = (system_name, station)
        report = (row.get("date_modified") or 0, row.get("id") or 0, bonus)
        if key not in stations or report[:2] > stations[key][:2]:
            stations[key] = report
    ranked = [(station, system_name, report[2]) for (system_name, station), report in stations.items()]
    return sorted(ranked, key=lambda row: (-row[2], row[0].casefold(), row[1]))[:3]


def mineral_locations(commodities, mineral, get_catalog):
    ids_by_endpoint = {endpoint: set() for endpoint in UEX_LOCATION_FIELDS}
    for commodity in commodities:
        if not commodity.get("is_extractable") or mineral_name_key(commodity["name"]) != mineral:
            continue
        for endpoint, field in UEX_LOCATION_FIELDS.items():
            values = str(commodity.get(field) or "").split(",")
            ids_by_endpoint[endpoint].update(int(value) for value in map(str.strip, values) if value.isdecimal())

    locations = []
    for endpoint, ids in ids_by_endpoint.items():
        if not ids:
            continue
        rows = {int(row["id"]): row for row in get_catalog(endpoint)}
        for location_id in sorted(ids):
            row = rows.get(location_id, {})
            names = (row.get("star_system_name"), row.get("planet_name"),
                     row.get("moon_name"), row.get("name"))
            path = " / ".join(dict.fromkeys(name for name in names if name))
            system = row.get("name") if endpoint == "star_systems" else row.get("star_system_name")
            locations.append((endpoint, path or f"ID {location_id}", None, system or ""))
    return sorted(set(locations))


def wiki_mineral_locations(name, get_commodity):
    slug = re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")
    slug = {"quantanium": "quantainium", "aluminium": "aluminum"}.get(slug, slug)
    base = get_commodity(slug) or {}
    commodities = [base]
    raw_ids = [entry["uuid"] for entry in base.get("raw_versions") or [] if entry.get("uuid")]
    if not base.get("locations") and not raw_ids:
        raw_ids = [f"{slug}-raw", f"{slug}-ore"]
    commodities.extend(get_commodity(identifier) or {} for identifier in raw_ids)

    locations = set()
    for commodity in commodities:
        for row in commodity.get("locations") or []:
            name = row.get("display_name") or row.get("name")
            if not name:
                continue
            parts = (row.get("system"), row.get("parent_name"), name)
            location = " / ".join(dict.fromkeys(part for part in parts if part))
            groups = {resource["group_name"] for resource in row.get("resources") or []
                      if resource.get("group_name")}
            method = next(iter(groups)) if len(groups) == 1 else ""
            chance = row.get("relative_probability_percent")
            if not method or type(chance) not in (int, float) or not 0 <= chance <= 100:
                chance = None
            locations.add((method, location, chance, row.get("system") or ""))
    return sorted(locations, key=lambda row: (
        row[2] is None, -(row[2] or 0), row[1].casefold(), row[0]
    ))


def destroy_application_window(root):
    # Tcl keeps scheduled events after Tk destroys the widgets and their commands.
    # Each Pitipen window owns its own interpreter, including its popups.
    for timer in root.tk.splitlist(root.tk.call("after", "info")):
        root.after_cancel(timer)
    root.destroy()


class Menu:
    def __init__(self):
        global LANG
        LANG = load_lang()
        try: self.mapping = load_csv(CSV_FILE)
        except Exception: self.mapping = None

        self.token_hidden = True
        self.root = tk.Tk()
        self.market_enabled_var = tk.BooleanVar(master=self.root, value=load_market_enabled())
        self.history_duration_var = tk.StringVar(master=self.root, value=str(load_history_duration()))
        self.ocr_sensitivity_var = tk.StringVar(master=self.root, value=load_ocr_sensitivity())
        self.calibration_hotkey_var = tk.StringVar(master=self.root, value=load_calibration_hotkey())
        self.hotkeys = GlobalHotkeyManager()
        self.support_popup_shown_this_session = False
        self.support_state = increment_support_launch()
        self.root.title(f"{T('app_title')} {APP_VERSION_LABEL}")
        self.root.configure(bg=BG)
        self.root.geometry(fit_geometry(self.root, "620x770+30+30"))
        body = scrollable_frame(self.root)
        self.root.attributes("-topmost", True)
        _load_icon(self.root)

        header = tk.Frame(body, bg=BG); header.pack(fill="x", padx=16, pady=(16,8))
        left = tk.Frame(header, bg=BG); left.pack(side="left", fill="x", expand=True)
        self.lbl_title = tk.Label(left, text=T("app_title"), bg=BG, fg=ACCENT, font=f_ui(18, "bold")); self.lbl_title.pack(anchor="w")
        self.lbl_subtitle = tk.Label(left, text=T("app_subtitle"), bg=BG, fg=MUTED, font=f_alt(10)); self.lbl_subtitle.pack(anchor="w", pady=(2,0))
        self.lbl_version = tk.Label(left, text=APP_VERSION_LABEL, bg=BG, fg=GOLD, font=f_alt(9, "bold")); self.lbl_version.pack(anchor="w", pady=(2,0))
        lang_box = tk.Frame(header, bg=BG); lang_box.pack(side="right")
        self.lbl_language = tk.Label(lang_box, text=T("language"), bg=BG, fg=TEXT, font=f_alt(9, "bold")); self.lbl_language.pack(anchor="e")
        self.lang_var = tk.StringVar(master=self.root, value=LANG)
        lang_menu = tk.OptionMenu(lang_box, self.lang_var, *SUPPORTED_LANGS, command=self.set_language)
        lang_menu.config(bg=PANEL, fg=TEXT, activebackground=PANEL_2, activeforeground=TEXT, relief="flat", highlightthickness=0)
        lang_menu["menu"].config(bg=PANEL, fg=TEXT)
        lang_menu.pack(anchor="e", pady=(2,0))

        self.mode_frame = tk.LabelFrame(body, text=T("search_modules"), bg=BG, fg=TEXT, bd=1, font=f_ui(10, "bold"), relief="groove", highlightbackground=BORDER)
        self.mode_frame.pack(fill="x", padx=16, pady=(0,10))
        self.mode_vars = {}; self.mode_checkbuttons = {}
        selected_modes = load_selected_modes()
        for key in ["asteroid","material","hand","salvage"]:
            var = tk.BooleanVar(value=(key in selected_modes)); self.mode_vars[key] = var
            cb = tk.Checkbutton(self.mode_frame, text=mode_label(key), variable=var, bg=BG, fg=MODE_INFO[key]["color"], activebackground=BG, activeforeground=MODE_INFO[key]["color"], selectcolor=PANEL, font=f_alt(10), anchor="w")
            cb.pack(fill="x", padx=10, pady=2); self.mode_checkbuttons[key] = cb

        self.uex_frame = tk.LabelFrame(body, text=T("uex_settings"), bg=BG, fg=TEXT, bd=1, font=f_ui(10, "bold"), relief="groove", highlightbackground=BORDER)
        self.uex_frame.pack(fill="x", padx=16, pady=(0,10))
        top_uex = tk.Frame(self.uex_frame, bg=BG); top_uex.pack(fill="x", padx=10, pady=(8,4))
        self.chk_market = tk.Checkbutton(top_uex, text=T("enable_market"), variable=self.market_enabled_var, command=self._toggle_market_enabled, bg=BG, fg=TEXT, activebackground=BG, activeforeground=TEXT, selectcolor=PANEL, font=f_alt(10))
        self.chk_market.pack(side="left")
        self.btn_help = tk.Button(top_uex, text="?", bg=PANEL, fg=ACCENT, relief="solid", bd=1, highlightbackground=BORDER, font=f_ui(9, "bold"), command=self.show_help, width=3)
        self.btn_help.pack(side="right", padx=(6,0))

        token_row = tk.Frame(self.uex_frame, bg=BG); token_row.pack(fill="x", padx=10, pady=(4,4))
        self.lbl_token = tk.Label(token_row, text=T("token"), bg=BG, fg=TEXT, font=f_alt(10, "bold")); self.lbl_token.pack(side="left")
        self.token_var = tk.StringVar(master=self.root, value=load_uex_token())
        self.entry_token = tk.Entry(token_row, textvariable=self.token_var, bg=PANEL, fg=TEXT, insertbackground=TEXT, relief="solid", bd=1, font=f_mono(10), show="*")
        self.entry_token.pack(side="left", fill="x", expand=True, padx=8)
        self.btn_show = tk.Button(token_row, text=T("show"), bg=PANEL, fg=TEXT, relief="solid", bd=1, highlightbackground=BORDER, font=f_alt(9), command=self.toggle_token_visibility)
        self.btn_show.pack(side="left")

        token_buttons = tk.Frame(self.uex_frame, bg=BG); token_buttons.pack(fill="x", padx=10, pady=(2,8))
        self.btn_save = tk.Button(token_buttons, text=T("save"), bg=PANEL, fg=ACCENT, relief="solid", bd=1, highlightbackground=BORDER, font=f_ui(9, "bold"), command=self.save_token)
        self.btn_save.pack(side="left")
        self.btn_test = tk.Button(token_buttons, text=T("test"), bg=ACCENT, fg=BG, relief="solid", bd=1, highlightbackground=BORDER, font=f_ui(9, "bold"), command=self.test_token)
        self.btn_test.pack(side="left", padx=(8,0))
        self.lbl_token_status = tk.Label(token_buttons, text="", bg=BG, fg=MUTED, font=f_alt(9))
        self.lbl_token_status.pack(side="left", padx=(12,0))

        history_row = tk.Frame(body, bg=BG)
        history_row.pack(fill="x", padx=16, pady=(0, 8))
        self.lbl_history_duration = tk.Label(history_row, text=T("history_duration"), bg=BG, fg=TEXT, font=f_alt(10, "bold"))
        self.lbl_history_duration.pack(side="left")
        self.entry_history_duration = tk.Entry(history_row, textvariable=self.history_duration_var, width=6, bg=PANEL, fg=TEXT, insertbackground=TEXT, relief="solid", bd=1, font=f_mono(10))
        self.entry_history_duration.pack(side="left", padx=8)
        self.btn_history_save = tk.Button(history_row, text=T("save"), bg=PANEL, fg=ACCENT, relief="solid", bd=1,
                                  highlightbackground=BORDER, font=f_ui(9, "bold"), command=self.save_history_setting)
        self.btn_history_save.pack(side="left")
        self.lbl_history_status = tk.Label(history_row, text="", bg=BG, fg=MUTED, font=f_alt(9))
        self.lbl_history_status.pack(side="left", padx=(8, 0))
        ocr_row = tk.Frame(body, bg=BG)
        ocr_row.pack(fill="x", padx=16, pady=(0, 8))
        self.lbl_ocr_sensitivity = tk.Label(ocr_row, text=T("ocr_sensitivity"), bg=BG, fg=TEXT, font=f_alt(10, "bold"))
        self.lbl_ocr_sensitivity.pack(side="left")
        self.ocr_options = list(OCR_SENSITIVITY_PROFILES.keys())
        self.ocr_menu = tk.OptionMenu(ocr_row, self.ocr_sensitivity_var, *self.ocr_options)
        self.ocr_menu.config(bg=PANEL, fg=TEXT, activebackground=PANEL_2, activeforeground=TEXT, relief="flat", highlightthickness=0)
        self.ocr_menu["menu"].config(bg=PANEL, fg=TEXT)
        self.ocr_menu.pack(side="left", padx=8)
        self.btn_ocr_save = tk.Button(ocr_row, text=T("save"), bg=PANEL, fg=ACCENT, relief="solid", bd=1,
                                  highlightbackground=BORDER, font=f_ui(9, "bold"), command=self.save_ocr_sensitivity_setting)
        self.btn_ocr_save.pack(side="left")
        self.lbl_ocr_status = tk.Label(ocr_row, text=ocr_sensitivity_label(self.ocr_sensitivity_var.get()), bg=BG, fg=MUTED, font=f_alt(9))
        self.lbl_ocr_status.pack(side="left", padx=(12, 0))

        hotkey_row = tk.Frame(body, bg=BG)
        hotkey_row.pack(fill="x", padx=16, pady=(0, 8))
        self.lbl_calibration_hotkey = tk.Label(hotkey_row, text=T("calibration_hotkey"), bg=BG, fg=TEXT, font=f_alt(10, "bold"))
        self.lbl_calibration_hotkey.pack(side="left")
        self.hotkey_menu = tk.OptionMenu(hotkey_row, self.calibration_hotkey_var, *HOTKEY_OPTIONS)
        self.hotkey_menu.config(bg=PANEL, fg=TEXT, activebackground=PANEL_2, activeforeground=TEXT, relief="flat", highlightthickness=0)
        self.hotkey_menu["menu"].config(bg=PANEL, fg=TEXT)
        self.hotkey_menu.pack(side="left", padx=8)
        self.btn_hotkey_save = tk.Button(hotkey_row, text=T("save"), bg=PANEL, fg=ACCENT, relief="solid", bd=1,
                                  highlightbackground=BORDER, font=f_ui(9, "bold"), command=self.save_hotkey_setting)
        self.btn_hotkey_save.pack(side="left")
        self.lbl_hotkey_status = tk.Label(hotkey_row, text="", bg=BG, fg=MUTED, font=f_alt(9))
        self.lbl_hotkey_status.pack(side="left", padx=(12, 0))

        btn_frame = tk.Frame(body, bg=BG); btn_frame.pack(fill="x", padx=16, pady=6)
        self.btn_calibrate = tk.Button(btn_frame, text=T("calibrate_zone"), bg=PANEL, fg=ACCENT, relief="solid", bd=1, highlightbackground=BORDER, font=f_ui(11, "bold"), padx=12, pady=8, command=self.calibrate)
        self.btn_calibrate.pack(fill="x", pady=4)
        self.btn_start = tk.Button(btn_frame, text=T("start_system"), bg=ACCENT, fg=BG, relief="solid", bd=1, highlightbackground=BORDER, font=f_ui(11, "bold"), padx=12, pady=10, command=self.start)
        self.btn_start.pack(fill="x", pady=4)

        extra_frame = tk.Frame(body, bg=BG); extra_frame.pack(fill="x", padx=16, pady=(6,6))
        self.btn_guide = tk.Button(extra_frame, text=T("guide"), bg=PANEL, fg=TEXT, relief="solid", bd=1, highlightbackground=BORDER, font=f_alt(10), command=self.show_guide)
        self.btn_guide.pack(side="left")
        self.btn_donate = tk.Button(extra_frame, text=T("donate"), bg=PANEL, fg=GOLD, relief="solid", bd=1, highlightbackground=BORDER, font=f_alt(10, "bold"), command=self.open_donate)
        self.btn_donate.pack(side="right")

        status_text = T("csv_loaded") if self.mapping else T("csv_error")
        status_fg = GREEN if self.mapping else RED
        self.status = tk.Label(body, text=status_text, bg=BG, fg=status_fg, font=f_alt(9)); self.status.pack(pady=(8,6))
        self.lbl_hint = tk.Label(body, text=T("calibration_hint"), bg=BG, fg=MUTED, font=f_alt(9), wraplength=560, justify="left"); self.lbl_hint.pack(padx=16, pady=(0,10))

        self.refresh_token_status(); self._toggle_market_enabled()
        footer = tk.Frame(body, bg=BG); footer.pack(fill="x", pady=(4, 8), padx=16)
        tk.Label(footer, text=APP_VERSION_LABEL, bg=BG, fg=GOLD, font=f_alt(9, "bold")).pack(side="left", anchor="w")
        center_footer = tk.Frame(footer, bg=BG)
        center_footer.pack(side="left", expand=True)
        tk.Label(center_footer, text="Creado por ", bg=BG, fg=MUTED, font=f_alt(9)).pack(side="left")
        lbl_discord = tk.Label(center_footer, text="danypolo", bg=BG, fg=ACCENT, font=f_alt(9, "bold"), cursor="hand2")
        lbl_discord.pack(side="left")
        lbl_discord.bind("<Button-1>", lambda e: webbrowser.open(DISCORD_URL))

        self._register_menu_hotkey()
        self.root.protocol("WM_DELETE_WINDOW", self.close_menu)
        self._start_update_check()
        self.root.after(700, self.maybe_show_support_popup)
        self.root.mainloop()

    def close_menu(self):
        try:
            self.hotkeys.stop()
        except Exception:
            pass
        destroy_application_window(self.root)

    def _start_update_check(self):
        threading.Thread(target=self._check_for_updates_worker, daemon=True).start()

    def _check_for_updates_worker(self):
        info = fetch_version_info()
        if not info:
            return
        if is_remote_version_newer(info.get('version', ''), APP_VERSION):
            try:
                self.root.after(600, lambda i=info: self._show_update_available(i))
            except Exception:
                pass

    def _show_update_available(self, info):
        try:
            version = info.get('version', '').strip()
            changes = info.get('changes', []) or []
            url = info.get('url', '').strip()
            body = f"Hay una nueva versión disponible: V {version}\n\nVersión actual: {APP_VERSION_LABEL}\n\nCambios:\n"
            if changes:
                body += "\n".join(f"• {c}" for c in changes)
            else:
                body += "• Correcciones y mejoras"
            body += "\n\n¿Quieres abrir la descarga?"
            if messagebox.askyesno("Actualización disponible", body):
                if url:
                    webbrowser.open(url)
        except Exception as e:
            _ocr_log(f"[update_popup] {e}")

    def set_language(self, lang):
        global LANG
        if lang not in SUPPORTED_LANGS: return
        LANG = lang; save_lang(lang); self.refresh_ui()

    def refresh_ui(self):
        self.root.title(f"{T('app_title')} {APP_VERSION_LABEL}"); self.lbl_title.config(text=T("app_title")); self.lbl_subtitle.config(text=T("app_subtitle")); self.lbl_version.config(text=APP_VERSION_LABEL); self.lbl_language.config(text=T("language"))
        self.mode_frame.config(text=T("search_modules"))
        for key, cb in self.mode_checkbuttons.items(): cb.config(text=mode_label(key))
        self.uex_frame.config(text=T("uex_settings")); self.chk_market.config(text=T("enable_market")); self.lbl_token.config(text=T("token"))
        self.btn_show.config(text=T("hide") if not self.token_hidden else T("show")); self.btn_save.config(text=T("save")); self.btn_test.config(text=T("test"))
        self.lbl_history_duration.config(text=T("history_duration")); self.btn_history_save.config(text=T("save"))
        self.lbl_ocr_sensitivity.config(text=T("ocr_sensitivity")); self.btn_ocr_save.config(text=T("save")); self.lbl_ocr_status.config(text=ocr_sensitivity_label(self.ocr_sensitivity_var.get()))
        self.lbl_calibration_hotkey.config(text=T("calibration_hotkey")); self.btn_hotkey_save.config(text=T("save"))
        self.btn_calibrate.config(text=T("calibrate_zone")); self.btn_start.config(text=T("start_system")); self.btn_guide.config(text=T("guide")); self.btn_donate.config(text=T("donate"))
        status_text = T("csv_loaded") if self.mapping else T("csv_error"); status_fg = GREEN if self.mapping else RED
        self.status.config(text=status_text, fg=status_fg); self.lbl_hint.config(text=T("calibration_hint")); self.refresh_token_status()

    def _toggle_market_enabled(self):
        enabled = self.market_enabled_var.get(); save_market_enabled(enabled)
        state = "normal" if enabled else "disabled"
        self.entry_token.config(state=state); self.btn_show.config(state=state); self.btn_save.config(state=state); self.btn_test.config(state=state); self.btn_help.config(state=state)
        self.refresh_token_status()

    def refresh_token_status(self):
        if not self.market_enabled_var.get(): self.lbl_token_status.config(text=T("market_disabled"), fg=MUTED); return
        token = self.token_var.get().strip()
        if token: self.lbl_token_status.config(text=T("token_saved"), fg=GREEN)
        else: self.lbl_token_status.config(text=T("token_not_set"), fg=MUTED)

    def toggle_token_visibility(self):
        self.token_hidden = not self.token_hidden
        self.entry_token.config(show="*" if self.token_hidden else "")
        self.btn_show.config(text=T("hide") if not self.token_hidden else T("show"))

    def save_token(self):
        save_uex_token(self.token_var.get().strip()); self.refresh_token_status()

    def test_token(self):
        token = self.token_var.get().strip()
        if not token: self.lbl_token_status.config(text=T("token_not_set"), fg=MUTED); return
        client = UEXMarketClient(token=token)
        try:
            client.test_connection(); self.lbl_token_status.config(text=T("token_valid"), fg=GREEN); save_uex_token(token)
        except Exception as e:
            self.lbl_token_status.config(text=f"{T('token_test_error')} {e}", fg=RED)

    def save_history_setting(self):
        try:
            seconds = int(self.history_duration_var.get().strip())
        except Exception:
            seconds = DETECTION_TTL
        seconds = max(5, min(300, seconds))
        self.history_duration_var.set(str(seconds))
        save_history_duration(seconds)
        self.lbl_history_status.config(text=f"{T('settings_saved')}: {seconds}s", fg=GREEN)

    def save_ocr_sensitivity_setting(self):
        value = self.ocr_sensitivity_var.get().strip()
        if value not in OCR_SENSITIVITY_PROFILES:
            value = DEFAULT_OCR_SENSITIVITY
            self.ocr_sensitivity_var.set(value)
        save_ocr_sensitivity(value)
        self.lbl_ocr_status.config(text=f"{T('settings_saved')}: {ocr_sensitivity_label(value)}", fg=GREEN)

    def save_hotkey_setting(self):
        value = self.calibration_hotkey_var.get().strip().upper()
        if value not in HOTKEY_OPTIONS:
            value = DEFAULT_CALIBRATION_HOTKEY
            self.calibration_hotkey_var.set(value)
        save_calibration_hotkey(value)
        self._register_menu_hotkey()
        status = f"{T('hotkey_saved')}: {value}"
        if keyboard is None:
            status = T('hotkeys_unavailable')
        self.lbl_hotkey_status.config(text=status, fg=GREEN if keyboard is not None else RED)

    def _register_menu_hotkey(self):
        self.hotkeys.clear()
        if keyboard is None:
            self.lbl_hotkey_status.config(text=T('hotkeys_unavailable'), fg=RED)
            return
        hotkey = load_calibration_hotkey()
        ok = self.hotkeys.add(hotkey, lambda: self.root.after(0, self.calibrate), exclusive=True)
        self.lbl_hotkey_status.config(text=(f"{hotkey}" if ok else T('hotkeys_unavailable')), fg=GREEN if ok else RED)

    def show_help(self): messagebox.showinfo(T("help_title"), T("help_body"))
    def show_guide(self): messagebox.showinfo(T("guide_title"), T("guide_body"))

    def maybe_show_support_popup(self):
        if self.support_popup_shown_this_session:
            return
        state = get_support_state()
        launch_count = int(state.get("launch_count", 0))
        if int(state.get("support_clicked", 0)) or int(state.get("prompt_disabled", 0)):
            return
        if launch_count <= 0 or launch_count % SUPPORT_PROMPT_INTERVAL != 0:
            return
        if int(state.get("last_prompt_launch", 0)) == launch_count:
            return
        self.support_popup_shown_this_session = True
        record_support_prompt_shown(launch_count)
        if self._show_support_popup_dialog():
            self.open_donate()

    def _show_support_popup_dialog(self):
        result = {"support": False}
        win = tk.Toplevel(self.root)
        win.title(T("support_popup_title"))
        win.configure(bg=BG)
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.transient(self.root)
        win.grab_set()
        _load_icon(win)

        body = tk.Frame(win, bg=BG)
        body.pack(fill="both", expand=True, padx=18, pady=18)

        tk.Label(body, text=T("support_popup_title"), bg=BG, fg=ACCENT, font=f_ui(12, "bold")).pack(anchor="w")
        tk.Label(
            body,
            text=T("support_popup_body"),
            bg=BG,
            fg=TEXT,
            font=f_alt(10),
            justify="left",
            wraplength=420,
        ).pack(anchor="w", pady=(10, 14))

        buttons = tk.Frame(body, bg=BG)
        buttons.pack(fill="x")

        def _support():
            result["support"] = True
            win.destroy()

        def _continue():
            win.destroy()

        tk.Button(
            buttons,
            text=T("donate"),
            bg=ACCENT,
            fg=BG,
            relief="solid",
            bd=1,
            highlightbackground=BORDER,
            font=f_ui(9, "bold"),
            command=_support,
        ).pack(side="right")
        tk.Button(
            buttons,
            text=T("support_popup_continue"),
            bg=PANEL,
            fg=TEXT,
            relief="solid",
            bd=1,
            highlightbackground=BORDER,
            font=f_alt(9),
            command=_continue,
        ).pack(side="right", padx=(0, 8))

        win.update_idletasks()
        x = self.root.winfo_x() + max(20, (self.root.winfo_width() - win.winfo_width()) // 2)
        y = self.root.winfo_y() + max(20, (self.root.winfo_height() - win.winfo_height()) // 2)
        win.geometry(f"+{x}+{y}")
        self.root.wait_window(win)
        return result["support"]

    def open_donate(self):
        if PAYPAL_URL.strip():
            mark_support_clicked()
            self.support_state = get_support_state()
            webbrowser.open(PAYPAL_URL.strip())
        else:
            messagebox.showinfo(T("donate"), T("donate_not_configured"))

    def get_selected_modes(self):
        modes = {k for k,v in self.mode_vars.items() if v.get()}
        if not modes:
            modes = set(DEFAULT_MODES); self.mode_vars[next(iter(modes))].set(True)
        return modes

    def calibrate(self):
        self.root.withdraw()
        try:
            selector = RegionSelector(self.root)
            if selector.result:
                CONFIG_FILE.write_text(json.dumps(selector.result, indent=2), encoding="utf-8")
                self.status.config(text=T("csv_loaded") if self.mapping else T("csv_error"), fg=GREEN if self.mapping else RED)
        except Exception as e:
            messagebox.showerror(T("calibrate_zone"), str(e))
        finally:
            self.root.deiconify()
            self.root.lift()
            try:
                self.root.attributes("-topmost", True)
                self.root.focus_force()
            except Exception:
                pass

    def start(self):
        if not self.mapping: messagebox.showerror("Error", T("csv_error")); return
        if not CONFIG_FILE.exists(): messagebox.showwarning(T("calibrate_zone"), T("calibration_hint")); return
        modes = self.get_selected_modes(); save_selected_modes(modes)
        region = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        self.close_menu()
        App(region, self.mapping, modes)


class App:
    def _ui_after(self, delay_ms, fn):
        try:
            if self.running and self.root is not None and int(self.root.winfo_exists()) == 1:
                self.root.after(delay_ms, fn)
        except Exception:
            pass

    def _ensure_overlay_height(self):
        if self.running and self.root is not None and not self.dragging_overlay:
            geometry = self.root.geometry()
            fitted = fit_geometry(self.root, geometry)
            if fitted != geometry:
                self.root.geometry(fitted)

    def _ui_call(self, fn):
        self._ui_after(0, fn)

    def _show_overlay(self):
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.focus_force()
        except Exception:
            pass

    def _minimize_overlay(self):
        self.overlay_minimized = True
        self.root.overrideredirect(False)
        try:
            self.root.iconify()
            if self.favorite_banner_window is not None:
                self.favorite_banner_window.withdraw()
        except tk.TclError:
            self.overlay_minimized = False
            self.root.overrideredirect(True)

    def _restore_overlay_frame(self, event):
        if event.widget is self.root and self.overlay_minimized and self.root.state() == "normal":
            self.overlay_minimized = False
            self.root.after_idle(self._restore_overlay_frame_style)

    def _restore_overlay_frame_style(self):
        if self.running and not self.overlay_minimized:
            self.root.overrideredirect(True)
            self.root.attributes("-topmost", True)
            self._render_favorite_banner()

    def _calibrate_from_overlay(self):
        if self.selecting_radar_area:
            return
        self.selecting_radar_area = True
        was_minimized = self.overlay_minimized
        try:
            self._clear_favorite_alert()
            if not was_minimized:
                self.root.withdraw()
                self.root.update_idletasks()
            selector = RegionSelector(self.root)
            if selector.result:
                CONFIG_FILE.write_text(json.dumps(selector.result, indent=2), encoding="utf-8")
                self.region = selector.result
                self.reset_detection()
        except Exception as e:
            self.info_label.config(text=f"{T('ocr_error')} {e}", fg=RED)
        finally:
            self.selecting_radar_area = False
            if not was_minimized:
                self._show_overlay()

    def _register_app_hotkeys(self):
        self.hotkeys.clear()
        if keyboard is None:
            return
        self.hotkeys.add(DEFAULT_SHOW_OVERLAY_HOTKEY, lambda: self.root.after(0, self._show_overlay))
        self.hotkeys.add(load_calibration_hotkey(),
                         lambda: self.root.after(0, self._calibrate_from_overlay), exclusive=True)

    def __init__(self, region, mapping, active_modes):
        global LANG
        LANG = load_lang()
        self.region = region; self.mapping = mapping; self.lookup = build_lookup(mapping); self.active_modes = set(active_modes)
        self.running = True; self.confirmed_value = None; self.history = []; self.last_seen_time = 0; self.recent_detections = []
        self.history_duration = load_history_duration()
        self.ocr_profile = get_ocr_profile()
        self.market_enabled = load_market_enabled(); self.market_client = UEXMarketClient(token=load_uex_token()); self.market_request_id = 0; self.current_market_material = None; self.current_market_kind = None
        self.hotkeys = GlobalHotkeyManager()

        self.root = tk.Tk(); self.root.title(T("app_title")); self.root.configure(bg=BG); self.root.attributes("-topmost", True); self.root.geometry(fit_geometry(self.root, load_overlay_geometry())); self.root.overrideredirect(True); _load_icon(self.root)
        self.overlay_minimized = False
        self.root.bind("<Map>", self._restore_overlay_frame)
        self.dragging_overlay = False
        self._drag_x = 0; self._drag_y = 0
        self._resize_start_x = 0; self._resize_start_y = 0; self._resize_start_w = 0; self._resize_start_h = 0

        top = tk.Frame(self.root, bg=PANEL_2, height=34, highlightthickness=1, highlightbackground=BORDER); top.pack(fill="x")
        self.lbl_overlay_title = tk.Label(top, text=f"{T('app_title').upper()} · {APP_VERSION_LABEL}", bg=PANEL_2, fg=ACCENT, font=f_ui(10, "bold")); self.lbl_overlay_title.pack(side="left", padx=8)
        for handle in (top, self.lbl_overlay_title):
            handle.bind("<ButtonPress-1>", self._start_drag)
            handle.bind("<B1-Motion>", self._do_drag)
            handle.bind("<ButtonRelease-1>", self._end_drag)
        tk.Button(top, text="↻", bg=PANEL_2, fg=TEXT, relief="flat", command=self.reset_detection, font=f_ui(10, "bold")).pack(side="right", padx=2)
        tk.Button(top, text="×", bg=PANEL_2, fg=RED, relief="flat", command=self.close, font=f_ui(11, "bold")).pack(side="right", padx=2)
        tk.Button(top, text="−", bg=PANEL_2, fg=TEXT, relief="flat",
                  command=self._minimize_overlay, font=f_ui(11, "bold")).pack(side="right", padx=2)
        tk.Button(top, text="≡", bg=PANEL_2, fg=TEXT, relief="flat", command=self.back_to_menu, font=f_ui(10, "bold")).pack(side="right", padx=2)

        tk.Button(top, text="Zona" if LANG == "es" else "Area", bg=PANEL_2, fg=ACCENT,
                  relief="flat", command=self._calibrate_from_overlay,
                  font=f_ui(9, "bold")).pack(side="right", padx=2)

        grip = tk.Label(self.root, text="◢", bg=BG, fg=BORDER, font=f_mono(10), cursor="size_nw_se")
        grip.pack(side="bottom", anchor="se", padx=2, pady=1)
        grip.bind("<ButtonPress-1>", self._start_resize)
        grip.bind("<B1-Motion>", self._do_resize)

        self._configure_overlay_styles()
        notebook = ttk.Notebook(self.root, style="Pitipen.TNotebook")
        notebook.pack(fill="both", expand=True)
        scanner = tk.Frame(notebook, bg=BG)
        notebook.add(scanner, text="Escáner" if LANG == "es" else "Scanner")
        self.locations_tab = tk.Frame(notebook, bg=BG)
        notebook.add(self.locations_tab, text="Ubicaciones" if LANG == "es" else "Locations")
        self._build_locations_tab()
        comparison_tab = tk.Frame(notebook, bg=BG)
        notebook.add(comparison_tab, text="Comparar minerales" if LANG == "es" else "Compare minerals")
        self._build_comparison_tab(comparison_tab)
        body = scrollable_frame(scanner)
        mode_frame = tk.Frame(body, bg=BG); mode_frame.pack(fill="x", padx=8, pady=(6,3))
        self.mode_vars = {}; self.mode_checkbuttons = {}
        for key in ["asteroid","material","hand","salvage"]:
            var = tk.BooleanVar(value=(key in self.active_modes)); self.mode_vars[key] = var
            cb = tk.Checkbutton(mode_frame, text=mode_label(key), variable=var, command=self.apply_mode_selection, bg=BG, fg=MODE_INFO[key]["color"], activebackground=BG, activeforeground=MODE_INFO[key]["color"], selectcolor=PANEL, font=f_alt(9))
            row, column = divmod(len(self.mode_checkbuttons), 2)
            cb.grid(row=row, column=column, sticky="w", padx=3)
            self.mode_checkbuttons[key] = cb

        self._build_favorites(body)

        val_frame = tk.Frame(body, bg=BG); val_frame.pack(fill="x", padx=8, pady=(2,0))
        self.lbl_value = tk.Label(val_frame, text=T("value"), bg=BG, fg=MUTED, font=f_ui(8)); self.lbl_value.pack(anchor="w")
        self.val_label = tk.Label(val_frame, text="—", bg=BG, fg=ACCENT, font=f_mono(22, "bold"), anchor="w"); self.val_label.pack(fill="x")

        manual = tk.Frame(body, bg=BG); manual.pack(fill="x", padx=8, pady=4)
        self.manual_var = tk.StringVar()
        entry = tk.Entry(manual, textvariable=self.manual_var, bg=PANEL, fg=MUTED, insertbackground=TEXT, relief="solid", bd=1, font=f_mono(11))
        entry.pack(side="left", fill="x", expand=True, padx=(0,6))
        entry.bind("<Return>", lambda e: self.apply_manual())
        _placeholder = T("manual_entry_hint")
        def _on_focus_in(e):
            if entry.get() == _placeholder:
                entry.delete(0, "end"); entry.config(fg=TEXT)
        def _on_focus_out(e):
            if not entry.get().strip():
                entry.insert(0, _placeholder); entry.config(fg=MUTED)
        entry.insert(0, _placeholder)
        entry.bind("<FocusIn>", _on_focus_in)
        entry.bind("<FocusOut>", _on_focus_out)
        self.btn_apply = tk.Button(manual, text=T("apply"), bg=ACCENT, fg=BG, relief="solid", bd=1, highlightbackground=BORDER, command=self.apply_manual, font=f_ui(9, "bold")); self.btn_apply.pack(side="left")

        self.info_label = tk.Label(body, text=T("scanning"), bg=BG, fg=MUTED, font=f_alt(9), anchor="w", justify="left"); self.info_label.pack(fill="x", padx=8, pady=(0,2))
        self.history_hint_label = tk.Label(body, text=T("click_history_hint"), bg=BG, fg=MUTED, font=f_alt(8), anchor="w", justify="left")
        self.history_hint_label.pack(fill="x", padx=8, pady=(0,4))
        self.result_frame = tk.Frame(body, bg=BG); self.result_frame.pack(fill="x", padx=8, pady=(0,8))
        self.market_frame = tk.Frame(body, bg=BG); self.market_frame.pack(fill="both", expand=True, padx=8, pady=(0,8))
        market_header = tk.Frame(self.market_frame, bg=BG); market_header.pack(fill="x", pady=(0,4))
        self.lbl_market_title = tk.Label(market_header, text=T("market_uex"), bg=BG, fg=ACCENT, font=f_ui(10, "bold")); self.lbl_market_title.pack(side="left")
        self.market_status = tk.Label(market_header, text=T("market_disabled") if not self.market_enabled else T("no_material_selected"), bg=BG, fg=MUTED, font=f_alt(8)); self.market_status.pack(side="right")
        self.market_error = tk.Label(self.market_frame, text="", bg=BG, fg=RED, font=f_alt(8), anchor="w", justify="left", wraplength=680); self.market_error.pack(fill="x", pady=(0,4))
        self.market_cards = tk.Frame(self.market_frame, bg=BG); self.market_cards.pack(fill="both", expand=True)

        self.selecting_radar_area = False
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True); self.monitor_thread.start()
        self._register_app_hotkeys()
        self._ui_after(200, self._ensure_overlay_height)
        self._ui_after(500, self._cleanup_old_detections)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<Alt-F4>", lambda event: self.close())
        self.root.mainloop()

    def _configure_overlay_styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Pitipen.TNotebook", background=BG, borderwidth=0)
        style.configure("Pitipen.TNotebook.Tab", background=PANEL, foreground=TEXT,
                        font=f_ui(9, "bold"), padding=(10, 6))
        style.map("Pitipen.TNotebook.Tab", background=[("selected", PANEL_2)],
                  foreground=[("selected", ACCENT)])
        style.configure("Pitipen.TCombobox", background=PANEL, fieldbackground=PANEL,
                        foreground=TEXT, arrowcolor=ACCENT, bordercolor=BORDER)
        style.map("Pitipen.TCombobox", fieldbackground=[("readonly", PANEL), ("disabled", BG)],
                  foreground=[("disabled", MUTED), ("readonly", TEXT)], selectbackground=[("readonly", PANEL)],
                  selectforeground=[("readonly", TEXT)])
        self.root.option_add("*TCombobox*Listbox.background", PANEL)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.root.option_add("*TCombobox*Listbox.selectForeground", BG)
        self.root.option_add("*TCombobox*Listbox.font", f_alt(10))
        style.configure("Pitipen.Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                        font=f_alt(10), rowheight=25, borderwidth=0)
        style.configure("Pitipen.Treeview.Heading", background=PANEL_2, foreground=ACCENT,
                        font=f_ui(9, "bold"), bordercolor=BORDER)
        style.map("Pitipen.Treeview", background=[("selected", ACCENT)], foreground=[("selected", BG)])
        style.map("Pitipen.Treeview.Heading", background=[("active", PANEL)])
        style.configure("Pitipen.Vertical.TScrollbar", background=PANEL, troughcolor=BG,
                        bordercolor=BORDER, arrowcolor=TEXT, lightcolor=PANEL, darkcolor=PANEL)
        style.map("Pitipen.Vertical.TScrollbar", background=[("active", BORDER)])

    def _build_locations_tab(self):
        tab = self.locations_tab
        self.location_catalogs = {}
        self.wiki_location_cache = {}
        self.location_result = Queue()
        self.refinery_cache = None
        self.refinery_request = None
        self.refinery_reports = None
        self.refinery_mineral = None
        self.refinery_error = False
        self.loaded_locations = []
        self.location_summary = ""
        self.loaded_mineral = None
        self.comparison_minerals = {}
        self.location_system_var = tk.StringVar(master=self.root, value="Todos" if LANG == "es" else "All")
        options = {mineral_name_key(name): name for name in SURFACE_MINING_MATERIALS}
        options.update({key: name for key, (name, _) in favorite_signatures(self.mapping).items()})
        controls = tk.Frame(tab, bg=BG)
        controls.pack(fill="x", padx=6, pady=6)
        names = sorted(options.values(), key=str.casefold)
        self.location_mineral = ttk.Combobox(controls, values=names, state="readonly",
                                             style="Pitipen.TCombobox", font=f_alt(10))
        self.location_mineral.bind("<<ComboboxSelected>>", self._enable_location_lookup)
        self.location_mineral.configure(width=12)
        self.location_mineral.pack(side="left", fill="x", expand=True)
        self.location_button = tk.Button(controls, text="Consultar" if LANG == "es" else "Look up",
                                         command=self._load_locations, bg=PANEL, fg=ACCENT,
                                         activebackground=PANEL_2, activeforeground=ACCENT,
                                         disabledforeground=MUTED, font=f_ui(9, "bold"),
                                         relief="solid", bd=1, padx=6, pady=2)
        self.location_button.configure(state="disabled")
        self.location_button.pack(side="left", padx=(6, 0))
        self.clear_locations_button = tk.Button(
            controls, text="Limpiar filtros" if LANG == "es" else "Clear filters",
            command=self._clear_location_filters, bg=PANEL, fg=ACCENT,
            activebackground=PANEL_2, activeforeground=ACCENT, disabledforeground=MUTED,
            font=f_ui(9, "bold"), relief="solid", bd=1, padx=6, pady=2)
        self.clear_locations_button.pack(side="left", padx=(6, 0))
        self.add_mineral_button = tk.Button(
            controls, text="Añadir mineral" if LANG == "es" else "Add mineral",
            command=self._add_comparison_mineral, bg=PANEL, fg=ACCENT,
            activebackground=PANEL_2, activeforeground=ACCENT, disabledforeground=MUTED,
            font=f_ui(9, "bold"), relief="solid", bd=1, padx=6, pady=2, state="disabled")
        self.add_mineral_button.pack(side="left", padx=(6, 0))
        filters = tk.Frame(tab, bg=BG)
        filters.pack(fill="x", padx=6, pady=(0, 6))
        tk.Label(filters, text="Sistema" if LANG == "es" else "System",
                 bg=BG, fg=TEXT, font=f_alt(9)).pack(side="left", padx=(0, 6))
        self.location_system = ttk.Combobox(
            filters, values=(("Todos" if LANG == "es" else "All"), *LOCATION_SYSTEMS),
            textvariable=self.location_system_var, state="readonly", width=12,
            style="Pitipen.TCombobox", font=f_alt(10))
        self.location_system.current(0)
        self.location_system.bind("<<ComboboxSelected>>", self._change_location_system)
        self.location_system.pack(side="left")
        self.location_status = tk.Label(tab, bg=BG, fg=MUTED, anchor="w", wraplength=365,
                                        justify="left", font=f_alt(9))
        self.location_status.pack(fill="x", padx=6)
        self.refinery_panel = tk.LabelFrame(tab, text="Mejores refinerías · UEX" if LANG == "es" else "Best refineries · UEX",
                                           bg=PANEL, fg=ACCENT, font=f_ui(9, "bold"),
                                           bd=1, relief="groove")
        self.refinery_text = tk.Label(self.refinery_panel, bg=PANEL, fg=TEXT, font=f_alt(9),
                                      anchor="w", justify="left", wraplength=365)
        self.refinery_text.pack(fill="x", padx=6, pady=4)
        table = tk.Frame(tab, bg=BG)
        table.pack(fill="both", expand=True, padx=6, pady=6)
        self.location_rows = ttk.Treeview(table, columns=("type", "location", "chance"),
                                          show="headings", style="Pitipen.Treeview")
        columns = [
            ("type", "Método / tipo" if LANG == "es" else "Method / type", 108),
            ("location", "Ubicación" if LANG == "es" else "Location", 220),
            ("chance", "Aparición %" if LANG == "es" else "Spawn %", 88),
        ]
        for key, label, width in columns:
            self.location_rows.heading(key, text=label)
            self.location_rows.column(key, width=width, stretch=key == "location")
        scrollbar = ttk.Scrollbar(table, orient="vertical", command=self.location_rows.yview,
                                  style="Pitipen.Vertical.TScrollbar")
        self.location_rows.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.location_rows.pack(side="left", fill="both", expand=True)

    def _enable_location_lookup(self, event):
        self.location_button.configure(state="normal")
        self._update_add_mineral_button()

    def _update_add_mineral_button(self):
        mineral = self.location_mineral.get()
        available = mineral and mineral not in self.comparison_minerals
        state = "normal" if available and not self.location_mineral.instate(["disabled"]) else "disabled"
        self.add_mineral_button.configure(state=state)

    def _change_location_system(self, event=None):
        self._render_filtered_locations()
        self._render_refineries()
        self._render_comparison()

    def _add_comparison_mineral(self):
        mineral = self.location_mineral.get()
        if not mineral or mineral in self.comparison_minerals:
            return
        if mineral == self.loaded_mineral:
            self.comparison_minerals[mineral] = self.loaded_locations
            self._update_add_mineral_button()
            self._render_comparison()
        else:
            self._load_locations(add_to_comparison=True)

    def _clear_location_filters(self):
        self.location_mineral.set("")
        self.location_system.current(0)
        self.loaded_locations = []
        self.loaded_mineral = None
        self.location_summary = ""
        self.refinery_request = None
        self.refinery_mineral = None
        self._change_location_system()
        self.location_button.configure(state="disabled")
        self._update_add_mineral_button()

    def _load_locations(self, add_to_comparison=False):
        mineral = self.location_mineral.get()
        self.location_button.configure(state="disabled")
        self.location_mineral.state(["disabled"])
        self._update_add_mineral_button()
        self.loaded_mineral = None
        self.clear_locations_button.configure(state="disabled")
        self.loaded_locations = []
        self.location_summary = ""
        self._render_filtered_locations()
        self.location_system.state(["disabled"])
        self.location_status.configure(text="Consultando ubicaciones…" if LANG == "es" else "Loading locations…")
        token = load_uex_token()
        threading.Thread(target=self._fetch_locations, args=(mineral, token), daemon=True).start()
        self._load_refineries(mineral, token)
        self.root.after(100, self._poll_locations, mineral, add_to_comparison)

    def _load_refineries(self, mineral, token):
        self.refinery_mineral = mineral
        self.refinery_reports = None
        self.refinery_error = False
        result = Queue()
        self.refinery_request = result
        self._render_refineries()
        threading.Thread(target=self._fetch_refineries, args=(result, token), daemon=True).start()
        self.root.after(100, self._poll_refineries, result)

    def _fetch_refineries(self, result, token):
        cached = self.refinery_cache
        if cached is not None and time.monotonic() - cached[0] < UEX_CACHE_TTL:
            result.put((cached[1], False))
            return

        headers = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        try:
            response = requests.get("https://api.uexcorp.uk/2.0/refineries_yields",
                                    headers=headers, timeout=UEX_HTTP_TIMEOUT)
            response.raise_for_status()
            payload = response.json()
            if payload.get("status") != "ok" or not isinstance(payload.get("data"), list):
                raise UEXMarketError("Unexpected UEX refinery response")
            reports = payload["data"]
            self.refinery_cache = (time.monotonic(), reports)
            result.put((reports, False))
        except (requests.RequestException, ValueError, AttributeError, UEXMarketError):
            result.put(([], True))

    def _poll_refineries(self, result):
        if self.refinery_request is not result:
            return
        try:
            self.refinery_reports, self.refinery_error = result.get_nowait()
        except Empty:
            self.root.after(100, self._poll_refineries, result)
            return
        self._render_refineries()

    def _render_refineries(self):
        if self.refinery_mineral is None:
            self.refinery_panel.pack_forget()
            return
        self.refinery_panel.pack(fill="x", padx=6, pady=(2, 0), after=self.location_status)
        spanish = LANG == "es"
        if self.refinery_reports is None:
            text = "Consultando rendimientos…" if spanish else "Loading refinery yields…"
        elif self.refinery_error:
            text = "No se pudo consultar UEX." if spanish else "Could not load UEX data."
        else:
            system = self.location_system_var.get()
            system = system.casefold() if system in LOCATION_SYSTEMS else ""
            ranked = rank_refineries(self.refinery_reports, self.refinery_mineral, system)
            if ranked:
                lines = [f"{bonus:+g} %  ·  {station} ({system_name})" if system_name
                         else f"{bonus:+g} %  ·  {station}" for station, system_name, bonus in ranked]
                text = "\n".join(lines)
            else:
                text = ("Sin datos de rendimiento para este mineral en el filtro actual." if spanish
                        else "No refinery yield data for this mineral under the current filter.")
        self.refinery_text.configure(text=text)

    def _fetch_wiki_locations(self, name):
        cached = self.wiki_location_cache.get(name)
        if cached is not None and time.monotonic() - cached[0] < 3600:
            return cached[1]

        with requests.Session() as session:
            def get_commodity(identifier):
                response = session.get(f"https://api.star-citizen.wiki/api/commodities/{identifier}",
                                       headers={"Accept": "application/json"}, timeout=UEX_HTTP_TIMEOUT)
                if response.status_code == 404:
                    return None
                response.raise_for_status()
                return response.json()["data"]

            rows = wiki_mineral_locations(name, get_commodity)
        self.wiki_location_cache[name] = (time.monotonic(), rows)
        return rows

    def _fetch_locations(self, mineral, token):
        errors = (requests.RequestException, ValueError, TypeError, KeyError, AttributeError)
        try:
            wiki_rows = self._fetch_wiki_locations(mineral)
        except errors:
            wiki_rows = []
        if wiki_rows:
            self.location_result.put((wiki_rows, "wiki", None))
            return

        try:
            with requests.Session() as session:
                def get_catalog(endpoint):
                    cached_at, rows = self.location_catalogs.get(endpoint, (0, []))
                    if time.monotonic() - cached_at >= 3600 or endpoint not in self.location_catalogs:
                        headers = {"Accept": "application/json"}
                        if token:
                            headers["Authorization"] = f"Bearer {token}"
                        response = session.get(f"https://api.uexcorp.uk/2.0/{endpoint}",
                                               headers=headers, timeout=UEX_HTTP_TIMEOUT)
                        response.raise_for_status()
                        payload = response.json()
                        if payload.get("status") != "ok" or not isinstance(payload.get("data"), list):
                            raise UEXMarketError("Unexpected UEX response")
                        rows = payload["data"]
                        self.location_catalogs[endpoint] = (time.monotonic(), rows)
                    return rows

                locations = mineral_locations(get_catalog("commodities"), mineral_name_key(mineral), get_catalog)
            self.location_result.put((locations, "uex", None))
        except errors + (UEXMarketError,) as error:
            response = getattr(error, "response", None)
            self.location_result.put(([], "uex", f"HTTP {response.status_code}" if response is not None else "UEX"))

    def _poll_locations(self, mineral, add_to_comparison):
        try:
            locations, source, error = self.location_result.get_nowait()
        except Empty:
            self.root.after(100, self._poll_locations, mineral, add_to_comparison)
            return
        self.location_button.configure(state="normal")
        self.location_mineral.state(["!disabled"])
        self.clear_locations_button.configure(state="normal")
        self.location_system.state(["!disabled"])
        spanish = LANG == "es"
        if error:
            status = f"Consulta fallida ({error})." if spanish else f"Lookup failed ({error})."
        elif source == "wiki":
            status = ("Star Citizen Wiki · % entre los depósitos de cada método."
                      if spanish else "Star Citizen Wiki · % among deposits for each method.")
        elif locations:
            status = ("UEX · Ubicaciones sin datos de aparición."
                      if spanish else "UEX · Locations without spawn data.")
        else:
            status = ("No se encontraron ubicaciones." if spanish else "No locations found.")
        self.loaded_locations = locations
        self.location_summary = status
        if not error:
            self.loaded_mineral = mineral
            if add_to_comparison:
                self.comparison_minerals[mineral] = locations
        self._update_add_mineral_button()
        self._change_location_system()

    def _render_filtered_locations(self, event=None):
        spanish = LANG == "es"
        system = self.location_system.get().casefold() if self.location_system.current() > 0 else ""
        locations = filter_locations_by_system(self.loaded_locations, system)
        self.location_rows.delete(*self.location_rows.get_children())
        status = self.location_summary
        if self.loaded_locations and not locations:
            status = ("Sin resultados en este sistema." if spanish else "No results in this system.")
        self.location_status.configure(text=status)
        location_types = dict(zip(UEX_LOCATION_FIELDS,
                                  ("Sistema", "Planeta", "Luna", "Punto de interés", "Órbita") if spanish
                                  else ("System", "Planet", "Moon", "Point of interest", "Orbit")))
        for kind, location, chance, _system in locations:
            self.location_rows.insert("", "end", values=(
                location_types.get(kind, location_method_label(kind)), location, location_percent(chance)
            ))

    def _build_comparison_tab(self, tab):
        spanish = LANG == "es"
        controls = tk.Frame(tab, bg=BG)
        controls.pack(fill="x", padx=8, pady=6)
        tk.Label(controls, text="Sistema" if spanish else "System", bg=BG, fg=TEXT,
                 font=f_alt(9)).pack(side="left", padx=(0, 6))
        systems = ttk.Combobox(controls, values=(("Todos" if spanish else "All"), *LOCATION_SYSTEMS),
                               textvariable=self.location_system_var, state="readonly",
                               width=12, style="Pitipen.TCombobox", font=f_alt(10))
        systems.pack(side="left")
        systems.bind("<<ComboboxSelected>>", self._change_location_system)
        tk.Button(controls, text="Limpiar lista" if spanish else "Clear list",
                  command=self._clear_comparison, bg=PANEL, fg=ACCENT, relief="solid",
                  bd=1, font=f_ui(9, "bold")).pack(side="right")
        self.comparison_body = scrollable_frame(tab)
        self._render_comparison()

    def _clear_comparison(self):
        self.comparison_minerals.clear()
        self._update_add_mineral_button()
        self._render_comparison()

    def _remove_comparison_mineral(self, mineral):
        self.comparison_minerals.pop(mineral, None)
        self._update_add_mineral_button()
        self._render_comparison()

    def _render_comparison(self):
        body = self.comparison_body
        for widget in body.winfo_children():
            widget.destroy()
        spanish = LANG == "es"

        def label(parent, text, color=TEXT, heading=False):
            return tk.Label(parent, text=text, bg=PANEL, fg=color, justify="left", anchor="w",
                            font=f_ui(9, "bold") if heading else f_alt(10), wraplength=350)

        if not self.comparison_minerals:
            text = "Añade minerales desde Ubicaciones." if spanish else "Add minerals from Locations."
            label(body, text, MUTED).pack(fill="x", padx=8, pady=6)
            return

        system = self.location_system_var.get()
        system = system.casefold() if system in LOCATION_SYSTEMS else ""
        individual, shared = rank_mineral_locations(self.comparison_minerals, system)
        routes = tk.Frame(body, bg=PANEL)
        routes.pack(fill="x", padx=8, pady=4)
        label(routes, "Mejores ubicaciones compartidas" if spanish else "Best shared locations",
              ACCENT, True).pack(fill="x", padx=6, pady=4)
        if not shared:
            text = ("No hay ubicaciones con datos para dos o más minerales del mismo método."
                    if spanish else "No locations have rates for two or more minerals with the same method.")
            label(routes, text, MUTED).pack(fill="x", padx=6, pady=4)
        total = len(individual)
        for method, place, rates, average in shared:
            coverage = f"{len(rates)}/{total}"
            title = f"{place} · {location_method_label(method)}"
            summary = f"{coverage} · {'Media' if spanish else 'Mean'} {location_percent(average)}"
            if len(rates) < total:
                summary += " · Cobertura parcial" if spanish else " · Partial coverage"
            details = ", ".join(f"{name}: {location_percent(rates[name]) if name in rates else ('Sin datos' if spanish else 'No data')}"
                                for name in individual)
            label(routes, title, TEXT, True).pack(fill="x", padx=6, pady=(5, 0))
            label(routes, summary, GOLD).pack(fill="x", padx=6)
            label(routes, details).pack(fill="x", padx=6, pady=(0, 4))

        for mineral, rows in individual.items():
            card = tk.Frame(body, bg=PANEL)
            card.pack(fill="x", padx=8, pady=4)
            header = tk.Frame(card, bg=PANEL)
            header.pack(fill="x", padx=6, pady=4)
            label(header, mineral, ACCENT, True).pack(side="left")
            tk.Button(header, text="Quitar" if spanish else "Remove",
                      command=lambda name=mineral: self._remove_comparison_mineral(name),
                      bg=PANEL_2, fg=TEXT, relief="flat", font=f_ui(9, "bold")).pack(side="right")
            if not rows:
                label(card, "Sin datos de aparición." if spanish else "No spawn data.", MUTED).pack(fill="x", padx=6)
            for method, place, chance in rows:
                label(card, f"{location_percent(chance)} · {place} · {location_method_label(method)}").pack(fill="x", padx=6, pady=2)

    def _build_favorites(self, parent):
        preferences = load_prefs()
        self.favorite_catalog = favorite_signatures(self.mapping)
        selected = preferences.get("__favorite_minerals__", [])
        controls = tk.Frame(parent, bg=BG)
        controls.pack(fill="x", padx=8)
        dropdown = tk.Menubutton(controls, text="Minerales favoritos ▾" if LANG == "es" else "Favorite minerals ▾",
                                 bg=PANEL, fg=ACCENT, activebackground=PANEL_2, activeforeground=ACCENT,
                                 font=f_ui(9, "bold"), relief="solid", bd=1, padx=6, pady=2)
        dropdown.pack(side="left")
        menu = tk.Menu(dropdown, tearoff=False, bg=PANEL, fg=TEXT,
                       activebackground=PANEL_2, activeforeground=ACCENT, font=f_alt(10))
        dropdown.configure(menu=menu)
        self.favorite_vars = {}
        for key, (name, _) in sorted(self.favorite_catalog.items()):
            variable = tk.BooleanVar(master=self.root, value=key in selected)
            self.favorite_vars[key] = variable
            menu.add_checkbutton(label=name, variable=variable, command=self._save_favorites)

        self.banner_enabled = tk.BooleanVar(master=self.root, value=preferences.get("__favorite_banner__", False))
        tk.Checkbutton(controls, text="Banner" if LANG == "es" else "Signature banner",
                       variable=self.banner_enabled, command=self._save_favorites, bg=BG, fg=TEXT,
                       activebackground=BG, activeforeground=TEXT, selectcolor=PANEL,
                       font=f_alt(9)).pack(side="left", padx=6)
        tk.Button(controls, text="Limpiar filtros" if LANG == "es" else "Clear filters",
                  command=self._clear_favorite_filters, bg=PANEL, fg=ACCENT,
                  activebackground=PANEL_2, activeforeground=ACCENT, font=f_ui(9, "bold"),
                  relief="solid", bd=1, padx=6, pady=2).pack(side="left")
        self.popup_position = preferences.get("__popup_position__")
        position_controls = tk.Frame(parent, bg=BG)
        position_controls.pack(fill="x", padx=8, pady=(4, 0))
        position_button = tk.Menubutton(
            position_controls, text="Posición del aviso ▾" if LANG == "es" else "Popup position ▾",
            bg=PANEL, fg=ACCENT, activebackground=PANEL_2, activeforeground=ACCENT,
            font=f_ui(9, "bold"), relief="solid", bd=1, padx=6, pady=2)
        position_menu = tk.Menu(position_button, tearoff=False, bg=PANEL, fg=TEXT,
                                activebackground=PANEL_2, activeforeground=ACCENT, font=f_alt(10))
        position_menu.add_command(label="Elegir en pantalla…" if LANG == "es" else "Choose on screen…",
                                  command=self._select_popup_position)
        position_menu.add_command(label="Automática" if LANG == "es" else "Automatic",
                                  command=lambda: self._save_popup_position(None))
        position_menu.add_command(label="Probar aviso" if LANG == "es" else "Test popup",
                                  command=lambda: self._show_detection_popup("11655", []))
        position_button.configure(menu=position_menu)
        position_button.pack(side="left")
        self.favorite_banner_window = None
        self.alert_banner = tk.Label(parent, bg=PANEL, fg=GREEN, justify="left", anchor="w", wraplength=365)
        self.alert_banner.pack(fill="x", padx=8)
        self.alert_timer = None
        self.favorite_popup = None
        self.alert_pulse_timer = None
        self._render_favorite_banner()

    def _selected_favorites(self):
        return [key for key, variable in self.favorite_vars.items() if variable.get()]

    def _save_favorites(self):
        preferences = load_prefs()
        preferences["__favorite_minerals__"] = self._selected_favorites()
        preferences["__favorite_banner__"] = self.banner_enabled.get()
        save_prefs(preferences)
        self._render_favorite_banner()
        self._render_results()

    def _clear_favorite_filters(self):
        for variable in self.favorite_vars.values():
            variable.set(False)
        self._clear_favorite_alert()
        self._save_favorites()

    def _hide_favorite_banner(self):
        self.banner_enabled.set(False)
        self._save_favorites()

    def _build_favorite_banner_window(self):
        window = tk.Toplevel(self.root)
        window.withdraw()
        window.title("Firmas de radar" if LANG == "es" else "Radar signatures")
        window.configure(bg=PANEL)
        window.attributes("-topmost", True)
        window.protocol("WM_DELETE_WINDOW", self._hide_favorite_banner)
        window.geometry(fit_geometry(self.root, "460x320+55+55"))
        scrollbar = ttk.Scrollbar(window, orient="vertical")
        scrollbar.pack(side="right", fill="y")
        self.favorite_banner = tk.Text(window, bg=PANEL, fg=GOLD, wrap="word",
                                       font=f_mono(10), relief="flat", borderwidth=0,
                                       highlightthickness=0, padx=10, pady=8,
                                       state="disabled", yscrollcommand=scrollbar.set)
        self.favorite_banner.tag_configure("mineral", foreground=ACCENT, font=f_ui(10, "bold"))
        scrollbar.configure(command=self.favorite_banner.yview)
        self.favorite_banner.pack(side="left", fill="both", expand=True)
        self.favorite_banner_window = window

    def _render_favorite_banner(self):
        selected = self._selected_favorites()
        if not (selected and self.banner_enabled.get()):
            if self.favorite_banner_window is not None:
                self.favorite_banner_window.withdraw()
            return

        values_by_signature = {}
        for value, matches in self.lookup.items():
            for match in matches:
                values_by_signature.setdefault(match["signature"], set()).add(int(value))

        if self.favorite_banner_window is None:
            self._build_favorite_banner_window()
        self.favorite_banner.configure(state="normal")
        self.favorite_banner.delete("1.0", "end")
        for key in selected:
            name, signatures = self.favorite_catalog[key]
            values = set().union(*(values_by_signature[signature] for signature in signatures))
            numbers = ", ".join(map(str, sorted(values)[:FAVORITE_SIGNATURE_LIMIT]))
            self.favorite_banner.insert("end", name + "\n", "mineral")
            self.favorite_banner.insert("end", numbers + "\n\n")
        self.favorite_banner.configure(state="disabled")
        self.favorite_banner.yview_moveto(0)
        if self.favorite_banner_window.state() == "withdrawn":
            self.favorite_banner_window.deiconify()

    def _select_popup_position(self):
        if self.selecting_radar_area:
            return
        self.selecting_radar_area = True
        self._clear_favorite_alert()
        self.root.withdraw()
        try:
            selector = RegionSelector(self.root, pick_point=True)
            if selector.result is not None:
                self._save_popup_position(selector.result)
        except (OSError, tk.TclError, mss.exception.ScreenShotError) as error:
            messagebox.showerror("Posición del aviso" if LANG == "es" else "Popup position", str(error))
        finally:
            self.selecting_radar_area = False
            self._show_overlay()

    def _save_popup_position(self, position):
        preferences = load_prefs()
        preferences["__popup_position__"] = position
        save_prefs(preferences)
        self.popup_position = position
        if self.favorite_popup is not None:
            self._position_detection_popup(self.favorite_popup)

    def _position_detection_popup(self, popup):
        x, y = detection_popup_position(display_monitors(self.root), self.region,
                                        popup.winfo_reqwidth(), popup.winfo_reqheight(),
                                        self.popup_position)
        popup.geometry(f"+{x}+{y}")

    def _show_detection_popup(self, value, matches):
        favorites = set(self._selected_favorites())
        signatures = {match["signature"] for match in matches}
        hits = [self.favorite_catalog[key][0] for key in sorted(favorites)
                if self.favorite_catalog[key][1] & signatures]
        self._clear_favorite_alert()
        if hits:
            title = "Posibles favoritos" if LANG == "es" else "Possible favorites"
            self.alert_banner.configure(text=f"{title} · {', '.join(hits)} ({value})")

        popup = tk.Toplevel(self.root)
        self.favorite_popup = popup
        popup.withdraw()
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)
        frame = tk.Frame(popup, bg=PANEL, highlightthickness=1,
                         highlightbackground=GREEN if hits else ACCENT)
        frame.pack(fill="both", expand=True)
        signature = "Firma" if LANG == "es" else "Signature"
        labels = [tk.Label(frame, text=f"{signature.upper()}  {value}", fg=ACCENT,
                           font=f_mono(16, "bold"), anchor="w")]
        for row in matches[:3]:
            color = GREEN if mineral_name_key(row["nom"]) in favorites else TEXT
            labels.append(tk.Label(frame, text=f"{row['mult']} × {row['nom']}", fg=color,
                                   font=f_alt(10, "bold"), anchor="w", wraplength=320, justify="left"))
        if hits:
            labels.append(tk.Label(frame, text=f"{title} · {', '.join(hits)}", fg=GREEN,
                                   font=f_alt(9), anchor="w", wraplength=320, justify="left"))
        for label in labels:
            label.configure(bg=PANEL)
            label.pack(fill="x", padx=12, pady=3)

        popup.update_idletasks()
        self._position_detection_popup(popup)
        popup.deiconify()
        popup.lift()
        self.alert_timer = self.root.after(4000, self._clear_favorite_alert)
        if hits:
            self._pulse_detection_popup(frame, labels, True)

    def _pulse_detection_popup(self, frame, labels, bright):
        background = "#174b38" if bright else PANEL
        frame.configure(bg=background)
        for label in labels:
            label.configure(bg=background)
        self.alert_pulse_timer = self.root.after(650, self._pulse_detection_popup, frame, labels, not bright)

    def _clear_favorite_alert(self):
        for timer in (self.alert_timer, self.alert_pulse_timer):
            if timer is not None:
                self.root.after_cancel(timer)
        self.alert_timer = self.alert_pulse_timer = None
        if self.favorite_popup is not None:
            self.favorite_popup.destroy()
        self.favorite_popup = None
        self.alert_banner.configure(text="")

    def _start_drag(self, event):
        self.dragging_overlay = True
        self._drag_x = event.x_root - self.root.winfo_rootx()
        self._drag_y = event.y_root - self.root.winfo_rooty()

    def _do_drag(self, event):
        self.root.geometry(f"+{event.x_root - self._drag_x}+{event.y_root - self._drag_y}")

    def _end_drag(self, event):
        self.dragging_overlay = False
        self.root.update_idletasks()
        self._ensure_overlay_height()

    def _start_resize(self, event):
        self._resize_start_x = event.x_root; self._resize_start_y = event.y_root
        self._resize_start_w = self.root.winfo_width(); self._resize_start_h = self.root.winfo_height()

    def _do_resize(self, event):
        dx = event.x_root - self._resize_start_x; dy = event.y_root - self._resize_start_y
        new_w = self._resize_start_w + dx
        new_h = self._resize_start_h + dy
        self.root.geometry(fit_geometry(self.root, f"{max(1, new_w)}x{max(1, new_h)}+{self.root.winfo_x()}+{self.root.winfo_y()}"))

    def apply_mode_selection(self):
        modes = {k for k,v in self.mode_vars.items() if v.get()}
        if not modes:
            modes = set(DEFAULT_MODES); self.mode_vars[next(iter(modes))].set(True)
        self.active_modes = modes; save_selected_modes(modes); self.reset_detection()

    def apply_manual(self):
        text = self.manual_var.get().strip()
        if not text or text == T("manual_entry_hint"):
            self.info_label.config(text=T("invalid_manual"), fg=RED)
            return

        if text.isdigit():
            value = int(text)
            matches = find_matches(value, self.lookup, self.active_modes)
            if not matches:
                self.info_label.config(text=T("manual_not_match"), fg=RED)
                return
            self._accept_detection(str(value), matches)
            self.manual_var.set("")
            return

        matches = self._find_manual_material_matches(text)
        if not matches:
            self.info_label.config(text=T("manual_not_match"), fg=RED)
            return

        material_name = matches[0].get("nom") or text.strip()
        self._accept_manual_material(material_name, matches)
        self.manual_var.set("")


    def _find_manual_material_matches(self, text):
        query = " ".join(str(text).strip().lower().split())
        if not query:
            return []

        exact = []
        partial = []
        for item in self.mapping.values():
            if item.get("subrol") != "material":
                continue
            name = str(item.get("nom", "")).strip()
            normalized_name = " ".join(name.lower().split())
            if normalized_name == query:
                exact.append(item)
            elif query in normalized_name:
                partial.append(item)

        candidates = exact or partial
        filtered = [item for item in candidates if item.get("subrol") in self.active_modes]

        unique = []
        seen = set()
        for item in filtered:
            key = (item.get("signature"), str(item.get("nom", "")).lower())
            if key in seen:
                continue
            seen.add(key)
            unique.append(item)
        return unique

    def _accept_manual_material(self, material_name, matches):
        self.confirmed_value = material_name
        self.last_seen_time = time.time()
        self.val_label.config(text=material_name, fg=GREEN)
        active_text = ", ".join(mode_label(m) for m in sorted(self.active_modes))
        self.info_label.config(text=f"{T('active_modes')} {active_text}", fg=MUTED)

        for w in self.result_frame.winfo_children():
            w.destroy()

        if not self.market_enabled:
            self.market_status.config(text=T("market_disabled"), fg=MUTED)
            self.market_error.config(text="")
            return

        self.market_request_id += 1
        current_id = self.market_request_id
        self.market_client.set_token(load_uex_token())
        self.current_market_kind = "manual_material"
        self.current_market_material = material_name
        self.market_status.config(text=f"{T('consulting_market')} {material_name}", fg=MUTED)
        self.market_error.config(text="")
        threading.Thread(target=self._fetch_market_data, args=(material_name, current_id), daemon=True).start()

    def reset_detection(self):
        self._clear_favorite_alert()
        self.confirmed_value = None; self.history = []; self.last_seen_time = 0; self.recent_detections = []; self.current_market_material = None; self.market_request_id += 1
        self.val_label.config(text="—", fg=ACCENT); self.info_label.config(text=T("scanning"), fg=MUTED)
        self.market_status.config(text=T("market_disabled") if not self.market_enabled else T("no_material_selected"), fg=MUTED)
        self.market_error.config(text="")
        for w in self.result_frame.winfo_children(): w.destroy()
        for w in self.market_cards.winfo_children(): w.destroy()
        self._ui_after(10, self._ensure_overlay_height)

    def close(self):
        if self.root is None:
            return
        self.running = False
        try: self.hotkeys.stop()
        except Exception: pass
        try: save_overlay_geometry(self.root.geometry())
        except Exception: pass
        destroy_application_window(self.root)
        self.root = None

    def back_to_menu(self):
        self.close()
        Menu()

    def _cleanup_old_detections(self):
        try:
            if not self.running or self.root is None or int(self.root.winfo_exists()) != 1: return
        except Exception: return
        now = time.time()
        if self.recent_detections and (now - self.recent_detections[-1]["ts"] > self.history_duration):
            self.recent_detections = []; self.confirmed_value = None
            self.val_label.config(text="—", fg=ACCENT)
            self.info_label.config(text=T("no_new_detection_30s"), fg=MUTED)
            for w in self.result_frame.winfo_children(): w.destroy()
            self._ui_after(10, self._ensure_overlay_height)
        self._ui_after(1000, self._cleanup_old_detections)

    def _render_mineral_names(self, parent, names, background, normal_color):
        favorites = set(self._selected_favorites())
        for index, name in enumerate(names):
            text = name + (", " if index < len(names) - 1 else "")
            color = GREEN if mineral_name_key(name) in favorites else normal_color
            tk.Label(parent, text=text, bg=background, fg=color, font=f_alt(8),
                     anchor="w", padx=0).pack(side="left")

    def _render_asteroid_contents(self, parent, asteroid_name, row_bg):
        info = ASTEROID_CONTENTS.get(asteroid_name)
        if not info: return
        line1 = tk.Frame(parent, bg=row_bg); line1.pack(fill="x", padx=8, pady=(0,2))
        tk.Label(line1, text=T("contains"), bg=row_bg, fg=MUTED, font=f_alt(8, "bold"), anchor="w", width=14).pack(side="left")
        self._render_mineral_names(line1, info["common"], row_bg, TEXT)
        line2 = tk.Frame(parent, bg=row_bg); line2.pack(fill="x", padx=8, pady=(0,4))
        tk.Label(line2, text=T("rare"), bg=row_bg, fg=MUTED, font=f_alt(8, "bold"), anchor="w", width=14).pack(side="left")
        self._render_mineral_names(line2, info["rare"], row_bg, GOLD)

    def _render_possible_materials(self, parent, match, row_bg):
        mats = None
        subrol = match.get("subrol"); sig = str(match.get("signature",""))
        if subrol == "hand": mats = MANUAL_CONTENTS.get(sig)
        if not mats: return
        line = tk.Frame(parent, bg=row_bg); line.pack(fill="x", padx=8, pady=(0,4))
        tk.Label(line, text=T("possible_materials"), bg=row_bg, fg=MUTED, font=f_alt(8, "bold"), anchor="w", width=18).pack(side="left")
        self._render_mineral_names(line, mats, row_bg, TEXT)

    def _reload_market_from_history(self, matches):
        if not self.market_enabled:
            self.market_status.config(text=T("market_disabled"), fg=MUTED); return
        primary = matches[0] if matches else None
        if not primary: return
        self.market_request_id += 1; current_id = self.market_request_id
        self.market_client.set_token(load_uex_token())
        if primary.get("subrol") == "material":
            material_name = primary.get("nom")
            if not material_name: return
            self.current_market_kind = "material"; self.current_market_material = material_name
            self.market_status.config(text=f"{T('loading_market')} {material_name}", fg=MUTED); self.market_error.config(text="")
            threading.Thread(target=self._fetch_market_data, args=(material_name, current_id), daemon=True).start()
        elif primary.get("subrol") == "hand":
            self.current_market_kind = "surface"; self.current_market_material = None
            self.market_status.config(text=T("surface_mining_prices"), fg=MUTED); self.market_error.config(text="")
            threading.Thread(target=self._fetch_market_data, args=("surface", current_id), daemon=True).start()
        elif primary.get("subrol") == "salvage":
            self.current_market_kind = "salvage"; self.current_market_material = None
            self.market_status.config(text=T("salvage_prices"), fg=MUTED); self.market_error.config(text="")
            threading.Thread(target=self._fetch_market_data, args=("salvage", current_id), daemon=True).start()
        else:
            self.market_status.config(text=T("click_history_hint"), fg=MUTED)

    def _render_results(self):
        for w in self.result_frame.winfo_children(): w.destroy()
        if not self.recent_detections: return
        favorites = set(self._selected_favorites())
        show = list(reversed(self.recent_detections[-3:])); fades = [TEXT, "#bdd0dd", "#8ca2b4"]
        for idx, det in enumerate(show):
            row_bg = PANEL if idx == 0 else PANEL_2; fg = fades[min(idx, len(fades)-1)]
            card = tk.Frame(self.result_frame, bg=row_bg, bd=1, relief="flat", highlightthickness=1, highlightbackground=ACCENT if idx == 0 else BORDER); card.pack(fill="x", pady=3)
            header = tk.Frame(card, bg=row_bg, cursor="hand2"); header.pack(fill="x", padx=8, pady=(6,2))
            tk.Label(header, text=det["value"], bg=row_bg, fg=ACCENT if idx == 0 else fg, font=f_mono(16 if idx == 0 else 13, "bold"), cursor="hand2").pack(side="left")
            age = int(time.time() - det["ts"]); tk.Label(header, text=f"hace {age}s", bg=row_bg, fg=MUTED, font=f_alt(8), cursor="hand2").pack(side="right")
            header.bind("<Button-1>", lambda e, matches=det["matches"]: self._reload_market_from_history(matches))
            for m in det["matches"][:3]:
                line = tk.Frame(card, bg=row_bg, cursor="hand2"); line.pack(fill="x", padx=8, pady=(0,3))
                tk.Label(line, text=f"→ {m['mult']} × {m['nom']}  (sig. {m['signature']})", bg=row_bg, fg=GREEN if mineral_name_key(m["nom"]) in favorites else fg, font=f_alt(9, "bold" if idx == 0 else "normal"), anchor="w", cursor="hand2").pack(side="left", fill="x", expand=True)
                line.bind("<Button-1>", lambda e, matches=det["matches"]: self._reload_market_from_history(matches))
                s = stars(m["rarete"])
                if s:
                    full, empty = s
                    if full: tk.Label(line, text=STAR_FULL * full, bg=row_bg, fg=GOLD, font=f_alt(8)).pack(side="right")
                    if empty: tk.Label(line, text=STAR_EMPTY * empty, bg=row_bg, fg=STAR_EMPTY_COLOR, font=f_alt(8)).pack(side="right")
                if m.get("subrol") == "asteroid":
                    self._render_asteroid_contents(card, m.get("nom",""), row_bg)
                elif m.get("subrol") == "hand":
                    self._render_possible_materials(card, m, row_bg)
        self._ui_after(10, self._ensure_overlay_height)

    def _create_market_card(self, parent, title, block, color):
        card = tk.Frame(parent, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        header = tk.Frame(card, bg=PANEL_2); header.pack(fill="x")
        tk.Label(header, text=title, bg=PANEL_2, fg=color, font=f_ui(10, "bold")).pack(side="left", padx=8, pady=6)
        systems = block.get("systems", []); updated_at = block.get("updated_at"); cached = block.get("cached", False); stale = block.get("stale", False)
        if updated_at:
            age_label = T("old_cache") if stale else (T("cache") if cached else T("live"))
            age_str = time.strftime("%H:%M", time.localtime(updated_at))
            tk.Label(header, text=f"{age_label} {age_str}", bg=PANEL_2, fg=MUTED, font=f_alt(8)).pack(side="right", padx=8)
        if not systems:
            tk.Label(card, text=T("no_data"), bg=PANEL, fg=MUTED, font=f_alt(9), anchor="w").pack(fill="x", padx=8, pady=6)
        else:
            for sys_row in systems:
                row = tk.Frame(card, bg=PANEL); row.pack(fill="x", padx=8, pady=2)
                sys_name = sys_row.get("system_name","—"); price = sys_row.get("price_sell",0); terminal = sys_row.get("terminal_name","") or "—"
                tk.Label(row, text=sys_name, bg=PANEL, fg=TEXT, font=f_alt(9,"bold"), width=10, anchor="w").pack(side="left")
                tk.Label(row, text=format_price(price), bg=PANEL, fg=color, font=f_mono(10,"bold"), width=10, anchor="e").pack(side="left", padx=(0,6))
                tk.Label(row, text=terminal[:26], bg=PANEL, fg=MUTED, font=f_alt(8), anchor="w").pack(side="left", fill="x", expand=True)
        return card

    def _render_market_panel(self, summary, request_id):
        if request_id != self.market_request_id: return
        for w in self.market_cards.winfo_children(): w.destroy()
        if not summary:
            self.market_status.config(text=T("no_data"), fg=MUTED); self.market_error.config(text=""); self._ui_after(10, self._ensure_overlay_height); return
        title_name = summary.get("commodity_name",""); cached = summary.get("cached",False); stale = summary.get("stale",False)
        cache_tag = T("old_cache") if stale else (T("cache") if cached else T("live"))
        self.market_status.config(text=f"{title_name} | {cache_tag}", fg=MUTED)
        err_text = summary.get("error") or ""; systems = summary.get("systems",[])
        if not systems:
            err_text = (err_text + " | " if err_text else "") + "Sin precios devueltos por UEX para este material"
        self.market_error.config(text=err_text)
        block = {"systems":systems,"updated_at":summary.get("updated_at"),"cached":cached,"stale":stale}
        card = self._create_market_card(self.market_cards, f"{T('refined')} — {title_name}", block, REFINED_COLOR)
        card.pack(fill="x", expand=True)
        self._ui_after(10, self._ensure_overlay_height)


    def _render_manual_material_market_panel(self, summary, request_id):
        if request_id != self.market_request_id:
            return
        for w in self.market_cards.winfo_children():
            w.destroy()
        if not summary:
            self.market_status.config(text=T("no_data"), fg=MUTED)
            self.market_error.config(text="")
            self._ui_after(10, self._ensure_overlay_height)
            return

        title_name = summary.get("commodity_name", "")
        cached = summary.get("cached", False)
        stale = summary.get("stale", False)
        cache_tag = T("old_cache") if stale else (T("cache") if cached else T("live"))
        self.market_status.config(text=f"{title_name} | {cache_tag}", fg=MUTED)

        systems = summary.get("systems", [])
        err_text = summary.get("error") or ""
        if not systems:
            err_text = (err_text + " | " if err_text else "") + "Sin precios devueltos por UEX para este material"
        self.market_error.config(text=err_text)

        container = tk.Frame(self.market_cards, bg=BG)
        container.pack(fill="both", expand=True)

        title_card = tk.Frame(container, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        title_card.pack(fill="x", pady=(0, 6))
        title_header = tk.Frame(title_card, bg=PANEL_2)
        title_header.pack(fill="x")
        tk.Label(
            title_header,
            text=f"{T('refined')} — {title_name}",
            bg=PANEL_2,
            fg=REFINED_COLOR,
            font=f_ui(10, "bold"),
        ).pack(side="left", padx=8, pady=6)
        tk.Label(
            title_header,
            text="TOP 3 / sistema",
            bg=PANEL_2,
            fg=MUTED,
            font=f_alt(8, "bold"),
        ).pack(side="right", padx=8, pady=6)

        if not systems:
            tk.Label(title_card, text=T("no_data"), bg=PANEL, fg=MUTED, font=f_alt(9), anchor="w").pack(fill="x", padx=8, pady=8)
            self._ui_after(10, self._ensure_overlay_height)
            return

        for system_block in systems:
            system_name = system_block.get("system_name", "—")
            terminals = system_block.get("terminals", [])
            best_price = terminals[0].get("price_sell", 0) if terminals else 0

            system_card = tk.Frame(container, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
            system_card.pack(fill="x", pady=(0, 6))

            sys_header = tk.Frame(system_card, bg=PANEL_2)
            sys_header.pack(fill="x")
            tk.Label(
                sys_header,
                text=system_name,
                bg=PANEL_2,
                fg=TEXT,
                font=f_alt(9, "bold"),
                anchor="w",
            ).pack(side="left", padx=8, pady=6)
            tk.Label(
                sys_header,
                text=f"Mejor: {format_price(best_price)}",
                bg=PANEL_2,
                fg=REFINED_COLOR,
                font=f_mono(9, "bold"),
                anchor="e",
            ).pack(side="right", padx=8, pady=6)

            for idx, terminal_row in enumerate(terminals[:3], start=1):
                row_bg = PANEL if idx % 2 else PANEL_2
                row = tk.Frame(system_card, bg=row_bg)
                row.pack(fill="x", padx=8, pady=1)

                terminal_name = terminal_row.get("terminal_name", "—")
                price = terminal_row.get("price_sell", 0)

                rank_box = tk.Label(
                    row,
                    text=f"#{idx}",
                    bg=row_bg,
                    fg=ACCENT if idx == 1 else MUTED,
                    font=f_alt(8, "bold"),
                    width=4,
                    anchor="w",
                )
                rank_box.pack(side="left")

                tk.Label(
                    row,
                    text=terminal_name[:40],
                    bg=row_bg,
                    fg=TEXT if idx == 1 else MUTED,
                    font=f_alt(8, "bold" if idx == 1 else "normal"),
                    anchor="w",
                ).pack(side="left", fill="x", expand=True)

                tk.Label(
                    row,
                    text=format_price(price),
                    bg=row_bg,
                    fg=REFINED_COLOR,
                    font=f_mono(9, "bold"),
                    width=10,
                    anchor="e",
                ).pack(side="right")

        self._ui_after(10, self._ensure_overlay_height)

    def _render_surface_market_panel(self, summary, request_id):
        if request_id != self.market_request_id: return
        for w in self.market_cards.winfo_children(): w.destroy()
        self.market_status.config(text=f"{T('surface_mining_prices')} | {T('sell_prices')}", fg=MUTED)
        self.market_error.config(text=summary.get("error") or "")
        card = tk.Frame(self.market_cards, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        card.pack(fill="both", expand=True)
        header = tk.Frame(card, bg=PANEL_2); header.pack(fill="x")
        tk.Label(header, text=T("surface_mining_prices"), bg=PANEL_2, fg=REFINED_COLOR, font=f_ui(10,"bold")).pack(side="left", padx=8, pady=6)
        for item in summary.get("items",[]):
            row = tk.Frame(card, bg=PANEL); row.pack(fill="x", padx=8, pady=2)
            systems = item.get("systems",[]); best = systems[0] if systems else None
            label = item.get("commodity_name") or item.get("detected_name")
            tk.Label(row, text=label[:18], bg=PANEL, fg=TEXT, font=f_alt(9,"bold"), width=18, anchor="w").pack(side="left")
            if best:
                price = best.get("price_sell",0); system = best.get("system_name","—"); terminal = best.get("terminal_name","") or "—"
                tk.Label(row, text=format_price(price), bg=PANEL, fg=REFINED_COLOR, font=f_mono(10,"bold"), width=10, anchor="e").pack(side="left", padx=(0,6))
                tk.Label(row, text=f"{system} · {terminal[:20]}", bg=PANEL, fg=MUTED, font=f_alt(8), anchor="w").pack(side="left", fill="x", expand=True)
            else:
                tk.Label(row, text="—", bg=PANEL, fg=MUTED, font=f_mono(10,"bold"), width=12, anchor="e").pack(side="left", padx=(0,6))
                tk.Label(row, text=T("no_data"), bg=PANEL, fg=MUTED, font=f_alt(8), anchor="w").pack(side="left", fill="x", expand=True)
        self._ui_after(10, self._ensure_overlay_height)

    def _render_salvage_market_panel(self, summary, request_id):
        if request_id != self.market_request_id: return
        for w in self.market_cards.winfo_children(): w.destroy()
        self.market_status.config(text=f"{T('salvage_prices')} | {T('sell_prices')}", fg=MUTED)
        self.market_error.config(text=summary.get("error") or "")
        container = tk.Frame(self.market_cards, bg=BG); container.pack(fill="both", expand=True)

        def add_card(title, items, color):
            card = tk.Frame(container, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
            card.pack(fill="x", expand=True, pady=4)
            header = tk.Frame(card, bg=PANEL_2); header.pack(fill="x")
            tk.Label(header, text=title, bg=PANEL_2, fg=color, font=f_ui(10,"bold")).pack(side="left", padx=8, pady=6)
            for item in items:
                row = tk.Frame(card, bg=PANEL); row.pack(fill="x", padx=8, pady=2)
                systems = item.get("systems",[]); best = systems[0] if systems else None
                label = item.get("commodity_name") or item.get("detected_name")
                tk.Label(row, text=label[:24], bg=PANEL, fg=TEXT, font=f_alt(9,"bold"), width=24, anchor="w").pack(side="left")
                if best:
                    price = best.get("price_sell",0); system = best.get("system_name","—"); terminal = best.get("terminal_name","") or "—"
                    tk.Label(row, text=format_price(price), bg=PANEL, fg=color, font=f_mono(10,"bold"), width=10, anchor="e").pack(side="left", padx=(0,6))
                    tk.Label(row, text=f"{system} · {terminal[:20]}", bg=PANEL, fg=MUTED, font=f_alt(8), anchor="w").pack(side="left", fill="x", expand=True)
                else:
                    tk.Label(row, text="—", bg=PANEL, fg=MUTED, font=f_mono(10,"bold"), width=12, anchor="e").pack(side="left", padx=(0,6))
                    tk.Label(row, text=T("no_data"), bg=PANEL, fg=MUTED, font=f_alt(8), anchor="w").pack(side="left", fill="x", expand=True)

        add_card("Construction Materials · RAW", summary.get("raw_items",[]), GOLD)
        add_card("Refinado / Venta", summary.get("refined_items",[]), REFINED_COLOR)
        self._ui_after(10, self._ensure_overlay_height)

    def _fetch_market_data(self, material_name, request_id):
        try:
            if self.current_market_kind == "surface":
                summary = self.market_client.get_multi_market_lines(SURFACE_MINING_MATERIALS, price_type="refined")
                self._ui_call(lambda s=summary, rid=request_id: self._render_surface_market_panel(s, rid))
            elif self.current_market_kind == "salvage":
                raw_summary = self.market_client.get_multi_market_lines(["Construction Materials"], price_type="raw")
                refined_summary = self.market_client.get_multi_market_lines(["Construction Materials","Recycled Material Composite"], price_type="refined")
                summary = {
                    "raw_items": raw_summary.get("items",[]),
                    "refined_items": refined_summary.get("items",[]),
                    "error": " | ".join([x for x in [raw_summary.get("error"), refined_summary.get("error")] if x]) or None,
                }
                self._ui_call(lambda s=summary, rid=request_id: self._render_salvage_market_panel(s, rid))
            elif self.current_market_kind == "manual_material":
                summary = self.market_client.get_top_terminals_by_system(material_name, price_type="refined", top_n=3)
                self._ui_call(lambda s=summary, rid=request_id: self._render_manual_material_market_panel(s, rid))
            else:
                summary = self.market_client.get_best_system_lines(material_name, price_type="refined")
                self._ui_call(lambda s=summary, rid=request_id: self._render_market_panel(s, rid))
        except Exception as e:
            err = str(e)
            self._ui_call(lambda err=err: _safe_widget_call(self.market_error, lambda: self.market_error.config(text=f"UEX: {err}")))

    def _accept_detection(self, value_str, matches, live=False):
        new_detection = value_str != self.confirmed_value
        self.confirmed_value = value_str; self.last_seen_time = time.time()
        accent_live = "#00ffc3" if int(value_str) % 2 == 0 else "#00bfa5"
        self.val_label.config(text=value_str, fg=accent_live)
        active_text = ", ".join(mode_label(m) for m in sorted(self.active_modes))
        self.info_label.config(text=f"{T('active_modes')} {active_text}", fg=MUTED)
        item = {"ts":time.time(),"value":value_str,"matches":matches}
        if self.recent_detections and self.recent_detections[-1]["value"] == value_str: self.recent_detections[-1] = item
        else: self.recent_detections.append(item)
        self.recent_detections = self.recent_detections[-3:]; self._render_results()
        if live and new_detection:
            self._show_detection_popup(value_str, matches)

        if not self.market_enabled or not matches: return
        primary = matches[0]
        self.market_request_id += 1; current_id = self.market_request_id
        self.market_client.set_token(load_uex_token())

        if primary.get("subrol") == "hand":
            self.current_market_kind = "surface"; self.current_market_material = None
            self.market_status.config(text=T("surface_mining_prices"), fg=MUTED); self.market_error.config(text="")
            threading.Thread(target=self._fetch_market_data, args=("surface", current_id), daemon=True).start()
        elif primary.get("subrol") == "salvage":
            self.current_market_kind = "salvage"; self.current_market_material = None
            self.market_status.config(text=T("salvage_prices"), fg=MUTED); self.market_error.config(text="")
            threading.Thread(target=self._fetch_market_data, args=("salvage", current_id), daemon=True).start()
        elif primary.get("subrol") == "material":
            material_name = primary.get("nom")
            if material_name:
                self.current_market_kind = "material"; self.current_market_material = material_name
                self.market_status.config(text=f"{T('consulting_market')} {material_name}", fg=MUTED); self.market_error.config(text="")
                threading.Thread(target=self._fetch_market_data, args=(material_name, current_id), daemon=True).start()

    def _monitor_loop(self):
        previous_context = None
        previous_image = None
        previous_reading = None
        while self.running:
            try:
                if self.selecting_radar_area:
                    previous_image = None
                    time.sleep(INTERVAL)
                    continue
                region = self.region
                modes = self.active_modes
                context = (id(region), frozenset(modes), load_ocr_sensitivity())
                img = capture_region(region)
                if (context == previous_context and previous_image is not None
                        and np.array_equal(img, previous_image)):
                    raw = previous_reading
                else:
                    raw = read_number(img, self.lookup, modes)
                    previous_context, previous_image, previous_reading = context, img, raw
                if self.selecting_radar_area or region is not self.region or modes is not self.active_modes:
                    continue
                self.history.append(raw)
                if len(self.history) > HISTORY_SIZE: self.history.pop(0)
                valid = [v for v in self.history if v is not None]
                if not valid:
                    if self.confirmed_value and (time.time() - self.last_seen_time < HOLD_LAST_DETECTION):
                        time.sleep(INTERVAL); continue
                    time.sleep(INTERVAL); continue
                counts = {}
                for v in valid: counts[v] = counts.get(v,0) + 1
                candidate = max(counts, key=counts.get); best_count = counts[candidate]
                self.ocr_profile = get_ocr_profile()
                required_votes = int(self.ocr_profile.get("vote_threshold", 2))
                if best_count < required_votes: time.sleep(INTERVAL); continue
                matches = find_matches(int(candidate), self.lookup, self.active_modes)
                if not matches:
                    if self.confirmed_value and (time.time() - self.last_seen_time < HOLD_LAST_DETECTION):
                        time.sleep(INTERVAL); continue
                    self._ui_call(lambda c=candidate: _safe_widget_call(self.info_label, lambda: self.info_label.config(text=f"{T('invalid_fast_read')} {c}", fg=GOLD)))
                    time.sleep(INTERVAL); continue
                if candidate != self.confirmed_value:
                    self._ui_call(lambda c=candidate, m=matches, r=region: self._accept_detection(c, m, live=True) if r is self.region and not self.selecting_radar_area else None)
                else:
                    self.last_seen_time = time.time()
                time.sleep(INTERVAL)
            except Exception as e:
                err = str(e)
                _ocr_log(f"[monitor_loop] excepción:\n{traceback.format_exc()}")
                self._ui_call(lambda err=err: _safe_widget_call(self.info_label, lambda: self.info_label.config(text=f"{T('ocr_error')} {err}", fg=RED)))
                time.sleep(0.2)


if __name__ == "__main__":
    Menu()
