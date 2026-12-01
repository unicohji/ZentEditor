#!/usr/bin/env python3
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import termios
import time
import tty

VERSION = "v0.23.1"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
LIB_PATH = os.path.join(BASE_DIR, "libzentcore.so")
LOG_PATH = os.path.join(BASE_DIR, "zent.log")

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
    "inv": "\033[7m",
    "reset": "\033[0m"
}

ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def vis_len(s):
    return len(ANSI_RE.sub("", s))


def pad_vis(s, width):
    diff = width - vis_len(s)
    return s + (" " * max(0, diff))


TEXTS = {
    "RU": {
        "welcome": "Добро пожаловать в ZentEditor!",
        "note": "Примечание: делайте бэкапы. Используйте на свой страх и риск.",
        "menu_title": "ГЛАВНОЕ МЕНЮ",
        "m1": "Заменить спрайты (Загрузчик / ОС / Оба сразу)",
        "m2": "Установить живые видео-обои (автоприменение)",
        "m3": "Настройка fastfetch (Арт / Подпись / ОС, Ядро и др.)",
        "m4": "Перезагрузка в загрузчик / Root-режим",
        "m5": "Своя опция (Bash / Python)",
        "m6": "Настройки (Options / config.json)",
        "m7": "Откатить изменения из .bak",
        "m8": "Пересканировать и проверить цельность файлов",
        "m9": "[EXP] Логи отладки (zent.log / Монохромный HUD)",
        "m10": "[EXP] Загрузка в ZentOS [alpha] (Реальное железо)",
        "m0": "Выход (Quit)",
        "prompt": "Выберите пункт: ",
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
        "custom_lang": "Выберите язык выполнения (1 - Bash, 2 - Python): ",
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
        "s7": "Тестовые функции (Verbose HUD / ZentOS [alpha])",
        "s0": "Назад в меню"
    },
    "EN": {
        "welcome": "Welcome to ZentEditor!",
        "note": "Note: Backup your stuff. Use at your own risk.",
        "menu_title": "MAIN MENU",
        "m1": "Replace sprites (Bootloader / OS / Both)",
        "m2": "Set live video wallpaper (auto-apply)",
        "m3": "Customize fastfetch (Logo / Tagline / OS, Kernel, etc.)",
        "m4": "Reboot to Bootloader / Root shell",
        "m5": "Custom option (Bash / Python)",
        "m6": "Settings (Options / config.json)",
        "m7": "Restore from .bak backups",
        "m8": "Rescan & verify file integrity",
        "m9": "[EXP] Debug logs (zent.log / Monochrome HUD)",
        "m10": "[EXP] Boot into ZentOS [alpha] (Real Hardware)",
        "m0": "Exit (Quit)",
        "prompt": "Select option: ",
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
        "custom_lang": "Select runtime (1 - Bash, 2 - Python): ",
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
        "s7": "Experimental features (Verbose HUD / ZentOS [alpha])",
        "s0": "Back to menu"
    },
    "HU": {
        "welcome": "Üdvözli a ZentEditor!",
        "note": "Megjegyzés: Készítsen biztonsági mentést. Saját felelősségre.",
        "menu_title": "FŐMENÜ",
        "m1": "Sprite-ok cseréje (Rendszerbetöltő / OS / Mindkettő)",
        "m2": "Élő videó háttérkép beállítása (automatikus)",
        "m3": "fastfetch testreszabása (Logó / Felirat / OS, Kernel stb.)",
        "m4": "Újraindítás a rendszerbetöltőbe / Root mód",
        "m5": "Egyéni opció (Bash / Python)",
        "m6": "Beállítások (Options / config.json)",
        "m7": "Visszaállítás .bak mentésekből",
        "m8": "Fájlok épségének ellenőrzése",
        "m9": "[EXP] Hibakeresési naplók (zent.log / Monokróm HUD)",
        "m10": "[EXP] Indítás a ZentOS [alpha] rendszerbe (Valódi hardver)",
        "m0": "Kilépés (Quit)",
        "prompt": "Válasszon menüpontot: ",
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
        "custom_lang": "Futtatási környezet (1 - Bash, 2 - Python): ",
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
        "s7": "Tesztfunkciók engedélyezése (Verbose HUD / ZentOS [alpha])",
        "s0": "Vissza a főmenübe"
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
            "backup_enabled": True,
            "show_banner": True,
            "color_theme": "green",
            "experimental_enabled": False,
            "integrity_hashes": {}
        }
        self.integrity_ok = True
        self.integrity_report = []
        self.load_config()
        self.lib = None
        if os.path.exists(LIB_PATH):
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

        required = {
            "zent_editor.py": os.path.join(BASE_DIR, "zent_editor.py"),
            "zent.sh": os.path.join(BASE_DIR, "zent.sh"),
            "core.c": os.path.join(BASE_DIR, "core.c"),
            "libzentcore.so": LIB_PATH,
            "ascii-art.txt": BANNER_PATH,
        }
        saved_hashes = self.config.get("integrity_hashes", {})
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

        efi_p = self.config.get("target_efi_path", "")
        if efi_p and os.path.exists(efi_p) and os.path.getsize(efi_p) > 0:
            eh = self._sha256(efi_p)
            report.append(("furrboot.efi", "OK", eh[:12]))
            self.log("INTEGRITY_CHECK: furrboot.efi [OK]", f"sha256={eh[:16]}... size={os.path.getsize(efi_p)}B")
        else:
            all_ok = False
            report.append(("furrboot.efi", "NOT_FOUND", ""))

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
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                ch2 = sys.stdin.read(1)
                if ch2 == "[":
                    ch3 = sys.stdin.read(1)
                    if ch3 == "A":
                        return "UP"
                    elif ch3 == "B":
                        return "DOWN"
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
        w = COLORS["mono"]
        inv = COLORS["inv"]
        r = COLORS["reset"]

        while True:
            body = [f"{w}=== {header_title} ==={r}"]
            for i, (_, label) in enumerate(options):
                if i == idx:
                    body.append(f" {inv} > {label} {r}")
                else:
                    body.append(f"   {label}")

            self.render_tui(body, xp_bar=xp_bar)
            key = self.read_key()
            if key == "UP":
                idx = (idx - 1) % len(options)
            elif key == "DOWN":
                idx = (idx + 1) % len(options)
            elif key == "ENTER":
                return options[idx][0]
            elif key == "ESC":
                return "0"

    def render_tui(self, body_lines=None, xp_bar="[██████████]"):
        os.system("clear")
        c = self.accent()
        w = COLORS["mono"]
        g = COLORS["green"]
        rd = COLORS["red"]
        r = COLORS["reset"]

        W = 84
        left_w = 54
        right_w = W - left_w - 3

        title = f"[ZentEditor - Version {VERSION} // by Zent]"
        top_border = f"{c}┌{'─' * (W - len(title) - 3)}{w}{title}{c}─┐{r}"
        print(top_border)

        efi_p = self.config.get("target_efi_path", "N/A")
        efi_ok = os.path.exists(efi_p)
        int_badge = f"{g}INT:OK{r}" if self.integrity_ok else f"{rd}INT:WARN{r}"
        bak_badge = f"{g}BAK:ON{r}" if self.config.get("backup_enabled", True) else f"{rd}BAK:OFF{r}"
        exp_badge = f"{g}EXP:ON{r}" if self.config.get("experimental_enabled", False) else f"{w}EXP:OFF{r}"

        left_rows = [
            f"{w}{self.t('welcome')}{r}",
            f"BOOT: {c}{xp_bar}{r}  {int_badge}",
            f"EFI : {efi_p[:38]} {g}[OK]{r}" if efi_ok else f"EFI : {efi_p[:38]} {rd}[MISS]{r}",
            f"SYS : {w}ROOT{r} | {bak_badge} | {exp_badge} | {c}{self.config.get('language') or 'RU'}{r}",
            f"{c}{'─' * left_w}{r}",
        ]
        if body_lines:
            left_rows.extend(body_lines)

        left_rows.extend([
            "",
            f"{w}With <3 from Zent // FurrOS Modding Suite{r}",
            f"{COLORS['dim']}{self.t('note')}{r}",
        ])

        art_lines = []
        if self.config.get("show_banner", True) and os.path.exists(BANNER_PATH):
            with open(BANNER_PATH, "r", encoding="utf-8") as f:
                art_lines = f.read().splitlines()

        total_rows = max(len(left_rows), len(art_lines) + 2)
        for i in range(total_rows):
            l_txt = left_rows[i] if i < len(left_rows) else ""
            if i < len(art_lines):
                r_txt = f"{c}{art_lines[i][:right_w]}{r}"
            elif i == total_rows - 2:
                r_txt = pad_vis(f"{w}@unicohji{r}", right_w)
            elif i == total_rows - 1:
                r_txt = f"{c}://github.com{r}"[:right_w + 12]
            else:
                r_txt = ""

            l_col = pad_vis(l_txt, left_w)
            r_col = pad_vis(r_txt, right_w)
            print(f"{c}│{r} {l_col} {r_col} {c}│{r}")

        print(f"{c}├{'─' * W}┤{r}")
        bar = (
            f"  [ {c}↑/↓{r} Move ]   "
            f"[ {c}Enter{r} Select ]   "
            f"[ {c}Esc/Q{r} Back / Quit ]"
        )
        print(f"{c}│{r}{pad_vis(bar, W)}{c}│{r}")
        print(f"{c}└{'─' * W}┘{r}")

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
        ]:
            if os.path.isdir(candidate):
                wall_found = candidate
                break

        self.config["target_efi_path"] = efi_found or "/boot/efi/EFI/FurrOS/furrboot.efi"
        self.config["wallpaper_dir"] = wall_found or "/usr/share/backgrounds/furros"
        self.save_config()
        self.verify_integrity(silent=True)
        self.log("SCAN_AND_VERIFY", f"EFI={self.config['target_efi_path']} | INTEGRITY={self.integrity_ok}")

    def make_backup(self, path):
        if self.config.get("backup_enabled", True) and os.path.exists(path):
            bak = path + ".bak"
            if not os.path.exists(bak):
                shutil.copy2(path, bak)
                self.log("BACKUP_CREATED", f"{path} -> {bak} ({os.path.getsize(bak)}B)")
                print(f"{self.accent()}{self.t('backup_ok')} {bak}{COLORS['reset']}")
    def _apply_efi_patch(self, img_path):
        c = self.accent()
        r = COLORS["reset"]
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
        slot_opts.append(("0", "Cancel"))
        sel = self.tui_select("SELECT FURRBOOT SLOT", slot_opts)
        if sel == "0":
            return

        label, offset, max_size, scale_res = slots[int(sel)]
        efi_path = self.config["target_efi_path"]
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
        dirs = {
            "1": ["/usr/share/furros/lapa"],
            "2": ["/usr/share/furros/mascot"],
            "3": ["/usr/share/furros/pixie"],
            "4": ["/usr/share/furros/lapa", "/usr/share/furros/mascot", "/usr/share/furros/pixie"],
        }

        pack_opts = [
            ("1", "Lapa (/usr/share/furros/lapa)"),
            ("2", "Mascot / Danyok (/usr/share/furros/mascot)"),
            ("3", "Pixie (/usr/share/furros/pixie)"),
            ("4", "ALL packs at once"),
            ("0", "Cancel"),
        ]
        choice = self.tui_select("SELECT OS SPRITE PACK", pack_opts)
        if choice not in dirs:
            return

        all_pngs = []
        for folder in dirs[choice]:
            if os.path.isdir(folder):
                for fn in sorted(os.listdir(folder)):
                    if fn.lower().endswith(".png"):
                        all_pngs.append(os.path.join(folder, fn))

        if not all_pngs:
            print(f"{COLORS['red']}[!] No PNG sprites found in selected pack.{r}")
            return

        target_files = all_pngs
        if choice != "4":
            file_opts = [("ALL", f"Replace ALL sprites ({len(all_pngs)} files)")]
            for i, fp in enumerate(all_pngs):
                file_opts.append((str(i), os.path.basename(fp)))
            file_opts.append(("0", "Cancel"))

            fsel = self.tui_select("SELECT SPECIFIC SPRITE OR ALL", file_opts)
            if fsel == "0":
                return
            if fsel != "ALL":
                target_files = [all_pngs[int(fsel)]]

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
            print(f"{c}[OK]{r} OS Sprite replaced: {target_png}")

        if replaced > 0:
            self.config["modified_fetch_files"] = mod_list
            self.save_config()

    def replace_sprites_menu(self):
        r = COLORS["reset"]
        mode = self.tui_select("REPLACE SPRITES TARGET", [
            ("1", "Bootloader only (FurrBoot EFI)"),
            ("2", "OS UI sprites only (Lapa / Mascot / Pixie)"),
            ("3", "BOTH (Bootloader + OS UI sprites)"),
            ("0", "Cancel"),
        ])
        if mode not in ["1", "2", "3"]:
            return

        img_path = input(f"\n{self.t('efi_ask')}").strip()
        if not os.path.exists(img_path):
            print(f"{COLORS['red']}[!] File not found: {img_path}{r}")
            return

        if mode in ["1", "3"]:
            self._apply_efi_patch(img_path)
        if mode in ["2", "3"]:
            self._apply_os_sprites(img_path)
    def _apply_kde_video_wallpaper(self, video_path):
        sudo_user = os.environ.get("SUDO_USER") or "zent"
        user_home = f"/home/{sudo_user}"
        rc_path = os.path.join(user_home, ".config", "plasma-org.kde.plasma.desktop-appletsrc")
        if not os.path.exists(rc_path):
            return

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
            uid = subprocess.check_output(["id", "-u", sudo_user]).decode().strip()
            env_cmd = f"DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{uid}/bus DISPLAY=:0 WAYLAND_DISPLAY=wayland-0"
            subprocess.run(
                ["su", sudo_user, "-c", f"{env_cmd} kquitapp6 plasmashell || kquitapp5 plasmashell; nohup plasmashell >/dev/null 2>&1 &"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            self.log("WALLPAPER_APPLIED", f"video={video_path} user={sudo_user}")

    def live_wallpapers(self):
        src = input(f"\n{self.t('vid_ask')}").strip()
        if not os.path.exists(src):
            print(f"{COLORS['red']}[!] File not found: {src}{COLORS['reset']}")
            return
        os.makedirs(self.config["wallpaper_dir"], exist_ok=True)
        out_path = os.path.join(self.config["wallpaper_dir"], "zent_live.mp4")
        self.make_backup(out_path)
        cmd = [
            "ffmpeg", "-y", "-i", src,
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease",
            "-r", "30", "-an", "-movflags", "+faststart", out_path
        ]
        subprocess.run(cmd)
        self._apply_kde_video_wallpaper(out_path)
        print(f"{self.accent()}{self.t('vid_ok')} -> {out_path}{COLORS['reset']}")

    def _get_fastfetch_files(self):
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
            if not os.path.exists(base):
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
        target_logo = "/usr/share/furros/logo.txt"

        presets = []
        if os.path.isdir(ASSETS_DIR):
            for fn in sorted(os.listdir(ASSETS_DIR)):
                if fn.lower().endswith(".txt"):
                    presets.append(os.path.join(ASSETS_DIR, fn))

        src = ""
        if presets:
            logo_opts = [(str(i), os.path.basename(p)) for i, p in enumerate(presets)]
            logo_opts.append(("manual", "Enter custom path manually"))
            logo_opts.append(("0", "Cancel"))
            sel = self.tui_select("SELECT ASCII LOGO", logo_opts)
            if sel == "0":
                return
            if sel != "manual":
                src = presets[int(sel)]

        if not src:
            src = input(f"\n{self.t('logo_ask')}").strip()

        if not os.path.exists(src):
            print(f"{COLORS['red']}[!] File not found: {src}{r}")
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

        # Если у модуля уже есть "format" — меняем его; если модуль записан строкой ("os") или объектом без "format" — подменяем на {"type": mod_type, "format": new_val}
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
            print(f"{COLORS['red']}[!] Module '{mod_type}' not found in fastfetch configs.{r}")

    def customize_fastfetch_menu(self):
        choice = self.tui_select("CUSTOMIZE FASTFETCH", [
            ("logo", "ASCII Logo (/usr/share/furros/logo.txt)"),
            ("custom", "Tagline / Custom text (custom)"),
            ("os", "OS Name (os — e.g. ZentOS 1.0 x86_64)"),
            ("kernel", "Kernel Version (kernel — e.g. Linux 7.3.6-zent)"),
            ("shell", "Shell Name (shell — e.g. zentsh 5.3)"),
            ("terminal", "Terminal Name (terminal)"),
            ("de", "Desktop Environment (de — e.g. ZentDE 6)"),
            ("wm", "Window Manager (wm)"),
            ("cpu", "CPU Model (cpu)"),
            ("gpu", "GPU Model (gpu)"),
            ("memory", "Memory / RAM display (memory)"),
            ("disk", "Disk display (disk)"),
            ("0", "Back to main menu"),
        ])
        if choice == "0":
            return
        if choice == "logo":
            self._patch_fastfetch_logo()
        else:
            self._patch_fastfetch_module(choice)
    def reboot_to_bootloader(self):
        sub = self.tui_select("REBOOT / RESCUE MODE", [
            ("1", "Reboot -> UEFI / Bootloader menu (firmware-setup)"),
            ("2", "Reboot -> Normal reboot (to FurrBoot)"),
            ("3", "Switch -> Root Rescue Shell (systemd rescue.target)"),
            ("0", "Cancel"),
        ])
        if sub == "1":
            self.log("SYSTEM_REBOOT", "target=UEFI_firmware_setup")
            subprocess.run(["systemctl", "reboot", "--firmware-setup"])
        elif sub == "2":
            self.log("SYSTEM_REBOOT", "target=normal_furrboot")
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
        self.log("CUSTOM_EXEC", f"runtime={'Python' if rt == '2' else 'Bash'} bytes={len(code)}")
        if rt == "2":
            exec(code, {"config": self.config})
        else:
            subprocess.run(["bash", "-c", code])

    def find_all_backups(self):
        found = set()
        sudo_user = os.environ.get("SUDO_USER") or "zent"
        for fixed in [
            self.config.get("target_efi_path", ""),
            "/usr/share/furros/logo.txt",
            "/etc/issue",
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
            "/usr/share/backgrounds/furros",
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

        print(f"\n{c}Found .bak backup files ({len(baks)}):{r}")
        for idx, b in enumerate(baks, 1):
            print(f"  {idx}. {b} -> {b[:-4]}")

        confirm = input("\nRestore ALL found backups? (y/n): ").strip().lower()
        if confirm not in ["y", "yes", "д", "да"]:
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
                print(f"{COLORS['red']}[!] Failed to restore {orig}: {e}{r}")

        if restored > 0:
            self.config["fetch_tagline"] = "good dogs only"
            self.config["modified_fetch_files"] = []
            self.save_config()
    def _launch_overlay_window(self, mode="app"):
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
                p.setCompositionMode(QPainter.CompositionMode_Source)
                p.fillRect(self.rect(), QColor(0, 0, 0, 0))
                p.setCompositionMode(QPainter.CompositionMode_SourceOver)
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

        ch = self.tui_select("VERBOSE DEBUG LOGS", [
            ("1", f"Read verbose log file in terminal ({os.path.basename(LOG_PATH)})"),
            ("2", "Launch silent monochrome HUD overlay (Left 50% screen)"),
            ("3", "Stop active HUD overlay"),
            ("0", "Cancel"),
        ])
        if ch == "1":
            print(f"\n{c}--- {LOG_PATH} ---{r}")
            with open(LOG_PATH, "r", encoding="utf-8", errors="ignore") as f:
                print(f.read()[-4500:])
        elif ch == "2":
            src_mode = self.tui_select("SELECT HUD LOG SOURCE", [
                ("app", "ZentEditor Software Logs (zent.log)"),
                ("sys", "Full System & Kernel Logs (journalctl)"),
                ("0", "Cancel"),
            ])
            if src_mode in ("app", "sys"):
                self._launch_overlay_window(mode=src_mode)
                label = "System & Kernel" if src_mode == "sys" else "ZentEditor"
                print(f"\n{c}[OK]{r} Silent {label} Verbose HUD launched on left half of screen!")
        elif ch == "3":
            subprocess.run(["pkill", "-f", "zent_log_overlay.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f"\n{c}[OK]{r} Verbose HUD overlay stopped.")
    def boot_debug_os(self):
        c = self.accent()
        w = COLORS["mono"]
        r = COLORS["reset"]

        src_iso = ""
        src_efi = ""
        if os.path.isdir(ASSETS_DIR):
            for fn in sorted(os.listdir(ASSETS_DIR)):
                low = fn.lower()
                if low.endswith(".iso") and not src_iso:
                    src_iso = os.path.join(ASSETS_DIR, fn)
                elif low.endswith(".efi") and not src_efi:
                    src_efi = os.path.join(ASSETS_DIR, fn)

        self.log("ZENTOS_HW_PROBE", f"iso={src_iso or 'NONE'} | efi={src_efi or 'NONE'}")

        opts = []
        if src_iso:
            opts.append(("hw_iso", f"Deploy & Reboot into {os.path.basename(src_iso)} (Real Hardware)"))
        if src_efi:
            opts.append(("hw_efi", f"Deploy & Reboot into {os.path.basename(src_efi)} (Real Hardware)"))
        opts.append(("shell", "Launch minimal alpha root shell preview (BusyBox / sh)"))
        opts.append(("0", "Back to main menu"))

        sub = self.tui_select("ZENTOS [ALPHA] :: REAL HARDWARE BOOT", opts)
        if sub == "0":
            return

        if sub == "shell":
            self.log("ZENTOS_SHELL", "entering minimal alpha root environment")
            os.system("clear")
            print(f"{c}======================================================{r}")
            print(f"{w}  ZentOS [alpha] — Minimal Root Environment{r}")
            print(f"{c}  Kernel: {os.uname().release} | Arch: {os.uname().machine} | UID: 0 (root){r}")
            print(f"{c}======================================================{r}")
            print(f"{w}Type 'exit' to return to ZentEditor.{r}\n")
            shell = "/bin/busybox" if os.path.exists("/bin/busybox") else "/bin/sh"
            env = os.environ.copy()
            env["PS1"] = "\\[\\033[1;32m\\][zentos@alpha ~]# \\[\\033[0m\\]"
            subprocess.run([shell, "sh"] if shell == "/bin/busybox" else [shell], env=env)
            return

        target_dir = "/boot/efi/EFI/ZentOS"
        target_efi = os.path.join(target_dir, "zentos.efi")
        os.makedirs(target_dir, exist_ok=True)

        try:
            if sub == "hw_efi" and src_efi:
                shutil.copy2(src_efi, target_efi)
                self.log("ZENTOS_DEPLOYED", f"efi={src_efi} -> {target_efi}")

            elif sub == "hw_iso" and src_iso:
                target_iso = os.path.join(target_dir, "zentos.iso")
                print(f"\n{c}[1/3]{r} Copying {os.path.basename(src_iso)} to EFI partition...")
                shutil.copy2(src_iso, target_iso)
                self.log("ZENTOS_ISO_COPIED", f"{src_iso} -> {target_iso} ({os.path.getsize(target_iso)}B)")

                print(f"{c}[2/3]{r} Building UEFI ISO chainloader (zentos.efi)...")
                grub_cfg = "/tmp/zentos_grub.cfg"
                with open(grub_cfg, "w", encoding="utf-8") as gf:
                    gf.write(
                        'set timeout=0\n'
                        'set default=0\n'
                        'menuentry "ZentOS [alpha]" {\n'
                        '    search --no-floppy --file --set=root /EFI/ZentOS/zentos.iso\n'
                        '    loopback loop ($root)/EFI/ZentOS/zentos.iso\n'
                        '    set root=(loop)\n'
                        '    chainloader +1\n'
                        '    boot\n'
                        '}\n'
                    )

                if shutil.which("grub-mkstandalone"):
                    subprocess.run([
                        "grub-mkstandalone", "-O", "x86_64-efi",
                        "-o", target_efi,
                        f"boot/grub/grub.cfg={grub_cfg}"
                    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    self.log("ZENTOS_EFI_BUILT", f"grub-mkstandalone -> {target_efi}")
                else:
                    print(f"{COLORS['red']}[!] grub-mkstandalone not found. Install 'grub' package: sudo pacman -S grub{r}")
                    return

            print(f"{c}[3/3]{r} Registering UEFI BootNext entry & rebooting...")
            dev = subprocess.check_output(["findmnt", "-n", "-o", "SOURCE", "/boot/efi"]).decode().strip()
            m = re.match(r"^(/dev/(?:nvme\d+n\d+|mmcblk\d+|sd[a-z]+|vd[a-z]+))p?(\d+)$", dev)
            if m:
                disk, part = m.group(1), m.group(2)
                subprocess.run([
                    "efibootmgr", "--create",
                    "--disk", disk, "--part", part,
                    "--label", "ZentOS [alpha]",
                    "--loader", "\\EFI\\ZentOS\\zentos.efi"
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                boot_out = subprocess.check_output(["efibootmgr"]).decode("utf-8", errors="ignore")
                bm = re.search(r"Boot([0-9A-Fa-f]{4})\*?\s+ZentOS \[alpha\]", boot_out)
                if bm:
                    boot_num = bm.group(1)
                    subprocess.run(["efibootmgr", "--bootnext", boot_num], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    self.log("UEFI_BOOTNEXT_SET", f"Boot{boot_num} -> ZentOS [alpha]")

            print(f"{c}[REBOOT]{r} Rebooting hardware into ZentOS [alpha] now...")
            time.sleep(1.5)
            subprocess.run(["reboot"])

        except Exception as e:
            self.log("ZENTOS_HW_ERR", str(e))
            print(f"{COLORS['red']}[!] Hardware boot setup failed: {e}{r}")
    def settings_menu(self):
        while True:
            opts = [
                ("s1", f"{self.t('s1')} -> [{self.config['language']}]"),
                ("s2", f"{self.t('s2')} -> [{self.config['backup_enabled']}]"),
                ("s3", f"{self.t('s3')} -> [{self.config['show_banner']}]"),
                ("s4", f"{self.t('s4')} -> [{self.config['color_theme']}]"),
                ("s5", f"{self.t('s5')} -> [{self.config['target_efi_path'][:18]}]"),
                ("s6", f"{self.t('s6')} -> [{self.config['wallpaper_dir'][:18]}]"),
                ("s7", f"{self.t('s7')} -> [{self.config.get('experimental_enabled', False)}]"),
                ("0", self.t("s0")),
            ]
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
            elif ch == "s5":
                val = input("\nEFI path: ").strip()
                if val:
                    self.config["target_efi_path"] = val
            elif ch == "s6":
                val = input("\nWallpaper dir: ").strip()
                if val:
                    self.config["wallpaper_dir"] = val
            elif ch == "s7":
                self.config["experimental_enabled"] = not self.config.get("experimental_enabled", False)
                self.log("SETTINGS_UPDATE", f"experimental_enabled={self.config['experimental_enabled']}")
            elif ch == "0":
                break
            self.save_config()
    def run(self):
        if not self.config.get("language"):
            self.select_language()
        if not self.config.get("target_efi_path") or not self.config.get("wallpaper_dir"):
            self.auto_scan_paths()
        else:
            self.verify_integrity(silent=True)
            self.xp_boot_animation(1.1)

        while True:
            exp_on = self.config.get("experimental_enabled", False)
            keys = ["m1", "m2", "m3", "m4", "m5", "m6", "m7", "m8"]
            if exp_on:
                keys += ["m9", "m10"]
            keys.append("m0")

            opts = [(k, self.t(k)) for k in keys]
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
            elif choice == "m9" and exp_on:
                self.view_logs_menu()
            elif choice == "m10" and exp_on:
                self.boot_debug_os()
            elif choice in ("m0", "0"):
                os.system("clear")
                break

            input(self.t("enter_cont"))


if __name__ == "__main__":
    ZentEditor().run()
