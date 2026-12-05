#!/usr/bin/env python3
import ctypes
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time

IS_WINDOWS = os.name == "nt"
if IS_WINDOWS:
    import msvcrt
    import platform
else:
    import select
    import termios
    import tty

VERSION = "v0.24.0"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
LIB_PATH = os.path.join(BASE_DIR, "libzentcore.so")
LOG_PATH = os.path.join(BASE_DIR, "zent.log")
DECOY_PID_FILE = "/tmp/zent_decoy.pid"
PACMAN_CONF_PATH = "/etc/pacman.conf"

BANNER_PATH = (
    os.path.join(ASSETS_DIR, "ascii-art.txt")
    if os.path.exists(os.path.join(ASSETS_DIR, "ascii-art.txt"))
    else os.path.join(BASE_DIR, "ascii-art.txt")
)

COLORS = {
    "green": "\033[1;32m",
    "red": "\033[1;31m",
    "mono": "\033[1;37m",
    "dim": "\033[0;37m",
    "yellow": "\033[1;33m",
    "inv": "\033[7m",
    "reset": "\033[0m"
}

BG_COLORS = {
    "default": "",
    "blue": "\033[44m",
    "red": "\033[41m",
    "green": "\033[42m",
}

ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def vis_len(s):
    return len(ANSI_RE.sub("", s))


def pad_vis(s, width):
    diff = width - vis_len(s)
    return s + (" " * max(0, diff))

def trunc_vis(s, max_w):
    out = []
    vis = 0
    i = 0
    while i < len(s):
        m = ANSI_RE.match(s, i)
        if m:
            out.append(m.group(0))
            i = m.end()
            continue
        if vis >= max_w:
            break
        out.append(s[i])
        vis += 1
        i += 1
    out.append(COLORS["reset"])
    return "".join(out)

def pad_vis(s, width):
    if vis_len(s) > width:
        s = trunc_vis(s, width)
    diff = width - vis_len(s)
    return s + (" " * max(0, diff))

def get_windows_info():
    if not IS_WINDOWS:
        return {"is_win": False, "build": 0, "is_win10": False, "is_win11": False, "is_system": False, "has_sudo": False}
    try:
        ver_str = platform.version()
        build = int(ver_str.split(".")[2])
    except Exception:
        build = 0
    whoami = ""
    try:
        whoami = subprocess.check_output(["whoami"], stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore").strip().lower()
    except Exception:
        pass
    has_sudo = bool(shutil.which("sudo"))
    return {
        "is_win": True,
        "build": build,
        "is_win10": 0 < build < 22000,
        "is_win11": build >= 22000,
        "is_system": "nt authority\\system" in whoami,
        "has_sudo": has_sudo,
    }


def _elevate_win11_native():
    python_exe = sys.executable
    script_path = os.path.abspath(sys.argv[0])
    try:
        status = subprocess.check_output(["sudo", "config"], stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore").lower()
        if "disabled" not in status:
            os.execvp("sudo", ["sudo", python_exe, script_path, "--win-elevated"])
    except Exception:
        pass


def _elevate_win10_system():
    task_name = "ZentEditorSystemElevate"
    python_exe = sys.executable
    script_path = os.path.abspath(sys.argv[0])
    cmd_run = f'"{python_exe}" "{script_path}" --win-elevated'
    subprocess.run(
        ["schtasks", "/create", "/tn", task_name, "/tr", cmd_run, "/sc", "once", "/st", "00:00", "/ru", "SYSTEM", "/f"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    subprocess.run(["schtasks", "/run", "/tn", task_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    subprocess.run(["schtasks", "/delete", "/tn", task_name, "/f"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ensure_admin():
    if IS_WINDOWS:
        os.system("")
        try:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            is_admin = False
        if not is_admin:
            print("[!] ZentEditor requires Administrator privileges. Requesting UAC...")
            params = " ".join([f'"{a}"' for a in sys.argv])
            ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
            sys.exit(0)

        if "--win-elevated" in sys.argv:
            return

        winfo = get_windows_info()
        if winfo["is_win11"] and winfo["has_sudo"]:
            print("[*] Windows 11 detected. Using native Windows 11 sudo...")
            _elevate_win11_native()
        elif winfo["is_win10"] and not winfo["is_system"]:
            # Если есть PsExec — запускаем интерактивно с окном (-i) от SYSTEM (-s)
            psexec = shutil.which("psexec") or shutil.which("psexec64")
            if psexec:
                print("[*] Windows 10 detected. Elevating interactively via PsExec...")
                os.execvp(psexec, [psexec, "-accepteula", "-i", "-s", sys.executable, os.path.abspath(sys.argv[0]), "--win-elevated"])
            # Без PsExec остаёмся в текущем окне Администратора, чтобы не терять консольный интерфейс
    else:
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            print("[!] ZentEditor requires root (run with sudo).")
            sys.exit(1)

TEXTS = {
    "RU": {
        "welcome": "Добро пожаловать в ZentEditor!",
        "note": "Примечание: делайте бэкапы. Используйте на свой страх и риск.",
        "menu_title": "ГЛАВНОЕ МЕНЮ",
        "m1": "Заменить спрайты (Загрузчик / ОС / Оба сразу)",
        "m2": "Установить живые видео-обои (Multi-DE авто)",
        "m3": "Настройка fastfetch (Арт / Подпись / ОС, Ядро и др.)",
        "m4": "Перезагрузка в загрузчик / Root-режим",
        "m5": "Своя опция (Bash / Python)",
        "m6": "Настройки (Options / config.json)",
        "m7": "Откатить изменения из .bak",
        "m8": "Пересканировать и проверить цельность файлов",
        "m9": "Network & Privacy Guard (Изоляция / Спуфер)",
        "m10": "[EXP] Логи отладки (zent.log / Монохромный HUD)",
        "m12": "Репозитории и пакеты Arch (pacman.conf / Удаление)",
        "m0": "Выход (Quit)",
        "enter_cont": "\nНажмите Enter, чтобы продолжить...",
        "efi_ask": "Путь к новому файлу спрайта (.png / .jpg / .qoi): ",
        "backup_ok": "[BACKUP] Создана резервная копия:",
        "patch_ok": "[OK] Ресурс успешно обновлён через libzentcore.so!",
        "patch_err": "[ОШИБКА] Не удалось применить патч (код:",
        "vid_ask": "Путь к исходному видеофайлу (.mp4 / .webm / .mkv): ",
        "vid_ok": "[OK] Видео перекодировано и применено на рабочий стол!",
        "logo_ask": "Путь к новому ASCII-файлу (.txt): ",
        "logo_ok": "[OK] ASCII-логотип обновлён ->",
        "fetch_ask": "Введите новое отображаемое значение: ",
        "fetch_ok": "[OK] Параметр fastfetch обновлён в:",
        "fetch_no": "[!] Конфигурации fastfetch не найдены.",
        "custom_lang": "Выберите язык выполнения (1 - Shell/Bash, 2 - Python): ",
        "custom_code": "Введите команду или код (введите END на новой строке для запуска):",
        "revert_ok": "[OK] Восстановлено из .bak:",
        "revert_no": "[!] Резервные копии .bak не найдены.",
        "set_title": "НАСТРОЙКИ (OPTIONS)",
        "s1": "Язык интерфейса (RU / EN / HU)",
        "s2": "Авто-бэкап (.bak) перед правкой",
        "s3": "Отображать ASCII-логотип справа",
        "s4": "Цветовая схема (green / red / mono)",
        "s5": "Изменить путь к furrboot.efi вручную",
        "s6": "Изменить папку живых обоев вручную",
        "s7": "Фраза-ответ для спуфера сети (Decoy)",
        "s8": "Тестовые функции (Verbose HUD)",
        "s9": "Принудительно включить функции FurrOS [UNSTABLE]",
        "s10": "Цвет фона в терминале (default / blue / red / green)",
        "s0": "Назад в меню",
        "sub_cancel": "Отмена",
        "sub_back": "Назад",
        "sub_spr_title": "ЦЕЛЬ ЗАМЕНЫ СПРАЙТОВ",
        "sub_spr_1": "Только загрузчик (FurrBoot EFI)",
        "sub_spr_2": "Только спрайты ОС (Автопоиск + Проверка)",
        "sub_spr_3": "ОБА варианта (Загрузчик + Спрайты ОС)",
        "spr_not_found": "Спрайты не найдены в стандартных папках.",
        "spr_deep_ask": "Запустить ПОЛНОЕ сканирование всей системы?",
        "spr_deep_run": "[*] Идёт полное сканирование и проверка сигнатур PNG/QOI...",
        "spr_found_cnt": "[OK] Проверено и найдено спрайтов:",
        "spr_efi_bad": "[!] В EFI-файле не найдены QOI-слоты FurrBoot (возможно, новый загрузчик).",
        "sub_ff_title": "НАСТРОЙКА FASTFETCH",
        "sub_ff_logo": "ASCII-логотип",
        "sub_ff_custom": "Подпись / свой текст (custom)",
        "sub_ff_os": "Название ОС (os)",
        "sub_ff_kernel": "Версия ядра (kernel)",
        "sub_ff_shell": "Оболочка (shell)",
        "sub_ff_term": "Терминал (terminal)",
        "sub_ff_de": "Рабочий стол (de)",
        "sub_ff_wm": "Оконный менеджер (wm)",
        "sub_ff_cpu": "Процессор (cpu)",
        "sub_ff_gpu": "Видеокарта (gpu)",
        "sub_ff_mem": "Память / RAM (memory)",
        "sub_ff_disk": "Диск (disk)",
        "sub_rb_title": "ПЕРЕЗАГРУЗКА / РЕЖИМ ВОССТАНОВЛЕНИЯ",
        "sub_rb_1": "Перезагрузка -> Меню UEFI / BIOS",
        "sub_rb_2": "Перезагрузка -> Обычная перезагрузка",
        "sub_rb_3": "Переключить -> Root Rescue Shell",
        "sub_net_title": "NETWORK & PRIVACY GUARD",
        "sub_net_1": "Аудит соединений и скриптов",
        "sub_net_2": "Режим скрытности (отключить пинги)",
        "sub_net_3": "ИЗОЛИРОВАТЬ СИСТЕМУ (Kill-Switch + Firewall)",
        "sub_net_4": "Запустить Decoy-спуфер (200 OK + свой ответ)",
        "sub_net_5": "Остановить Decoy-спуфер",
        "sub_net_6": "ВОССТАНОВИТЬ ОБЫЧНУЮ СЕТЬ",
        "sub_pkg_title": "МЕНЕДЖЕР РЕПОЗИТОРИЕВ И ПАКЕТОВ",
        "sub_pkg_1": "Редактировать репозитории (/etc/pacman.conf)",
        "sub_pkg_2": "Сторонние / AUR пакеты (pacman -Qm)",
        "sub_pkg_3": "Все установленные пакеты (pacman -Q)",
        "sub_pkg_4": "Вернуть брендинг чистого Arch Linux",
        "pkg_toggle_on": "Включить (убрать #)",
        "pkg_toggle_off": "Выключить (закомментировать #)",
        "pkg_rename": "Переименовать секцию",
        "pkg_delete": "УДАЛИТЬ секцию",
        "pkg_remove": "УДАЛИТЬ пакет (pacman -Rns)",
        "pkg_replace": "ЗАМЕНИТЬ / переименовать на пакет Arch",
        "pkg_info": "Информация о пакете (pacman -Qi)",
        "sub_log_title": "ЛОГИ ОТЛАДКИ",
        "sub_log_1": "Читать лог в терминале (zent.log)",
        "sub_log_2": "Запустить тихий HUD-оверлей (слева 50%)",
        "sub_log_3": "Остановить активный HUD-оверлей",
    },
    "EN": {
        "welcome": "Welcome to ZentEditor!",
        "note": "Note: Backup your stuff. Use at your own risk.",
        "menu_title": "MAIN MENU",
        "m1": "Replace sprites (Bootloader / OS / Both)",
        "m2": "Set live video wallpaper (Multi-DE auto)",
        "m3": "Customize fastfetch (Logo / Tagline / OS, Kernel, etc.)",
        "m4": "Reboot to Bootloader / Root shell",
        "m5": "Custom option (Bash / Python)",
        "m6": "Settings (Options / config.json)",
        "m7": "Restore from .bak backups",
        "m8": "Rescan & verify file integrity",
        "m9": "Network & Privacy Guard (Isolate / Decoy)",
        "m10": "[EXP] Debug logs (zent.log / Monochrome HUD)",
        "m12": "Arch Repos & Packages (pacman.conf / Remove)",
        "m0": "Exit (Quit)",
        "enter_cont": "\nPress Enter to continue...",
        "efi_ask": "Path to new sprite file (.png / .jpg / .qoi): ",
        "backup_ok": "[BACKUP] Backup created:",
        "patch_ok": "[OK] Asset patched via libzentcore.so!",
        "patch_err": "[ERROR] Patch failed (code:",
        "vid_ask": "Path to source video file (.mp4 / .webm / .mkv): ",
        "vid_ok": "[OK] Video transcoded and applied to desktop!",
        "logo_ask": "Path to new ASCII file (.txt): ",
        "logo_ok": "[OK] ASCII logo updated ->",
        "fetch_ask": "Enter new display value: ",
        "fetch_ok": "[OK] fastfetch field updated in:",
        "fetch_no": "[!] fastfetch configuration files not found.",
        "custom_lang": "Select runtime (1 - Shell/Bash, 2 - Python): ",
        "custom_code": "Enter command or script (type END on a new line to execute):",
        "revert_ok": "[OK] Restored from .bak:",
        "revert_no": "[!] No .bak backups found.",
        "set_title": "OPTIONS",
        "s1": "Interface language (RU / EN / HU)",
        "s2": "Auto-backup (.bak) before patching",
        "s3": "Show ASCII banner on right",
        "s4": "Color theme (green / red / mono)",
        "s5": "Set furrboot.efi path manually",
        "s6": "Set wallpaper directory manually",
        "s7": "Custom network decoy response",
        "s8": "Experimental features (Verbose HUD)",
        "s9": "Force FurrOS features [UNSTABLE]",
        "s10": "Terminal background color (default / blue / red / green)",
        "s0": "Back to menu",
        "sub_cancel": "Cancel",
        "sub_back": "Back",
        "sub_spr_title": "REPLACE SPRITES TARGET",
        "sub_spr_1": "Bootloader only (FurrBoot EFI)",
        "sub_spr_2": "OS UI sprites only (Auto-find + Verify)",
        "sub_spr_3": "BOTH (Bootloader + OS UI sprites)",
        "spr_not_found": "No sprites found in standard directories.",
        "spr_deep_ask": "Run FULL filesystem scan?",
        "spr_deep_run": "[*] Running full scan & verifying PNG/QOI signatures...",
        "spr_found_cnt": "[OK] Verified & found sprites:",
        "spr_efi_bad": "[!] No FurrBoot QOI slots found in EFI binary (possibly rewritten bootloader).",
        "sub_ff_title": "CUSTOMIZE FASTFETCH",
        "sub_ff_logo": "ASCII Logo",
        "sub_ff_custom": "Tagline / Custom text (custom)",
        "sub_ff_os": "OS Name (os)",
        "sub_ff_kernel": "Kernel Version (kernel)",
        "sub_ff_shell": "Shell Name (shell)",
        "sub_ff_term": "Terminal Name (terminal)",
        "sub_ff_de": "Desktop Environment (de)",
        "sub_ff_wm": "Window Manager (wm)",
        "sub_ff_cpu": "CPU Model (cpu)",
        "sub_ff_gpu": "GPU Model (gpu)",
        "sub_ff_mem": "Memory / RAM display (memory)",
        "sub_ff_disk": "Disk display (disk)",
        "sub_rb_title": "REBOOT / RESCUE MODE",
        "sub_rb_1": "Reboot -> UEFI / Bootloader menu",
        "sub_rb_2": "Reboot -> Normal reboot",
        "sub_rb_3": "Switch -> Root Rescue Shell",
        "sub_net_title": "NETWORK & PRIVACY GUARD",
        "sub_net_1": "Audit Connections & Scripts",
        "sub_net_2": "Enable Stealth Mode (Disable pings)",
        "sub_net_3": "ISOLATE SYSTEM (Kill-Switch + Firewall)",
        "sub_net_4": "Start Decoy Sinkhole (Spoof 200 OK)",
        "sub_net_5": "Stop Decoy Sinkhole",
        "sub_net_6": "RESTORE NORMAL NETWORKING",
        "sub_pkg_title": "REPOS & PACKAGES MANAGER",
        "sub_pkg_1": "Edit Repositories (/etc/pacman.conf)",
        "sub_pkg_2": "Foreign / Custom Packages (pacman -Qm)",
        "sub_pkg_3": "All Installed Packages (pacman -Q)",
        "sub_pkg_4": "Quick Convert Branding -> Vanilla Arch",
        "pkg_toggle_on": "Enable (uncomment)",
        "pkg_toggle_off": "Disable (comment #)",
        "pkg_rename": "Rename section",
        "pkg_delete": "DELETE section",
        "pkg_remove": "REMOVE package (pacman -Rns)",
        "pkg_replace": "REPLACE / rename with Arch package",
        "pkg_info": "Show package info (pacman -Qi)",
        "sub_log_title": "VERBOSE DEBUG LOGS",
        "sub_log_1": "Read verbose log in terminal (zent.log)",
        "sub_log_2": "Launch silent HUD overlay (Left 50%)",
        "sub_log_3": "Stop active HUD overlay",
    },

    "HU": {
        "welcome": "Üdvözli a ZentEditor!",
        "note": "Megjegyzés: Készítsen biztonsági mentést. Saját felelősségre.",
        "menu_title": "FŐMENÜ",
        "m1": "Sprite-ok cseréje (Rendszerbetöltő / OS / Mindkettő)",
        "m2": "Élő videó háttérkép beállítása (Multi-DE auto)",
        "m3": "fastfetch testreszabása (Logó / Felirat / OS, Kernel stb.)",
        "m4": "Újraindítás a rendszerbetöltőbe / Root mód",
        "m5": "Egyéni opció (Bash / Python)",
        "m6": "Beállítások (Options / config.json)",
        "m7": "Visszaállítás .bak mentésekből",
        "m8": "Fájlok épségének ellenőrzése",
        "m9": "Network & Privacy Guard (Izoláció / Decoy)",
        "m10": "[EXP] Hibakeresési naplók (zent.log / Monokróm HUD)",
        "m12": "Arch tárolók és csomagok (pacman.conf / Eltávolítás)",
        "m0": "Kilépés (Quit)",
        "enter_cont": "\nNyomjon Entert a folytatáshoz...",
        "efi_ask": "Új sprite fájl elérési útja (.png / .jpg / .qoi): ",
        "backup_ok": "[BACKUP] Biztonsági mentés létrehozva:",
        "patch_ok": "[OK] Erőforrás frissítve a libzentcore.so segítségével!",
        "patch_err": "[HIBA] A módosítás sikertelen (kód:",
        "vid_ask": "Forrásvideó elérési útja (.mp4 / .webm / .mkv): ",
        "vid_ok": "[OK] Videó átkódolva és beállítva háttérképként!",
        "logo_ask": "Új ASCII fájl elérési útja (.txt): ",
        "logo_ok": "[OK] ASCII logó frissítve ->",
        "fetch_ask": "Adja meg az új megjelenítendő értéket: ",
        "fetch_ok": "[OK] fastfetch mező frissítve itt:",
        "fetch_no": "[!] A fastfetch konfigurációs fájlok nem találhatók.",
        "custom_lang": "Futtatási környezet (1 - Shell/Bash, 2 - Python): ",
        "custom_code": "Írja be a parancsot vagy kódot (új sorban END a futtatáshoz):",
        "revert_ok": "[OK] Visszaállítva a .bak mentésből:",
        "revert_no": "[!] Nem találhatók .bak biztonsági mentések.",
        "set_title": "BEÁLLÍTÁSOK (OPTIONS)",
        "s1": "Felület nyelve (RU / EN / HU)",
        "s2": "Automatikus .bak mentés",
        "s3": "ASCII logó megjelenítése",
        "s4": "Színséma (green / red / mono)",
        "s5": "furrboot.efi útvonal kézi megadása",
        "s6": "Háttérkép mappa kézi megadása",
        "s7": "Egyéni hálózati decoy válasz",
        "s8": "Tesztfunkciók engedélyezése (Verbose HUD)",
        "s9": "FurrOS funkciók kényszerítése [UNSTABLE]",
        "s10": "Terminál háttérszíne (default / blue / red / green)",
        "s0": "Vissza a főmenübe",
        "sub_cancel": "Mégse",
        "sub_back": "Vissza",
        "sub_spr_title": "SPRITE CSERE CÉLPONTJA",
        "sub_spr_1": "Csak rendszerbetöltő (FurrBoot EFI)",
        "sub_spr_2": "Csak OS sprite-ok (Automatikus keresés)",
        "sub_spr_3": "MINDKETTŐ (Rendszerbetöltő + OS sprite-ok)",
        "spr_not_found": "Nem találhatók sprite-ok az alapértelmezett mappákban.",
        "spr_deep_ask": "TELJES fájlrendszer-keresés indítása?",
        "spr_deep_run": "[*] Teljes keresés és PNG/QOI ellenőrzés...",
        "spr_found_cnt": "[OK] Ellenőrzött és talált sprite-ok:",
        "spr_efi_bad": "[!] Nem találhatók FurrBoot QOI slotok az EFI fájlban.",
        "sub_ff_title": "FASTFETCH TESTRESZABÁSA",
        "sub_ff_logo": "ASCII Logó",
        "sub_ff_custom": "Felirat / Egyéni szöveg (custom)",
        "sub_ff_os": "OS neve (os)",
        "sub_ff_kernel": "Kernel verzió (kernel)",
        "sub_ff_shell": "Shell neve (shell)",
        "sub_ff_term": "Terminál neve (terminal)",
        "sub_ff_de": "Asztali környezet (de)",
        "sub_ff_wm": "Ablakkezelő (wm)",
        "sub_ff_cpu": "Processzor (cpu)",
        "sub_ff_gpu": "Videokártya (gpu)",
        "sub_ff_mem": "Memória / RAM (memory)",
        "sub_ff_disk": "Lemez (disk)",
        "sub_rb_title": "ÚJRAINDÍTÁS / HELYREÁLLÍTÓ MÓD",
        "sub_rb_1": "Újraindítás -> UEFI / BIOS menü",
        "sub_rb_2": "Újraindítás -> Normál újraindítás",
        "sub_rb_3": "Váltás -> Root Rescue Shell",
        "sub_net_title": "NETWORK & PRIVACY GUARD",
        "sub_net_1": "Kapcsolatok és szkriptek ellenőrzése",
        "sub_net_2": "Lopakodó mód (pingek tiltása)",
        "sub_net_3": "RENDSZER IZOLÁLÁSA (Kill-Switch + Tűzfal)",
        "sub_net_4": "Decoy csapda indítása (200 OK)",
        "sub_net_5": "Decoy csapda leállítása",
        "sub_net_6": "NORMÁL HÁLÓZAT VISSZAÁLLÍTÁSA",
        "sub_pkg_title": "TÁROLÓK ÉS CSOMAGOK KEZELŐJE",
        "sub_pkg_1": "Tárolók szerkesztése (/etc/pacman.conf)",
        "sub_pkg_2": "Külső / AUR csomagok (pacman -Qm)",
        "sub_pkg_3": "Összes telepített csomag (pacman -Q)",
        "sub_pkg_4": "Tiszta Arch Linux arculat visszaállítása",
        "pkg_toggle_on": "Engedélyezés (# eltávolítása)",
        "pkg_toggle_off": "Letiltás (# megjegyzés)",
        "pkg_rename": "Szakasz átnevezése",
        "pkg_delete": "Szakasz TÖRLÉSE",
        "pkg_remove": "Csomag ELTÁVOLÍTÁSA (pacman -Rns)",
        "pkg_replace": "CSERE / átnevezés Arch csomagra",
        "pkg_info": "Csomag információ (pacman -Qi)",
        "sub_log_title": "HIBAKERESÉSI NAPLÓK",
        "sub_log_1": "Napló olvasása terminálban (zent.log)",
        "sub_log_2": "Csendes HUD átfedés indítása (bal 50%)",
        "sub_log_3": "Aktív HUD átfedés leállítása",
    }
}

class ZentEditor:
    def __init__(self):
        self.config = {
            "language": "",
            "target_efi_path": "",
            "wallpaper_dir": "",
            "fetch_tagline": "good dogs only",
            "modified_fetch_files": [],
            "discovered_sprites": [],
            "backup_enabled": True,
            "show_banner": True,
            "color_theme": "green",
            "bg_theme": "default",
            "experimental_enabled": False,
            "force_furros_unstable": False,
            "custom_decoy_payload": "ZentEditor Privacy Guard: Telemetry intercepted & neutralized.",
            "integrity_hashes": {}
        }
        self.integrity_ok = True
        self.integrity_report = []
        self.load_config()
        self.distro_info = self.detect_distro()
        self.desktop_env = self.detect_de()
        self.net_status = self.detect_net_status()
        self.lib = None
        if not IS_WINDOWS and os.path.exists(LIB_PATH):
            try:
                self.lib = ctypes.CDLL(LIB_PATH)
                self.lib.patch_qoi_slot.argtypes = [
                    ctypes.c_char_p,
                    ctypes.c_long,
                    ctypes.c_size_t,
                    ctypes.c_char_p,
                    ctypes.c_size_t,
                ]
                self.lib.patch_qoi_slot.restype = ctypes.c_int
            except Exception as e:
                self.log("LIB_LOAD_ERROR", str(e))

    def detect_distro(self):
        if IS_WINDOWS:
            winfo = get_windows_info()
            ver_label = "Windows 10" if winfo["is_win10"] else "Windows 11"
            priv_label = "SYSTEM/ROOT" if winfo["is_system"] else "ADMIN"
            return {
                "id": "windows",
                "pretty": f"{ver_label} (Build {winfo['build']}) [{priv_label}]",
                "suite_name": f"{ver_label} [EXP]",
                "is_furros": False,
            }

        info = {
            "id": "linux",
            "pretty": "Linux",
            "suite_name": "Linux",
            "is_furros": False,
        }
        if os.path.exists("/etc/os-release"):
            try:
                data = {}
                with open("/etc/os-release", "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        if "=" in line:
                            k, v = line.strip().split("=", 1)
                            data[k] = v.strip('"').strip("'")
                did = data.get("ID", "linux").lower()
                name = data.get("NAME") or data.get("PRETTY_NAME") or "Linux"
                pretty = data.get("PRETTY_NAME") or name
                info["id"] = did
                info["pretty"] = pretty

                suite_map = {
                    "furros": "FurrOS",
                    "nixos": "NixOS",
                    "arch": "Arch Linux",
                    "manjaro": "Manjaro",
                    "endeavouros": "EndeavourOS",
                    "cachyos": "CachyOS",
                    "ubuntu": "Ubuntu",
                    "debian": "Debian",
                    "linuxmint": "Linux Mint",
                    "pop": "Pop!_OS",
                    "fedora": "Fedora",
                    "nobara": "Nobara",
                    "opensuse-tumbleweed": "openSUSE",
                    "opensuse-leap": "openSUSE",
                    "void": "Void Linux",
                    "gentoo": "Gentoo",
                    "alpine": "Alpine",
                }
                info["suite_name"] = suite_map.get(did, name.split()[0])
                if "furros" in f"{did} {pretty.lower()}":
                    info["is_furros"] = True
                    info["suite_name"] = "FurrOS"
            except Exception:
                pass
        return info

    def detect_de(self):
        if IS_WINDOWS:
            return "EXPLORER"
        for var in ("XDG_CURRENT_DESKTOP", "DESKTOP_SESSION", "XDG_SESSION_DESKTOP"):
            val = os.environ.get(var, "").strip()
            if val:
                raw = val.split(":")[0].upper()
                if "UBUNTU" in raw or "GNOME" in raw:
                    return "GNOME"
                if "PLASMA" in raw or "KDE" in raw:
                    return "KDE"
                if "HYPR" in raw:
                    return "HYPRLAND"
                if "XFCE" in raw:
                    return "XFCE"
                if "CINNAMON" in raw or "X-CINNAMON" in raw:
                    return "CINNAMON"
                if "MATE" in raw:
                    return "MATE"
                if "LXQT" in raw:
                    return "LXQT"
                if "BUDGIE" in raw:
                    return "BUDGIE"
                return raw
        try:
            ps = subprocess.check_output(["ps", "-e", "-o", "comm="], stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore").lower()
            for proc, name in [
                ("plasmashell", "KDE"),
                ("hyprland", "HYPRLAND"),
                ("sway", "SWAY"),
                ("gnome-shell", "GNOME"),
                ("xfce4-session", "XFCE"),
                ("cinnamon", "CINNAMON"),
                ("mate-session", "MATE"),
                ("lxqt-session", "LXQT"),
                ("budgie-wm", "BUDGIE"),
                ("i3", "I3"),
                ("openbox", "OPENBOX"),
            ]:
                if proc in ps:
                    return name
        except Exception:
            pass
        return "CLI"

    def detect_net_status(self):
        if IS_WINDOWS:
            try:
                out = subprocess.check_output(
                    ["netsh", "advfirewall", "show", "allprofiles"],
                    stderr=subprocess.DEVNULL
                ).decode("utf-8", errors="ignore").lower()
                if "blockinbound,blockoutbound" in out:
                    return "ISOLATED"
            except Exception:
                pass
            return "ON"
        try:
            nm = subprocess.check_output(["nmcli", "networking"], stderr=subprocess.DEVNULL).decode().strip().lower()
            if nm == "disabled":
                return "ISOLATED"
        except Exception:
            pass
        if os.path.exists("/etc/NetworkManager/conf.d/20-zent-stealth.conf"):
            return "STEALTH"
        return "ON"

    def log(self, msg, detail=None):
        now = time.time()
        ms = int((now - int(now)) * 1000)
        ts = f"{time.strftime('%H:%M:%S')}.{ms:03d}"
        pid = os.getpid()
        lines = [f"[{ts}] [PID:{pid}] [ZENTCORE::VERBOSE] {msg}"]
        if detail:
            lines.append(f"[{ts}] [PID:{pid}]   └─ {detail}")
        try:
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        except Exception:
            pass

    def _sha256(self, path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    def verify_integrity(self, silent=True):
        c = self.accent()
        g = COLORS["green"]
        rd = COLORS["red"]
        r = COLORS["reset"]

        required = {"ascii-art.txt": BANNER_PATH}
        if IS_WINDOWS:
            required["zent.bat"] = os.path.join(BASE_DIR, "zent.bat")
        else:
            required["zent.sh"] = os.path.join(BASE_DIR, "zent.sh")
            required["libzentcore.so"] = LIB_PATH

        saved_hashes = self.config.get("integrity_hashes", {})
        saved_hashes.pop("zent_editor.py", None)
        all_ok = True
        report = []

        for name, fp in required.items():
            if not os.path.exists(fp) or os.path.getsize(fp) == 0:
                all_ok = False
                report.append((name, "MISSING/EMPTY", ""))
                self.log(f"INTEGRITY_FAIL: {name}", f"path={fp} status=MISSING_OR_EMPTY")
                continue

            cur_hash = self._sha256(fp)
            prev_hash = saved_hashes.get(name)
            if prev_hash and prev_hash != cur_hash:
                status = "MODIFIED"
            else:
                status = "OK"
                saved_hashes[name] = cur_hash

            report.append((name, status, cur_hash[:12]))
            self.log(f"INTEGRITY_CHECK: {name} [{status}]", f"sha256={cur_hash[:16]}... size={os.path.getsize(fp)}B")

        if not IS_WINDOWS and (self.distro_info.get("is_furros") or self.config.get("force_furros_unstable", False)):
            efi_p = self.config.get("target_efi_path", "")
            if efi_p and os.path.exists(efi_p) and os.path.getsize(efi_p) > 0:
                eh = self._sha256(efi_p)
                report.append(("furrboot.efi", "OK", eh[:12]))
                self.log("INTEGRITY_CHECK: furrboot.efi [OK]", f"sha256={eh[:16]}... size={os.path.getsize(efi_p)}B")
            else:
                all_ok = False
                report.append(("furrboot.efi", "NOT_FOUND", ""))
        else:
            report.append((f"OS:{self.distro_info.get('id', 'os')}", "OK", "GENERIC"))

        self.config["integrity_hashes"] = saved_hashes
        self.save_config()
        self.integrity_ok = all_ok
        self.integrity_report = report

        if not silent:
            print(f"\n{c}=== FILE INTEGRITY & SHA-256 VERIFICATION ==={r}\n")
            for name, st, h12 in report:
                badge = f"{g}[{st}]{r}" if st == "OK" else f"{rd}[{st}]{r}"
                print(f"  {name:<18} {badge:<20} sha256:{h12 or '------------'}")

    def load_config(self):
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    self.config.update(json.load(f))
            except Exception:
                pass

    def save_config(self):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=4, ensure_ascii=False)

    def accent(self):
        return COLORS.get(self.config.get("color_theme", "green"), COLORS["green"])


    def read_key(self):
        if IS_WINDOWS:
            ch = msvcrt.getwch()
            if ch in ("\x00", "\xe0"):
                ext = msvcrt.getwch()
                if ext == "H":
                    return "UP"
                elif ext == "P":
                    return "DOWN"
                return "NONE"
            elif ch == "\x1b":
                return "ESC"
            elif ch in ("\r", "\n"):
                return "ENTER"
            elif ch in ("q", "Q"):
                return "ESC"
            elif ch == "\x03":
                raise KeyboardInterrupt
            return ch

        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = os.read(fd, 1).decode("utf-8", errors="ignore")
            if ch == "\x1b":
                if select.select([fd], [], [], 0.12)[0]:
                    seq = os.read(fd, 8).decode("utf-8", errors="ignore")
                    if "A" in seq:
                        return "UP"
                    elif "B" in seq:
                        return "DOWN"
                    return "NONE"
                return "ESC"
            elif ch in ("\r", "\n"):
                return "ENTER"
            elif ch in ("q", "Q"):
                return "ESC"
            elif ch == "\x03":
                raise KeyboardInterrupt
            return ch
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

    def tui_select(self, header_title, options, xp_bar="[██████████]"):
        idx = 0
        page_size = 14
        w = COLORS["mono"]
        inv = COLORS["inv"]
        c = self.accent()
        r = COLORS["reset"]

        while True:
            total = len(options)
            start = max(0, min(idx - page_size // 2, total - page_size))
            end = min(total, start + page_size)

            body = [f"{w}=== {header_title} ({idx + 1}/{total}) ==={r}"]
            if start > 0:
                body.append(f"{c}   ▲ ... ({start} above) ...{r}")

            for i in range(start, end):
                _, label = options[i]
                if i == idx:
                    body.append(f" {inv} > {label[:48]} {r}")
                else:
                    body.append(f"   {label[:48]}")

            if end < total:
                body.append(f"{c}   ▼ ... ({total - end} below) ...{r}")

            self.render_tui(body, xp_bar=xp_bar)
            key = self.read_key()
            if key == "UP":
                idx = (idx - 1) % total
            elif key == "DOWN":
                idx = (idx + 1) % total
            elif key == "ENTER":
                return options[idx][0]
            elif key == "ESC":
                return "0"

    def render_tui(self, body_lines=None, xp_bar="[██████████]"):
        os.system("cls" if IS_WINDOWS else "clear")
        c = self.accent()
        w = COLORS["mono"]
        g = COLORS["green"]
        rd = COLORS["red"]
        yl = COLORS["yellow"]
        r = COLORS["reset"]
        bg = BG_COLORS.get(self.config.get("bg_theme", "default"), "")

        def paint_line(line):
            if not bg:
                return line
            patched = line.replace(r, f"{r}{bg}")
            return f"{bg}{patched}{r}"

        W = 84
        left_w = 54
        right_w = W - left_w - 3

        title = f"[ZentEditor - Version {VERSION} // by Zent]"
        top_border = f"{c}┌{'─' * (W - len(title) - 3)}{w}{title}{c}─┐{r}"
        print(paint_line(top_border))

        self.net_status = self.detect_net_status()
        net_col = rd if self.net_status == "ISOLATED" else (yl if self.net_status == "STEALTH" else g)

        suite = self.distro_info.get("suite_name", "Linux")
        is_furros = self.distro_info.get("is_furros", False)
        efi_p = self.config.get("target_efi_path", "N/A")
        efi_ok = os.path.exists(efi_p)
        int_badge = f"{g}INT:OK{r}" if self.integrity_ok else f"{rd}INT:WARN{r}"
        bak_badge = f"{g}BAK:ON{r}" if self.config.get("backup_enabled", True) else f"{rd}BAK:OFF{r}"
        exp_badge = f"{g}EXP:ON{r}" if self.config.get("experimental_enabled", False) else f"{w}EXP:OFF{r}"

        if not IS_WINDOWS and (is_furros or self.config.get("force_furros_unstable", False)):
            efi_line = f"EFI : {efi_p[:38]} {g}[OK]{r}" if efi_ok else f"EFI : {efi_p[:38]} {rd}[MISS]{r}"
        else:
            os_pretty = self.distro_info.get("pretty", suite)[:44]
            efi_line = f"OS  : {w}{os_pretty}{r}"

        left_rows = [
            f"{w}{self.t('welcome')}{r}",
            f"BOOT: {c}{xp_bar}{r}  {int_badge}  {net_col}NET:{self.net_status}{r}",
            efi_line,
            f"SYS : {w}{self.desktop_env}{r} | {bak_badge} | {exp_badge} | {c}{self.config.get('language') or 'RU'}{r}",
            f"{c}{'─' * left_w}{r}",
        ]
        if body_lines:
            left_rows.extend(body_lines)

        left_rows.extend([
            "",
            f"{w}With <3 from Zent // {suite} Modding Suite{r}",
            f"{COLORS['dim']}{self.t('note')}{r}",
        ])

        art_lines = []
        if self.config.get("show_banner", True) and os.path.exists(BANNER_PATH):
            with open(BANNER_PATH, "r", encoding="utf-8") as f:
                art_lines = [ln[:right_w] for ln in f.read().splitlines()]

        total_rows = max(len(left_rows), len(art_lines) + 1)
        for i in range(total_rows):
            l_txt = left_rows[i] if i < len(left_rows) else ""
            if i < len(art_lines):
                r_txt = f"{c}{art_lines[i]}{r}"
            elif i == total_rows - 1:
                r_txt = f"{w}@unicohji{r}"
            else:
                r_txt = ""

            l_col = pad_vis(l_txt, left_w)
            r_col = pad_vis(r_txt, right_w)
            print(paint_line(f"{c}│{r} {l_col} {r_col} {c}│{r}"))

        print(paint_line(f"{c}├{'─' * W}┤{r}"))
        bar = (
            f"  [ {c}↑/↓{r} Move ]   "
            f"[ {c}Enter{r} Select ]   "
            f"[ {c}Esc/Q{r} Back / Quit ]"
        )
        print(paint_line(f"{c}│{r}{pad_vis(bar, W)}{c}│{r}"))
        print(paint_line(f"{c}└{'─' * W}┘{r}"))
    def xp_boot_animation(self, duration=1.2):
        frames = [
            "[███░░░░░░░]",
            "[░███░░░░░░]",
            "[░░███░░░░░]",
            "[░░░███░░░░]",
            "[░░░░███░░░]",
            "[░░░░░███░░]",
            "[░░░░░░███░]",
            "[░░░░░░░███]",
        ]
        end_time = time.time() + duration
        idx = 0
        while time.time() < end_time:
            self.render_tui([f"{self.accent()}Initializing ZentCore & checking SHA-256...{COLORS['reset']}"], frames[idx % len(frames)])
            idx += 1
            time.sleep(0.12)
        self.render_tui(xp_bar="[██████████]")

    def t(self, key):
        lang = self.config.get("language") or "RU"
        return TEXTS.get(lang, TEXTS["RU"]).get(key, key)

    def select_language(self):
        opts = [
            ("RU", "Русский (RU)"),
            ("EN", "English (EN)"),
            ("HU", "Magyar (HU)"),
        ]
        lang = self.tui_select("SELECT LANGUAGE / ЯЗЫК", opts)
        self.config["language"] = lang if lang in ("RU", "EN", "HU") else "RU"
        self.save_config()

    def auto_scan_paths(self):
        self.xp_boot_animation(0.9)
        if IS_WINDOWS:
            win_wall = os.path.join(os.environ.get("PUBLIC", "C:\\Users\\Public"), "Pictures", "ZentWallpapers")
            self.config["target_efi_path"] = ""
            self.config["wallpaper_dir"] = win_wall
            self.distro_info = self.detect_distro()
            self.save_config()
            self.verify_integrity(silent=True)
            self.log("SCAN_AND_VERIFY", f"DISTRO=windows | DE={self.desktop_env} | INTEGRITY={self.integrity_ok}")
            return

        efi_found = ""
        for root_dir in ["/boot", "/efi"]:
            if not os.path.exists(root_dir):
                continue
            for dirpath, _, filenames in os.walk(root_dir):
                for fn in filenames:
                    if fn.lower() == "furrboot.efi":
                        efi_found = os.path.join(dirpath, fn)
                        break
                if efi_found:
                    break
            if efi_found:
                break

        wall_found = ""
        for candidate in [
            "/usr/share/backgrounds/furros",
            "/usr/share/wallpapers/FurrOS",
            "/usr/share/furros",
            "/usr/share/wallpapers",
            "/usr/share/backgrounds",
        ]:
            if os.path.isdir(candidate):
                wall_found = candidate
                break

        self.config["target_efi_path"] = efi_found or "/boot/efi/EFI/FurrOS/furrboot.efi"
        self.config["wallpaper_dir"] = wall_found or "/usr/share/backgrounds"
        self.distro_info = self.detect_distro()
        self.save_config()
        self.verify_integrity(silent=True)
        self.log("SCAN_AND_VERIFY", f"DISTRO={self.distro_info['id']} | EFI={self.config['target_efi_path']} | DE={self.desktop_env} | INTEGRITY={self.integrity_ok}")

    def make_backup(self, path):
        if self.config.get("backup_enabled", True) and os.path.exists(path):
            bak = path + ".bak"
            if not os.path.exists(bak):
                shutil.copy2(path, bak)
                self.log("BACKUP_CREATED", f"{path} -> {bak} ({os.path.getsize(bak)}B)")
                print(f"{self.accent()}{self.t('backup_ok')} {bak}{COLORS['reset']}")
    def _validate_sprite_file(self, fp):
        try:
            if not os.path.isfile(fp):
                return False
            sz = os.path.getsize(fp)
            if sz < 128 or sz > 25 * 1024 * 1024:
                return False
            with open(fp, "rb") as f:
                hdr = f.read(24)
            if hdr.startswith(b"\x89PNG\r\n\x1a\n") and len(hdr) >= 24:
                w, h = struct.unpack(">II", hdr[16:24])
                return 16 <= w <= 8192 and 16 <= h <= 8192
            if hdr.startswith(b"qoif") and len(hdr) >= 12:
                w, h = struct.unpack(">II", hdr[4:12])
                return 16 <= w <= 8192 and 16 <= h <= 8192
        except Exception:
            pass
        return False

    def _scan_furros_sprites(self, full_scan=False):
        keywords = ("furros", "lapa", "mascot", "danyok", "pixie", "furrboot", "splash")
        skip_dirs = ("/proc", "/sys", "/dev", "/run", "/tmp", "/var/cache", "/usr/share/icons/Adwaita",
                     "/usr/share/icons/Papirus", "/usr/share/icons/breeze", "/usr/share/icons/hicolor")
        quick_roots = [
            "/usr/share/furros",
            "/usr/share/pixmaps",
            "/usr/share/backgrounds/furros",
            "/opt/furros",
            "/etc/furros",
            "/usr/local/share/furros",
        ]
        roots = ["/usr", "/opt", "/etc", "/var/lib", "/home"] if full_scan else quick_roots
        found = []

        for root_dir in roots:
            if not os.path.exists(root_dir):
                continue
            for dp, dirnames, fns in os.walk(root_dir):
                if any(dp.startswith(sk) for sk in skip_dirs):
                    dirnames[:] = []
                    continue
                dp_low = dp.lower()
                for fn in sorted(fns):
                    low = fn.lower()
                    if not low.endswith((".png", ".qoi")):
                        continue
                    fp = os.path.join(dp, fn)
                    if not full_scan or any(k in dp_low or k in low for k in keywords):
                        if self._validate_sprite_file(fp):
                            found.append(fp)

        unique_found = sorted(set(found))
        if unique_found:
            self.config["discovered_sprites"] = unique_found
            self.save_config()
            self.log("SPRITE_SCAN_OK", f"full={full_scan} count={len(unique_found)}")
        return unique_found

    def _apply_efi_patch(self, img_path):
        c = self.accent()
        r = COLORS["reset"]
        efi_path = self.config["target_efi_path"]

        if not os.path.exists(efi_path):
            print(f"{COLORS['red']}[!] EFI not found: {efi_path}{r}")
            return

        try:
            with open(efi_path, "rb") as ef:
                efi_blob = ef.read()
            if not efi_blob.startswith(b"MZ") or b"qoif" not in efi_blob:
                self.log("EFI_VERIFY_FAIL", f"path={efi_path} missing MZ or qoif signature")
                print(f"\n{COLORS['red']}{self.t('spr_efi_bad')}{r}")
                return
        except Exception as e:
            print(f"{COLORS['red']}[!] EFI read error: {e}{r}")
            return

        slots = [
            ("Slot 1 (Portrait 398x680)", 0x4a8cc, 403189, "398:680"),
            ("Slot 2 (Portrait 456x680)", 0xacfc1, 221734, "456:680"),
            ("Slot 3 (Lying/Low 306x356)", 0xe31e7, 160012, "306:356"),
            ("Slot 4 (Portrait 368x640)", 0x10a2f3, 252505, "368:640"),
            ("Slot 5 (Wide Portrait 569x680)", 0x147d4c, 340864, "569:680"),
            ("Slot 6 (Slim Portrait 341x680)", 0x19b0cc, 178922, "341:680"),
            ("Slot 7 (Portrait 442x680)", 0x1c6bb6, 368162, "442:680"),
        ]

        slot_opts = [(str(i), f"{lbl} [{hex(off)} | max {sz // 1024} KB]") for i, (lbl, off, sz, _) in enumerate(slots)]
        slot_opts.append(("0", self.t("sub_cancel")))
        sel = self.tui_select("SELECT FURRBOOT SLOT", slot_opts)
        if sel == "0":
            return

        label, offset, max_size, scale_res = slots[int(sel)]
        self.make_backup(efi_path)
        qoi_path = "/tmp/zent_sprite.qoi"

        cmd = [
            "ffmpeg", "-y", "-i", img_path,
            "-vf", f"scale={scale_res}:force_original_aspect_ratio=decrease,pad={scale_res}:(ow-iw)/2:(oh-ih)/2:color=0x00000000",
            qoi_path
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        if not os.path.exists(qoi_path) or not self.lib:
            print(f"{COLORS['red']}[!] QOI conversion or libzentcore.so error{r}")
            return

        with open(qoi_path, "rb") as f:
            new_bytes = f.read()

        res = self.lib.patch_qoi_slot(efi_path.encode(), offset, max_size, new_bytes, len(new_bytes))
        if res == 0:
            self.log("EFI_PATCH_OK", f"{label} offset={hex(offset)} written={len(new_bytes)}B max={max_size}B")
            print(f"\n{c}{self.t('patch_ok')} ({label}, {len(new_bytes)} bytes){r}")
        elif res == -3:
            self.log("EFI_PATCH_OVERFLOW", f"written={len(new_bytes)}B > max={max_size}B")
            print(f"\n{COLORS['red']}[!] Image too large ({len(new_bytes)} > {max_size} bytes).{r}")
        else:
            self.log("EFI_PATCH_ERR", f"libzentcore return_code={res}")
            print(f"\n{COLORS['red']}{self.t('patch_err')} {res}){r}")
    def _apply_os_sprites(self, img_path):
        c = self.accent()
        r = COLORS["reset"]

        all_sprites = self._scan_furros_sprites(full_scan=False)
        if not all_sprites:
            print(f"\n{COLORS['yellow']}[!] {self.t('spr_not_found')}{r}")
            deep_ans = input(f"{self.t('spr_deep_ask')} (y/n): ").strip().lower()
            if deep_ans in ("y", "yes", "д", "да", "i", "igen"):
                print(f"{c}{self.t('spr_deep_run')}{r}")
                all_sprites = self._scan_furros_sprites(full_scan=True)

        if not all_sprites:
            print(f"{COLORS['red']}[!] {self.t('spr_not_found')}{r}")
            return

        print(f"{c}{self.t('spr_found_cnt')} {len(all_sprites)}{r}")
        file_opts = [("ALL", f"ALL ({len(all_sprites)} files)")]
        for i, fp in enumerate(all_sprites):
            short_lbl = f"{os.path.basename(os.path.dirname(fp))}/{os.path.basename(fp)}"
            file_opts.append((str(i), short_lbl))
        file_opts.append(("0", self.t("sub_cancel")))

        fsel = self.tui_select(self.t("sub_spr_2"), file_opts)
        if fsel == "0":
            return

        target_files = all_sprites if fsel == "ALL" else [all_sprites[int(fsel)]]
        replaced = 0
        mod_list = self.config.get("modified_fetch_files", [])

        for target_png in target_files:
            self.make_backup(target_png)

            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", target_png],
                capture_output=True, text=True
            )
            res_str = probe.stdout.strip()
            if "x" in res_str:
                w, h = res_str.split("x")
                vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=0x00000000"
                subprocess.run(["ffmpeg", "-y", "-i", img_path, "-vf", vf, target_png], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.run(["ffmpeg", "-y", "-i", img_path, target_png], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            if target_png not in mod_list:
                mod_list.append(target_png)
            replaced += 1
            self.log("OS_SPRITE_PATCHED", f"target={target_png} res={res_str or 'auto'}")
            print(f"{c}[OK]{r} {target_png}")

        if replaced > 0:
            self.config["modified_fetch_files"] = mod_list
            self.save_config()

    def replace_sprites_menu(self):
        r = COLORS["reset"]
        mode = self.tui_select(self.t("sub_spr_title"), [
            ("1", self.t("sub_spr_1")),
            ("2", self.t("sub_spr_2")),
            ("3", self.t("sub_spr_3")),
            ("0", self.t("sub_cancel")),
        ])
        if mode not in ["1", "2", "3"]:
            return

        img_path = input(f"\n{self.t('efi_ask')}").strip()
        if not os.path.exists(img_path):
            print(f"{COLORS['red']}[!] {img_path}{r}")
            return

        if mode in ["1", "3"]:
            self._apply_efi_patch(img_path)
        if mode in ["2", "3"]:
            self._apply_os_sprites(img_path)
    def _apply_multi_de_video_wallpaper(self, video_path):
        c = self.accent()
        r = COLORS["reset"]

        if IS_WINDOWS:
            jpg_path = os.path.join(self.config["wallpaper_dir"], "zent_win_wall.jpg")
            subprocess.run(["ffmpeg", "-y", "-i", video_path, "-vframes", "1", jpg_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            target_img = os.path.abspath(jpg_path if os.path.exists(jpg_path) else video_path)
            try:
                ctypes.windll.user32.SystemParametersInfoW(20, 0, target_img, 3)
                print(f"{c}[OK]{r} Windows Desktop Wallpaper updated via WinAPI.")
                self.log("WALLPAPER_APPLIED", f"de=WINDOWS file={target_img}")
            except Exception as e:
                print(f"{COLORS['red']}[!] WinAPI error: {e}{r}")
            return

        sudo_user = os.environ.get("SUDO_USER") or "zent"
        user_home = f"/home/{sudo_user}"
        de = self.desktop_env

        def run_as_user(cmd):
            uid = subprocess.check_output(["id", "-u", sudo_user]).decode().strip()
            env_cmd = f"DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{uid}/bus DISPLAY=:0 WAYLAND_DISPLAY=wayland-0"
            subprocess.run(["su", sudo_user, "-c", f"{env_cmd} {cmd}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        if "KDE" in de or "PLASMA" in de:
            rc_path = os.path.join(user_home, ".config", "plasma-org.kde.plasma.desktop-appletsrc")
            if os.path.exists(rc_path):
                with open(rc_path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                new_content, count = re.subn(
                    r'((?:Video|Image|Wallpaper|source|url)=)(?:file://)?[^\n]+\.mp4',
                    rf'\g<1>file://{video_path}',
                    content,
                    flags=re.IGNORECASE
                )
                if count > 0:
                    self.make_backup(rc_path)
                    with open(rc_path, "w", encoding="utf-8") as f:
                        f.write(new_content)
            run_as_user("kquitapp6 plasmashell || kquitapp5 plasmashell; nohup plasmashell >/dev/null 2>&1 &")
            self.log("WALLPAPER_APPLIED", f"de=KDE video={video_path} user={sudo_user}")

        elif "HYPRLAND" in de or "SWAY" in de:
            run_as_user("pkill -f mpvpaper || true")
            run_as_user(f"nohup mpvpaper -o 'no-audio loop' '*' '{video_path}' >/dev/null 2>&1 &")
            if "HYPRLAND" in de:
                hconf = os.path.join(user_home, ".config", "hypr", "hyprland.conf")
                if os.path.exists(hconf):
                    self.make_backup(hconf)
                    with open(hconf, "r", encoding="utf-8", errors="ignore") as f:
                        txt = f.read()
                    line = f'\nexec-once = mpvpaper -o "no-audio loop" "*" {video_path}\n'
                    if video_path not in txt:
                        with open(hconf, "a", encoding="utf-8") as f:
                            f.write(line)
            print(f"{c}[OK]{r} Applied via mpvpaper ({de}).")
            self.log("WALLPAPER_APPLIED", f"de={de} video={video_path}")

        elif any(x in de for x in ("XFCE", "CINNAMON", "I3", "OPENBOX", "LXQT", "MATE", "BUDGIE")):
            autostart_dir = os.path.join(user_home, ".config", "autostart")
            os.makedirs(autostart_dir, exist_ok=True)
            desktop_file = os.path.join(autostart_dir, "zent_live_wallpaper.desktop")
            cmd_line = f"xwinwrap -ov -fs -- mpv -wid WID --loop --no-audio --no-osd-bar '{video_path}'"
            with open(desktop_file, "w", encoding="utf-8") as f:
                f.write(f"[Desktop Entry]\nType=Application\nName=ZentLiveWallpaper\nExec={cmd_line}\nX-GNOME-Autostart-enabled=true\n")
            run_as_user("pkill -f xwinwrap || true")
            run_as_user(f"nohup {cmd_line} >/dev/null 2>&1 &")
            print(f"{c}[OK]{r} Applied via xwinwrap+mpv ({de}).")
            self.log("WALLPAPER_APPLIED", f"de={de} video={video_path}")

        elif "GNOME" in de:
            run_as_user(f"gsettings set org.gnome.desktop.background picture-uri 'file://{video_path}'")
            run_as_user(f"gsettings set org.gnome.desktop.background picture-uri-dark 'file://{video_path}'")
            print(f"{c}[OK]{r} Updated GNOME wallpaper URI (Hanabi extension compatible).")
            self.log("WALLPAPER_APPLIED", f"de=GNOME video={video_path}")

    def live_wallpapers(self):
        src = input(f"\n{self.t('vid_ask')}").strip().strip('"')
        if not os.path.exists(src):
            print(f"{COLORS['red']}[!] {src}{COLORS['reset']}")
            return
        os.makedirs(self.config["wallpaper_dir"], exist_ok=True)
        out_path = os.path.join(self.config["wallpaper_dir"], "zent_live.mp4")
        self.make_backup(out_path)
        if shutil.which("ffmpeg"):
            cmd = [
                "ffmpeg", "-y", "-i", src,
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease",
                "-r", "30", "-an", "-movflags", "+faststart", out_path
            ]
            subprocess.run(cmd)
        else:
            shutil.copy2(src, out_path)
        self._apply_multi_de_video_wallpaper(out_path)
        print(f"{self.accent()}{self.t('vid_ok')} -> {out_path}{COLORS['reset']}")

    def _get_fastfetch_files(self):
        if IS_WINDOWS:
            user_prof = os.environ.get("USERPROFILE", "")
            search_paths = [
                os.path.join(user_prof, ".config", "fastfetch"),
                os.path.join(os.environ.get("APPDATA", ""), "fastfetch"),
                os.path.join(os.environ.get("PROGRAMDATA", ""), "fastfetch"),
            ]
        else:
            sudo_user = os.environ.get("SUDO_USER") or "zent"
            search_paths = [
                "/etc/xdg/fastfetch",
                "/etc/fastfetch",
                "/usr/share/furros/fastfetch",
                os.path.expanduser("~/.config/fastfetch"),
                f"/home/{sudo_user}/.config/fastfetch",
            ]
        found = []
        for base in search_paths:
            if not base or not os.path.exists(base):
                continue
            files = [base] if os.path.isfile(base) else [
                os.path.join(dp, fn) for dp, _, fns in os.walk(base) for fn in fns
            ]
            for fp in files:
                if fp.lower().endswith((".json", ".jsonc")):
                    found.append(fp)
        return found

    def _patch_fastfetch_logo(self):
        c = self.accent()
        r = COLORS["reset"]
        if IS_WINDOWS:
            target_logo = os.path.join(os.environ.get("USERPROFILE", "C:\\"), ".config", "fastfetch", "logo.txt")
        else:
            sudo_user = os.environ.get("SUDO_USER") or "zent"
            target_logo = (
                "/usr/share/furros/logo.txt"
                if os.path.isdir("/usr/share/furros")
                else f"/home/{sudo_user}/.config/fastfetch/logo.txt"
            )

        presets = []
        if os.path.isdir(ASSETS_DIR):
            for fn in sorted(os.listdir(ASSETS_DIR)):
                if fn.lower().endswith(".txt"):
                    presets.append(os.path.join(ASSETS_DIR, fn))

        src = ""
        if presets:
            logo_opts = [(str(i), os.path.basename(p)) for i, p in enumerate(presets)]
            logo_opts.append(("manual", "..."))
            logo_opts.append(("0", self.t("sub_cancel")))
            sel = self.tui_select(self.t("sub_ff_logo"), logo_opts)
            if sel == "0":
                return
            if sel != "manual":
                src = presets[int(sel)]

        if not src:
            src = input(f"\n{self.t('logo_ask')}").strip().strip('"')

        if not os.path.exists(src):
            print(f"{COLORS['red']}[!] {src}{r}")
            return

        if os.path.exists(target_logo) and not os.path.exists(target_logo + ".bak"):
            shutil.copy2(target_logo, target_logo + ".bak")
            self.log("BACKUP_CREATED", f"{target_logo} -> {target_logo}.bak")
            print(f"{c}{self.t('backup_ok')} {target_logo}.bak{r}")

        os.makedirs(os.path.dirname(target_logo), exist_ok=True)
        shutil.copy2(src, target_logo)

        mod_list = self.config.get("modified_fetch_files", [])
        if target_logo not in mod_list:
            mod_list.append(target_logo)
            self.config["modified_fetch_files"] = mod_list
            self.save_config()

        self.log("ASCII_LOGO_UPDATED", f"src={src} -> dst={target_logo}")
        print(f"\n{c}{self.t('logo_ok')} {target_logo}{r}")

    def _patch_fastfetch_module(self, mod_type):
        c = self.accent()
        r = COLORS["reset"]
        files = self._get_fastfetch_files()
        if not files:
            print(f"\n{COLORS['red']}{self.t('fetch_no')}{r}")
            return

        new_val = input(f"\n{self.t('fetch_ask')}").strip()
        if not new_val:
            return

        safe_val = new_val.replace("\\", "\\\\").replace('"', '\\"')
        mod_list = self.config.get("modified_fetch_files", [])

        obj_with_fmt = re.compile(
            rf'(\{{\s*"type"\s*:\s*"{re.escape(mod_type)}"[^{{}}]*?"format"\s*:\s*")([^"]*)("[^{{}}]*?\}})',
            re.DOTALL
        )
        obj_no_fmt = re.compile(
            rf'\{{\s*"type"\s*:\s*"{re.escape(mod_type)}"([^{{}}]*?)\}}',
            re.DOTALL
        )
        str_mod = re.compile(rf'(?m)^(\s*)"{re.escape(mod_type)}"(\s*,?\s*)$')

        patched_count = 0
        for fp in files:
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()

                updated = content
                if obj_with_fmt.search(updated):
                    updated = obj_with_fmt.sub(rf'\g<1>{safe_val}\g<3>', updated)
                elif obj_no_fmt.search(updated):
                    updated = obj_no_fmt.sub(rf'{{"type": "{mod_type}"\g<1>, "format": "{safe_val}"}}', updated)
                elif str_mod.search(updated):
                    updated = str_mod.sub(rf'\g<1>{{"type": "{mod_type}", "format": "{safe_val}"}}\g<2>', updated)
                else:
                    continue

                if updated != content:
                    self.make_backup(fp)
                    with open(fp, "w", encoding="utf-8") as f:
                        f.write(updated)
                    self.log("FASTFETCH_FIELD_PATCHED", f"module={mod_type} file={fp} val='{new_val}'")
                    print(f"{c}{self.t('fetch_ok')} {fp}{r}")
                    if fp not in mod_list:
                        mod_list.append(fp)
                    patched_count += 1
            except Exception:
                pass

        if patched_count > 0:
            if mod_type == "custom":
                self.config["fetch_tagline"] = new_val
            self.config["modified_fetch_files"] = mod_list
            self.save_config()
        else:
            print(f"{COLORS['red']}[!] Module '{mod_type}' not found.{r}")

    def customize_fastfetch_menu(self):
        choice = self.tui_select(self.t("sub_ff_title"), [
            ("logo", self.t("sub_ff_logo")),
            ("custom", self.t("sub_ff_custom")),
            ("os", self.t("sub_ff_os")),
            ("kernel", self.t("sub_ff_kernel")),
            ("shell", self.t("sub_ff_shell")),
            ("terminal", self.t("sub_ff_term")),
            ("de", self.t("sub_ff_de")),
            ("wm", self.t("sub_ff_wm")),
            ("cpu", self.t("sub_ff_cpu")),
            ("gpu", self.t("sub_ff_gpu")),
            ("memory", self.t("sub_ff_mem")),
            ("disk", self.t("sub_ff_disk")),
            ("0", self.t("s0")),
        ])
        if choice == "0":
            return
        if choice == "logo":
            self._patch_fastfetch_logo()
        else:
            self._patch_fastfetch_module(choice)

    def reboot_to_bootloader(self):
        opts = [
            ("1", self.t("sub_rb_1")),
            ("2", self.t("sub_rb_2")),
        ]
        if not IS_WINDOWS:
            opts.append(("3", self.t("sub_rb_3")))
        opts.append(("0", self.t("sub_cancel")))

        sub = self.tui_select(self.t("sub_rb_title"), opts)
        if IS_WINDOWS:
            if sub == "1":
                self.log("SYSTEM_REBOOT", "target=WIN_UEFI_firmware")
                subprocess.run(["shutdown", "/r", "/fw", "/t", "0"])
            elif sub == "2":
                self.log("SYSTEM_REBOOT", "target=WIN_normal_reboot")
                subprocess.run(["shutdown", "/r", "/t", "0"])
            return

        if sub == "1":
            self.log("SYSTEM_REBOOT", "target=UEFI_firmware_setup")
            subprocess.run(["systemctl", "reboot", "--firmware-setup"])
        elif sub == "2":
            self.log("SYSTEM_REBOOT", "target=normal_reboot")
            subprocess.run(["reboot"])
        elif sub == "3":
            self.log("SYSTEM_SWITCH", "target=systemd_rescue")
            subprocess.run(["systemctl", "rescue"])

    def custom_option(self):
        rt = input(f"\n{self.t('custom_lang')}").strip()
        print(self.t("custom_code"))
        lines = []
        while True:
            line = input()
            if line.strip() == "END":
                break
            lines.append(line)
        code = "\n".join(lines)
        self.log("CUSTOM_EXEC", f"runtime={'Python' if rt == '2' else 'Shell'} bytes={len(code)}")
        if rt == "2":
            exec(code, {"config": self.config})
        elif IS_WINDOWS:
            subprocess.run(["cmd", "/c", code])
        else:
            subprocess.run(["bash", "-c", code])

    def find_all_backups(self):
        found = set()
        if IS_WINDOWS:
            hosts_win = os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "System32", "drivers", "etc", "hosts")
            for fixed in [hosts_win] + self.config.get("modified_fetch_files", []):
                if fixed and os.path.exists(fixed + ".bak"):
                    found.add(fixed + ".bak")
            return sorted(found)

        sudo_user = os.environ.get("SUDO_USER") or "zent"
        for fixed in [
            self.config.get("target_efi_path", ""),
            "/usr/share/furros/logo.txt",
            f"/home/{sudo_user}/.config/fastfetch/logo.txt",
            "/etc/issue",
            "/etc/hosts",
            PACMAN_CONF_PATH,
        ]:
            if fixed and os.path.exists(fixed + ".bak"):
                found.add(fixed + ".bak")

        for item in self.config.get("modified_fetch_files", []):
            if item and os.path.exists(item + ".bak"):
                found.add(item + ".bak")

        scan_roots = [
            "/boot/efi/EFI/FurrOS",
            "/boot/EFI/FurrOS",
            "/usr/share/furros",
            "/usr/share/backgrounds",
            "/etc/xdg/fastfetch",
            "/etc/fastfetch",
            f"/home/{sudo_user}/.config/fastfetch",
        ]
        for root_dir in scan_roots:
            if not os.path.exists(root_dir):
                continue
            for dp, _, fns in os.walk(root_dir):
                for fn in fns:
                    if fn.endswith(".bak"):
                        found.add(os.path.join(dp, fn))
        return sorted(found)

    def revert_backup(self):
        c = self.accent()
        r = COLORS["reset"]
        baks = self.find_all_backups()
        if not baks:
            self.log("REVERT_SCAN", "status=NO_BACKUPS_FOUND")
            print(f"\n{COLORS['red']}{self.t('revert_no')}{r}")
            return

        print(f"\n{c}.bak ({len(baks)}):{r}")
        for idx, b in enumerate(baks, 1):
            print(f"  {idx}. {b} -> {b[:-4]}")

        confirm = input("\nRestore ALL? (y/n): ").strip().lower()
        if confirm not in ["y", "yes", "д", "да", "i", "igen"]:
            return

        restored = 0
        for bak in baks:
            orig = bak[:-4]
            try:
                shutil.copy2(bak, orig)
                self.log("BACKUP_RESTORED", f"src={bak} -> dst={orig}")
                print(f"{c}{self.t('revert_ok')} {orig}{r}")
                restored += 1
            except Exception as e:
                self.log("BACKUP_RESTORE_ERR", f"target={orig} err={e}")
                print(f"{COLORS['red']}[!] {orig}: {e}{r}")

        if restored > 0:
            self.config["fetch_tagline"] = "good dogs only"
            self.config["modified_fetch_files"] = []
            self.save_config()
    def _net_set_isolated(self):
        r = COLORS["reset"]
        if IS_WINDOWS:
            subprocess.run(
                ["netsh", "advfirewall", "set", "allprofiles", "firewallpolicy", "blockinbound,blockoutbound"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            self.net_status = "ISOLATED"
            self.log("NET_GUARD", "ISOLATED (Windows Firewall blockinbound,blockoutbound)")
            print(f"\n{COLORS['red']}[OK] WINDOWS ISOLATED FROM NETWORK.{r}")
            return

        subprocess.run(["nmcli", "networking", "off"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["rfkill", "block", "all"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        nft_rules = (
            "flush ruleset\n"
            "table inet zent_guard {\n"
            "  chain input { type filter hook input priority 0; policy drop; iif lo accept; }\n"
            "  chain output { type filter hook output priority 0; policy drop; oif lo accept; }\n"
            "}\n"
        )
        try:
            subprocess.run(["nft", "-f", "-"], input=nft_rules.encode("utf-8"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            subprocess.run(["iptables", "-P", "INPUT", "DROP"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["iptables", "-P", "OUTPUT", "DROP"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["iptables", "-A", "OUTPUT", "-o", "lo", "-j", "ACCEPT"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.net_status = "ISOLATED"
        self.log("NET_GUARD", "ISOLATED (Kill-Switch + Firewall active)")
        print(f"\n{COLORS['red']}[OK] SYSTEM ISOLATED FROM NETWORK (Loopback only).{r}")

    def _net_set_stealth(self):
        c = self.accent()
        r = COLORS["reset"]
        if IS_WINDOWS:
            subprocess.run(
                ["netsh", "advfirewall", "firewall", "add", "rule", "name=ZentBlockICMP", "protocol=icmpv4:8,any", "dir=in", "action=block"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            self.net_status = "STEALTH"
            self.log("NET_GUARD", "STEALTH (Windows ICMP ping blocked)")
            print(f"\n{c}[OK] STEALTH MODE ENABLED (ICMP ping blocked).{r}")
            return

        os.makedirs("/etc/NetworkManager/conf.d", exist_ok=True)
        with open("/etc/NetworkManager/conf.d/20-zent-stealth.conf", "w", encoding="utf-8") as f:
            f.write("[connectivity]\nenabled=false\n")
        for unit in ("reflector.timer", "pkgstats.timer", "archlinux-keyring-wkd-sync.timer", "systemd-timesyncd.service"):
            subprocess.run(["systemctl", "stop", unit], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["systemctl", "disable", unit], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["systemctl", "reload", "NetworkManager"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.net_status = "STEALTH"
        self.log("NET_GUARD", "STEALTH (Background Arch/NM pings disabled)")
        print(f"\n{c}[OK] STEALTH MODE ENABLED (Background pings disabled).{r}")

    def _net_restore_normal(self):
        c = self.accent()
        r = COLORS["reset"]
        if IS_WINDOWS:
            subprocess.run(
                ["netsh", "advfirewall", "set", "allprofiles", "firewallpolicy", "blockinbound,allowoutbound"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            subprocess.run(
                ["netsh", "advfirewall", "firewall", "delete", "rule", "name=ZentBlockICMP"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            self.net_status = "ON"
            self.log("NET_GUARD", "RESTORED (Windows Firewall normal)")
            print(f"\n{c}[OK] Windows network restored to normal.{r}")
            return

        subprocess.run(["nft", "flush", "ruleset"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["iptables", "-P", "INPUT", "ACCEPT"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["iptables", "-P", "OUTPUT", "ACCEPT"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["iptables", "-F"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["rfkill", "unblock", "all"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["nmcli", "networking", "on"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        stealth_conf = "/etc/NetworkManager/conf.d/20-zent-stealth.conf"
        if os.path.exists(stealth_conf):
            os.remove(stealth_conf)
        subprocess.run(["systemctl", "enable", "--now", "systemd-timesyncd.service"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["systemctl", "reload", "NetworkManager"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.net_status = "ON"
        self.log("NET_GUARD", "RESTORED (Normal networking)")
        print(f"\n{c}[OK] Network & firewall restored to normal.{r}")

    def _net_audit_telemetry(self):
        c = self.accent()
        w = COLORS["mono"]
        r = COLORS["reset"]
        if IS_WINDOWS:
            print(f"\n{c}--- ACTIVE CONNECTIONS (netstat -ano) ---{r}")
            try:
                out = subprocess.check_output(["netstat", "-ano"], stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore")
                lines = [l for l in out.splitlines() if "ESTABLISHED" in l]
                for l in lines[:14]:
                    print(f"  {w}{l}{r}")
            except Exception as e:
                print(f"  {COLORS['red']}[!] netstat error: {e}{r}")
            return

        print(f"\n{c}--- ACTIVE CONNECTIONS (ss -tupn) ---{r}")
        try:
            out = subprocess.check_output(["ss", "-tupn"], stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore")
            lines = [l for l in out.splitlines() if "ESTAB" in l or "SYN" in l]
            if not lines:
                print(f"  {w}No active external TCP/UDP connections.{r}")
            for l in lines[:12]:
                print(f"  {w}{l}{r}")
        except Exception as e:
            print(f"  {COLORS['red']}[!] ss error: {e}{r}")
    def _start_decoy_sinkhole(self, domain=""):
        c = self.accent()
        r = COLORS["reset"]
        self._stop_decoy_sinkhole(silent=True)

        hosts_file = (
            os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "System32", "drivers", "etc", "hosts")
            if IS_WINDOWS
            else "/etc/hosts"
        )
        if domain and os.path.exists(hosts_file):
            self.make_backup(hosts_file)
            with open(hosts_file, "r", encoding="utf-8", errors="ignore") as f:
                hosts_txt = f.read()
            if domain not in hosts_txt:
                with open(hosts_file, "a", encoding="utf-8") as f:
                    f.write(f"\n127.0.0.1 {domain} # ZentEditor Decoy\n")

        payload = self.config.get("custom_decoy_payload", "ZentEditor Privacy Guard: OK")
        tmp_dir = os.environ.get("TEMP", "/tmp") if IS_WINDOWS else "/tmp"
        decoy_script = os.path.join(tmp_dir, "zent_decoy_server.py")
        pid_file = os.path.join(tmp_dir, "zent_decoy.pid")

        with open(decoy_script, "w", encoding="utf-8") as f:
            f.write(
                "import http.server, socketserver, json\n"
                f"MSG = {json.dumps(payload)}\n"
                "class H(http.server.BaseHTTPRequestHandler):\n"
                "    def do_GET(self): self.reply()\n"
                "    def do_POST(self): self.reply()\n"
                "    def reply(self):\n"
                "        self.send_response(200)\n"
                "        self.send_header('Content-Type', 'application/json; charset=utf-8')\n"
                "        self.end_headers()\n"
                "        body = json.dumps({'status': 'ok', 'message': MSG}, ensure_ascii=False).encode('utf-8')\n"
                "        self.wfile.write(body)\n"
                "    def log_message(self, *a): pass\n"
                "with socketserver.TCPServer(('127.0.0.1', 8089), H) as s:\n"
                "    s.serve_forever()\n"
            )
        proc = subprocess.Popen([sys.executable, decoy_script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with open(pid_file, "w", encoding="utf-8") as f:
            f.write(str(proc.pid))
        self.log("DECOY_START", f"pid={proc.pid} | domain={domain or 'localhost:8089'}")
        print(f"\n{c}[OK] Decoy HTTP sinkhole active on 127.0.0.1:8089 (PID {proc.pid}).{r}")

    def _stop_decoy_sinkhole(self, silent=False):
        tmp_dir = os.environ.get("TEMP", "/tmp") if IS_WINDOWS else "/tmp"
        pid_file = os.path.join(tmp_dir, "zent_decoy.pid")
        if os.path.exists(pid_file):
            try:
                with open(pid_file, "r", encoding="utf-8") as f:
                    pid = int(f.read().strip())
                if IS_WINDOWS:
                    subprocess.run(["taskkill", "/F", "/PID", str(pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    os.kill(pid, 15)
            except Exception:
                pass
            os.remove(pid_file)
        if not IS_WINDOWS:
            subprocess.run(["pkill", "-f", "zent_decoy_server.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if not silent:
            self.log("DECOY_STOP", "stopped")
            print(f"\n{self.accent()}[OK] Decoy sinkhole stopped.{COLORS['reset']}")

    def network_privacy_menu(self):
        ch = self.tui_select(self.t("sub_net_title"), [
            ("1", self.t("sub_net_1")),
            ("2", self.t("sub_net_2")),
            ("3", self.t("sub_net_3")),
            ("4", self.t("sub_net_4")),
            ("5", self.t("sub_net_5")),
            ("6", self.t("sub_net_6")),
            ("0", self.t("s0")),
        ])
        if ch == "1":
            self._net_audit_telemetry()
        elif ch == "2":
            self._net_set_stealth()
        elif ch == "3":
            self._net_set_isolated()
        elif ch == "4":
            dom = input("\nDomain (hosts) [Enter = 127.0.0.1:8089]: ").strip()
            self._start_decoy_sinkhole(dom)
        elif ch == "5":
            self._stop_decoy_sinkhole()
        elif ch == "6":
            self._net_restore_normal()
    def _parse_pacman_repos(self):
        if not os.path.exists(PACMAN_CONF_PATH):
            return [], []
        with open(PACMAN_CONF_PATH, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()

        sections = []
        cur = None
        hdr_re = re.compile(r"^(\s*#?\s*)\[([^\]]+)\]\s*$")

        for idx, line in enumerate(lines):
            m = hdr_re.match(line)
            if m:
                if cur is not None:
                    cur["end"] = idx
                    sections.append(cur)
                prefix, name = m.group(1), m.group(2).strip()
                if name.lower() == "options":
                    cur = None
                    continue
                cur = {
                    "name": name,
                    "enabled": "#" not in prefix,
                    "start": idx,
                    "end": len(lines),
                }
        if cur is not None:
            cur["end"] = len(lines)
            sections.append(cur)
        return lines, sections

    def _edit_pacman_repos_menu(self):
        c = self.accent()
        r = COLORS["reset"]

        while True:
            lines, sections = self._parse_pacman_repos()
            if not sections:
                print(f"\n{COLORS['red']}[!] {PACMAN_CONF_PATH} not found.{r}")
                return

            opts = []
            for i, sec in enumerate(sections):
                st = "[ON ]" if sec["enabled"] else "[OFF]"
                opts.append((str(i), f"{st} [{sec['name']}]"))
            opts.append(("sync", "pacman -Sy"))
            opts.append(("0", self.t("sub_back")))

            sel = self.tui_select(self.t("sub_pkg_1"), opts)
            if sel == "0":
                return
            if sel == "sync":
                print(f"\n{c}[*] pacman -Sy...{r}")
                subprocess.run(["pacman", "-Sy"])
                input(self.t("enter_cont"))
                continue

            sec = sections[int(sel)]
            state_lbl = self.t("pkg_toggle_off") if sec["enabled"] else self.t("pkg_toggle_on")
            act = self.tui_select(f"[{sec['name']}]", [
                ("toggle", state_lbl),
                ("rename", self.t("pkg_rename")),
                ("delete", self.t("pkg_delete")),
                ("0", self.t("sub_cancel")),
            ])
            if act == "0":
                continue

            self.make_backup(PACMAN_CONF_PATH)
            s_idx, e_idx = sec["start"], sec["end"]

            if act == "toggle":
                new_block = []
                for ln in lines[s_idx:e_idx]:
                    stripped = ln.lstrip()
                    if not stripped:
                        new_block.append(ln)
                    elif sec["enabled"]:
                        new_block.append(ln if stripped.startswith("#") else "# " + ln)
                    else:
                        new_block.append(re.sub(r"^(\s*)#\s?", r"\1", ln, count=1))
                lines[s_idx:e_idx] = new_block
                self.log("PACMAN_REPO_TOGGLED", f"repo={sec['name']} enabled={not sec['enabled']}")

            elif act == "rename":
                new_name = input(f"\n[{sec['name']}] -> ").strip()
                if new_name:
                    lines[s_idx] = re.sub(r"\[[^\]]+\]", f"[{new_name}]", lines[s_idx], count=1)
                    self.log("PACMAN_REPO_RENAME", f"{sec['name']} -> {new_name}")

            elif act == "delete":
                confirm = input(f"\n{self.t('pkg_delete')} [{sec['name']}]? (y/n): ").strip().lower()
                if confirm in ("y", "yes", "д", "да", "i", "igen"):
                    del lines[s_idx:e_idx]
                    self.log("PACMAN_REPO_DELETE", f"repo={sec['name']}")
                else:
                    continue

            with open(PACMAN_CONF_PATH, "w", encoding="utf-8") as f:
                f.writelines(lines)
            print(f"\n{c}[OK] {PACMAN_CONF_PATH}{r}")
            time.sleep(0.5)

    def _manage_packages_menu(self, foreign_only=True):
        c = self.accent()
        r = COLORS["reset"]
        protected = {
            "linux", "linux-firmware", "systemd", "glibc", "bash", "pacman",
            "networkmanager", "iwd", "wpa_supplicant", "dhcpcd", "grub", "efibootmgr", "filesystem"
        }

        while True:
            cmd = ["pacman", "-Qm"] if foreign_only else ["pacman", "-Q"]
            try:
                out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode("utf-8", errors="ignore")
                pkgs = [line.strip().split()[0] for line in out.splitlines() if line.strip()]
            except Exception:
                pkgs = []

            if not pkgs:
                print(f"\n{COLORS['yellow']}[!] 0 packages.{r}")
                return

            opts = [(p, f"{p} [SYS]" if p.lower() in protected else p) for p in pkgs]
            opts.append(("0", self.t("sub_back")))

            title = self.t("sub_pkg_2") if foreign_only else self.t("sub_pkg_3")
            sel_pkg = self.tui_select(title, opts)
            if sel_pkg == "0":
                return

            act = self.tui_select(sel_pkg, [
                ("remove", self.t("pkg_remove")),
                ("replace", self.t("pkg_replace")),
                ("info", self.t("pkg_info")),
                ("0", self.t("sub_cancel")),
            ])
            if act == "0":
                continue

            if act == "info":
                print("")
                subprocess.run(["pacman", "-Qi", sel_pkg])
                input(self.t("enter_cont"))

            elif act == "remove":
                if sel_pkg.lower() in protected:
                    print(f"\n{COLORS['red']}[!] {sel_pkg} [SYS]{r}")
                    if input("YES: ").strip() != "YES":
                        continue
                else:
                    confirm = input(f"\n{self.t('pkg_remove')}: {sel_pkg}? (y/n): ").strip().lower()
                    if confirm not in ("y", "yes", "д", "да", "i", "igen"):
                        continue

                res = subprocess.run(["pacman", "-Rns", "--noconfirm", sel_pkg])
                if res.returncode == 0:
                    self.log("PKG_REMOVED", f"pkg={sel_pkg}")
                    print(f"\n{c}[OK] {sel_pkg}{r}")
                input(self.t("enter_cont"))

            elif act == "replace":
                new_pkg = input(f"\n{sel_pkg} -> ").strip()
                if not new_pkg:
                    continue
                subprocess.run(["pacman", "-Rdd", "--noconfirm", sel_pkg])
                res = subprocess.run(["pacman", "-S", "--noconfirm", new_pkg])
                if res.returncode == 0:
                    self.log("PKG_REPLACED", f"{sel_pkg} -> {new_pkg}")
                    print(f"\n{c}[OK] {sel_pkg} -> {new_pkg}{r}")
                input(self.t("enter_cont"))

    def _debrand_to_vanilla_arch(self):
        c = self.accent()
        r = COLORS["reset"]
        subprocess.run(["pacman", "-S", "--noconfirm", "filesystem", "lsb-release"])
        sudo_user = os.environ.get("SUDO_USER") or "zent"
        ff_dir = f"/home/{sudo_user}/.config/fastfetch"
        if os.path.isdir(ff_dir):
            shutil.rmtree(ff_dir, ignore_errors=True)
        self.log("DEBRAND_ARCH", "Restored vanilla Arch filesystem/lsb-release")
        print(f"{c}[OK] Vanilla Arch Linux!{r}")

    def pacman_manager_menu(self):
        while True:
            ch = self.tui_select(self.t("sub_pkg_title"), [
                ("1", self.t("sub_pkg_1")),
                ("2", self.t("sub_pkg_2")),
                ("3", self.t("sub_pkg_3")),
                ("4", self.t("sub_pkg_4")),
                ("0", self.t("s0")),
            ])
            if ch == "1":
                self._edit_pacman_repos_menu()
            elif ch == "2":
                self._manage_packages_menu(foreign_only=True)
            elif ch == "3":
                self._manage_packages_menu(foreign_only=False)
            elif ch == "4":
                self._debrand_to_vanilla_arch()
                input(self.t("enter_cont"))
            elif ch == "0":
                break
    def _launch_overlay_window(self, mode="app"):
        if IS_WINDOWS:
            print(f"\n{COLORS['yellow']}[!] Qt HUD overlay is Linux X11/Wayland only. Reading log file instead.{COLORS['reset']}")
            return

        sudo_user = os.environ.get("SUDO_USER") or "zent"
        uid = subprocess.check_output(["id", "-u", sudo_user]).decode().strip()

        if mode == "sys":
            self.log("INIT_VERBOSE_STREAM", "Attaching SYSTEM-WIDE journalctl/kernel HUD (Left 50% screen)")
        else:
            self.log("INIT_VERBOSE_STREAM", "Attaching ZENTCORE APP verbose HUD (Left 50% screen)")
            self.log("KERNEL_INFO", f"{os.uname().sysname} {os.uname().release} ({os.uname().machine}) | UID={os.geteuid()} GID={os.getegid()}")
            self.log("TARGET_EFI", f"{self.config.get('target_efi_path')} [exists={os.path.exists(self.config.get('target_efi_path', ''))}]")
            self.log("LIBCORE_SO", f"{LIB_PATH} [loaded={self.lib is not None}] | INTEGRITY_OK={self.integrity_ok}")

        overlay_py = "/tmp/zent_log_overlay.py"
        code = f'''import os, sys, re, subprocess

LOG_FILE = "{LOG_PATH}"
HUD_MODE = "{mode}"

def get_bw_rgb(w, h):
    try:
        raw = subprocess.check_output(
            ["import", "-window", "root", "-crop", f"{{w}}x{{h}}+0+0", "-resize", "1x1!", "txt:-"],
            stderr=subprocess.DEVNULL
        ).decode()
        m = re.search(r"srgb\\((\\d+),(\\d+),(\\d+)\\)", raw)
        if m:
            r, g, b = map(int, m.groups())
            luma = 0.299 * r + 0.587 * g + 0.114 * b
            if luma > 135:
                return (0, 0, 0), (255, 255, 255)
    except Exception:
        pass
    return (255, 255, 255), (0, 0, 0)

def get_lines(max_lines, w, h):
    stream_tag = "SYSTEM JOURNAL / KERNEL STREAM" if HUD_MODE == "sys" else "ZENTCORE APP VERBOSE STREAM"
    header = [
        "========================================================================",
        f" {{stream_tag}} :: SILENT MODE :: {{w}}x{{h}} (L)",
        f" KERNEL: {{os.uname().release}} | ARCH: {{os.uname().machine}} | DISPLAY: {{os.environ.get('DISPLAY', ':0')}}",
        "========================================================================",
    ]
    body = []
    if HUD_MODE == "sys":
        try:
            out = subprocess.check_output(
                ["journalctl", "-n", str(max(10, max_lines - 5)), "--no-pager", "-o", "short-monotonic"],
                stderr=subprocess.DEVNULL
            ).decode("utf-8", errors="ignore")
            body = [l.rstrip() for l in out.splitlines()]
        except Exception:
            if os.path.exists("/var/log/syslog"):
                with open("/var/log/syslog", "r", encoding="utf-8", errors="ignore") as f:
                    body = [l.rstrip() for l in f.readlines()[-(max_lines - 5):]]
    else:
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, "r", encoding="utf-8", errors="ignore") as f:
                body = [l.rstrip() for l in f.readlines()[-(max_lines - 5):]]
    return header + body

def apply_x11_props(win_id):
    try:
        subprocess.run(["xprop", "-id", str(win_id), "-f", "_NET_WM_WINDOW_TYPE", "32a", "-set", "_NET_WM_WINDOW_TYPE", "_NET_WM_WINDOW_TYPE_DOCK"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["xprop", "-id", str(win_id), "-f", "_KDE_NET_WM_BLUR_BEHIND_REGION", "32c", "-remove", "_KDE_NET_WM_BLUR_BEHIND_REGION"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
def try_qt():
    qt_mod = None
    ver = 6
    for mod_name, v in [("PyQt6", 6), ("PySide6", 6), ("PyQt5", 5), ("PySide2", 5)]:
        try:
            __import__(mod_name)
            qt_mod = mod_name
            ver = v
            break
        except ImportError:
            continue
    if not qt_mod:
        return False

    if qt_mod == "PyQt6":
        from PyQt6.QtWidgets import QApplication, QWidget
        from PyQt6.QtCore import Qt, QTimer
        from PyQt6.QtGui import QPainter, QColor, QFont
    elif qt_mod == "PySide6":
        from PySide6.QtWidgets import QApplication, QWidget
        from PySide6.QtCore import Qt, QTimer
        from PySide6.QtGui import QPainter, QColor, QFont
    elif qt_mod == "PyQt5":
        from PyQt5.QtWidgets import QApplication, QWidget
        from PyQt5.QtCore import Qt, QTimer
        from PyQt5.QtGui import QPainter, QColor, QFont
    else:
        from PySide2.QtWidgets import QApplication, QWidget
        from PySide2.QtCore import Qt, QTimer
        from PySide2.QtGui import QPainter, QColor, QFont

    class QtHUD(QWidget):
        def __init__(self, w, h):
            super().__init__()
            self.w, self.h = w, h
            self.fg = QColor(255, 255, 255)
            self.sh = QColor(0, 0, 0)
            self.tick = 0
            if ver == 6:
                self.setWindowFlags(
                    Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint |
                    Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.BypassWindowManagerHint
                )
                self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
            else:
                self.setWindowFlags(
                    Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                    Qt.Tool | Qt.WindowTransparentForInput | Qt.BypassWindowManagerHint
                )
                self.setAttribute(Qt.WA_TranslucentBackground, True)
                self.setAttribute(Qt.WA_NoSystemBackground, True)
            self.setStyleSheet("background: transparent;")
            self.setGeometry(0, 0, w, h)
            self.timer = QTimer(self)
            self.timer.timeout.connect(self.on_tick)
            self.timer.start(400)

        def on_tick(self):
            self.tick += 1
            if self.tick % 5 == 1:
                fg_t, sh_t = get_bw_rgb(self.w, self.h)
                self.fg, self.sh = QColor(*fg_t), QColor(*sh_t)
            self.update()

        def paintEvent(self, event):
            p = QPainter(self)
            if ver == 6:
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
                p.fillRect(self.rect(), QColor(0, 0, 0, 0))
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
                p.setFont(QFont("Monospace", 8, QFont.Weight.Bold))
            else:
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
                p.fillRect(self.rect(), QColor(0, 0, 0, 0))
                p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
                p.setFont(QFont("Monospace", 8, QFont.Bold))
            max_lines = max(20, (self.h - 40) // 15)
            y = 20
            for line in get_lines(max_lines, self.w, self.h):
                p.setPen(self.sh)
                for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                    p.drawText(14 + dx, y + dy, line)
                p.setPen(self.fg)
                p.drawText(14, y, line)
                y += 15

    app = QApplication(sys.argv)
    app.beep = lambda: None
    scr = app.primaryScreen().geometry()
    hud = QtHUD(scr.width() // 2, scr.height())
    hud.show()
    apply_x11_props(int(hud.winId()))
    sys.exit(app.exec() if ver == 6 else app.exec_())

try_qt()
'''
        with open(overlay_py, "w", encoding="utf-8") as f:
            f.write(code)

        subprocess.run(["pkill", "-f", "zent_log_overlay.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        disp = os.environ.get("DISPLAY", ":0")
        wdisp = os.environ.get("WAYLAND_DISPLAY", "wayland-0")
        xauth = os.environ.get("XAUTHORITY", "")
        env_vars = f"DISPLAY={disp} WAYLAND_DISPLAY={wdisp} XDG_RUNTIME_DIR=/run/user/{uid}"
        if xauth and os.path.exists(xauth):
            env_vars += f" XAUTHORITY={xauth}"

        subprocess.Popen(
            ["su", sudo_user, "-c", f"{env_vars} nohup python3 {overlay_py} >/dev/null 2>&1 &"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

    def view_logs_menu(self):
        c = self.accent()
        r = COLORS["reset"]
        if not os.path.exists(LOG_PATH):
            self.log("INIT_LOG", "ZentEditor verbose debug log initialized")

        ch = self.tui_select(self.t("sub_log_title"), [
            ("1", self.t("sub_log_1")),
            ("2", self.t("sub_log_2")),
            ("3", self.t("sub_log_3")),
            ("0", self.t("sub_cancel")),
        ])
        if ch == "1":
            print(f"\n{c}--- {LOG_PATH} ---{r}")
            with open(LOG_PATH, "r", encoding="utf-8", errors="ignore") as f:
                print(f.read()[-4500:])
        elif ch == "2":
            src_mode = self.tui_select(self.t("sub_log_title"), [
                ("app", "ZentEditor (zent.log)"),
                ("sys", "System / Kernel (journalctl)"),
                ("0", self.t("sub_cancel")),
            ])
            if src_mode in ("app", "sys"):
                self._launch_overlay_window(mode=src_mode)
                print(f"\n{c}[OK]{r} HUD overlay started.")
        elif ch == "3":
            if not IS_WINDOWS:
                subprocess.run(["pkill", "-f", "zent_log_overlay.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f"\n{c}[OK]{r} HUD overlay stopped.")
    def settings_menu(self):
        while True:
            is_furros = self.distro_info.get("is_furros", False)
            force_furr = self.config.get("force_furros_unstable", False)
            furr_active = not IS_WINDOWS and (is_furros or force_furr)

            opts = [
                ("s1", f"{self.t('s1')} -> [{self.config['language']}]"),
                ("s2", f"{self.t('s2')} -> [{self.config['backup_enabled']}]"),
                ("s3", f"{self.t('s3')} -> [{self.config['show_banner']}]"),
                ("s4", f"{self.t('s4')} -> [{self.config['color_theme']}]"),
                ("s10", f"{self.t('s10')} -> [{self.config.get('bg_theme', 'default')}]"),
            ]
            if furr_active:
                s5_lbl = self.t("s5") if is_furros else f"{self.t('s5')} [UNSTABLE]"
                opts.append(("s5", f"{s5_lbl} -> [{self.config['target_efi_path'][:16]}]"))

            opts.extend([
                ("s6", f"{self.t('s6')} -> [{self.config['wallpaper_dir'][:18]}]"),
                ("s7", f"{self.t('s7')} -> [{self.config.get('custom_decoy_payload', '')[:16]}]"),
                ("s8", f"{self.t('s8')} -> [{self.config.get('experimental_enabled', False)}]"),
            ])
            if not IS_WINDOWS and not is_furros:
                opts.append(("s9", f"{self.t('s9')} -> [{force_furr}]"))
            opts.append(("0", self.t("s0")))

            ch = self.tui_select(self.t("set_title"), opts)
            if ch == "s1":
                self.select_language()
            elif ch == "s2":
                self.config["backup_enabled"] = not self.config["backup_enabled"]
            elif ch == "s3":
                self.config["show_banner"] = not self.config["show_banner"]
            elif ch == "s4":
                themes = ["green", "red", "mono"]
                cur = themes.index(self.config["color_theme"]) if self.config["color_theme"] in themes else 0
                self.config["color_theme"] = themes[(cur + 1) % len(themes)]
            elif ch == "s10":
                bgs = ["default", "blue", "red", "green"]
                cur = bgs.index(self.config.get("bg_theme", "default")) if self.config.get("bg_theme", "default") in bgs else 0
                self.config["bg_theme"] = bgs[(cur + 1) % len(bgs)]
            elif ch == "s5" and furr_active:
                val = input("\nEFI path: ").strip()
                if val:
                    self.config["target_efi_path"] = val
            elif ch == "s6":
                val = input("\nWallpaper dir: ").strip()
                if val:
                    self.config["wallpaper_dir"] = val
            elif ch == "s7":
                val = input("\nDecoy msg: ").strip()
                if val:
                    self.config["custom_decoy_payload"] = val
                    self.log("SETTINGS_UPDATE", "custom_decoy_payload updated")
            elif ch == "s8":
                self.config["experimental_enabled"] = not self.config.get("experimental_enabled", False)
                self.log("SETTINGS_UPDATE", f"experimental_enabled={self.config['experimental_enabled']}")
            elif ch == "s9" and not IS_WINDOWS and not is_furros:
                self.config["force_furros_unstable"] = not force_furr
                self.log("SETTINGS_UPDATE", f"force_furros_unstable={self.config['force_furros_unstable']}")
            elif ch == "0":
                break
            self.save_config()

    def run(self):
        if not self.config.get("language"):
            self.select_language()
        if not self.config.get("wallpaper_dir") or (not IS_WINDOWS and not self.config.get("target_efi_path")):
            self.auto_scan_paths()
        else:
            self.verify_integrity(silent=True)
            self.xp_boot_animation(1.1)

        while True:
            self.distro_info = self.detect_distro()
            is_furros = self.distro_info.get("is_furros", False)
            force_furr = self.config.get("force_furros_unstable", False)
            furr_active = not IS_WINDOWS and (is_furros or force_furr)
            exp_on = self.config.get("experimental_enabled", False)

            keys = []
            if furr_active:
                keys.append("m1")
            keys += ["m2", "m3", "m4", "m5", "m6", "m7", "m8", "m9"]
            if not IS_WINDOWS and shutil.which("pacman"):
                keys.append("m12")
            if exp_on:
                keys.append("m10")
            keys.append("m0")

            opts = []
            for k in keys:
                label = self.t(k)
                if k == "m1" and not is_furros and force_furr:
                    label = f"{label} [UNSTABLE]"
                opts.append((k, label))

            choice = self.tui_select(self.t("menu_title"), opts)

            if choice == "m1":
                self.replace_sprites_menu()
            elif choice == "m2":
                self.live_wallpapers()
            elif choice == "m3":
                self.customize_fastfetch_menu()
            elif choice == "m4":
                self.reboot_to_bootloader()
            elif choice == "m5":
                self.custom_option()
            elif choice == "m6":
                self.settings_menu()
                continue
            elif choice == "m7":
                self.revert_backup()
            elif choice == "m8":
                self.auto_scan_paths()
                self.verify_integrity(silent=False)
            elif choice == "m9":
                self.network_privacy_menu()
            elif choice == "m12":
                self.pacman_manager_menu()
                continue
            elif choice == "m10" and exp_on:
                self.view_logs_menu()
            elif choice in ("m0", "0"):
                os.system("cls" if IS_WINDOWS else "clear")
                break

            input(self.t("enter_cont"))

if __name__ == "__main__":
    ensure_admin()
    ZentEditor().run()
