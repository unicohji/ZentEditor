#!/usr/bin/env python3
import ctypes
import json
import os
import re
import shutil
import subprocess
import time

VERSION = "v0.20.1"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
BANNER_PATH = os.path.join(BASE_DIR, "ascii-art.txt")
LIB_PATH = os.path.join(BASE_DIR, "libzentcore.so")

COLORS = {
    "green": "\033[1;32m",
    "red": "\033[1;31m",
    "mono": "\033[1;37m",
    "reset": "\033[0m"
}

TEXTS = {
    "RU": {
        "scan_title": "Автосканирование системных директорий...",
        "found": "[НАЙДЕНО]",
        "not_found": "[НЕ НАЙДЕНО]",
        "menu_title": "ГЛАВНОЕ МЕНЮ",
        "m1": "1. Заменить спрайты (Загрузчик / ОС / Оба сразу)",
        "m2": "2. Установить живые видео-обои (с автоприменением)",
        "m3": "3. Сменить ASCII-логотип fastfetch (/usr/share/furros/logo.txt)",
        "m4": "4. Изменить подпись в fastfetch / neofetch",
        "m5": "5. Перезагрузка в загрузчик / Root-режим",
        "m6": "6. Своя опция (Bash / Python)",
        "m7": "7. Настройки (config.json)",
        "m8": "8. Откатить изменения из .bak",
        "m9": "9. Пересканировать директории",
        "m0": "0. Выход",
        "prompt": "Выберите пункт: ",
        "invalid": "Неверный ввод.",
        "enter_cont": "\nНажмите Enter, чтобы продолжить...",
        "efi_ask": "Путь к новому файлу спрайта (.png / .jpg / .qoi): ",
        "backup_ok": "[BACKUP] Создана резервная копия:",
        "patch_ok": "[OK] Ресурс успешно обновлён через libzentcore.so!",
        "patch_err": "[ОШИБКА] Не удалось применить патч (код:",
        "vid_ask": "Путь к исходному видеофайлу (.mp4 / .webm / .mkv): ",
        "vid_ok": "[OK] Видео перекодировано и применено на рабочий стол!",
        "logo_ask": "Путь к новому ASCII-файлу (.txt): ",
        "logo_ok": "[OK] ASCII-логотип обновлён ->",
        "fetch_cur": "Текущая подпись:",
        "fetch_ask": "Новая подпись: ",
        "fetch_ok": "[OK] Подпись обновлена в:",
        "fetch_no": "[!] Строка не найдена в конфигах fastfetch.",
        "custom_lang": "Выберите язык выполнения (1 - Bash, 2 - Python): ",
        "custom_code": "Введите команду или код (введите END на новой строке для запуска):",
        "revert_ok": "[OK] Восстановлено из .bak:",
        "revert_no": "[!] Резервные копии .bak не найдены.",
        "set_title": "НАСТРОЙКИ",
        "s1": "1. Язык интерфейса (RU / EN / HU)",
        "s2": "2. Авто-бэкап (.bak) перед правкой",
        "s3": "3. Отображать ASCII-логотип",
        "s4": "4. Цветовая схема (green / red / mono)",
        "s5": "5. Изменить путь к furrboot.efi вручную",
        "s6": "6. Изменить папку живых обоев вручную",
        "s0": "0. Назад в меню"
    },
    "EN": {
        "scan_title": "Scanning system directories...",
        "found": "[FOUND]",
        "not_found": "[NOT FOUND]",
        "menu_title": "MAIN MENU",
        "m1": "1. Replace sprites (Bootloader / OS / Both)",
        "m2": "2. Set live video wallpaper (auto-apply)",
        "m3": "3. Change fastfetch ASCII logo (/usr/share/furros/logo.txt)",
        "m4": "4. Change fastfetch / neofetch tagline",
        "m5": "5. Reboot to Bootloader / Root shell",
        "m6": "6. Custom option (Bash / Python)",
        "m7": "7. Settings (config.json)",
        "m8": "8. Restore from .bak backups",
        "m9": "9. Rescan directories",
        "m0": "0. Exit",
        "prompt": "Select option: ",
        "invalid": "Invalid input.",
        "enter_cont": "\nPress Enter to continue...",
        "efi_ask": "Path to new sprite file (.png / .jpg / .qoi): ",
        "backup_ok": "[BACKUP] Backup created:",
        "patch_ok": "[OK] Asset patched via libzentcore.so!",
        "patch_err": "[ERROR] Patch failed (code:",
        "vid_ask": "Path to source video file (.mp4 / .webm / .mkv): ",
        "vid_ok": "[OK] Video transcoded and applied to desktop!",
        "logo_ask": "Path to new ASCII file (.txt): ",
        "logo_ok": "[OK] ASCII logo updated ->",
        "fetch_cur": "Current tagline:",
        "fetch_ask": "New tagline: ",
        "fetch_ok": "[OK] Tagline updated in:",
        "fetch_no": "[!] Tagline not found in fastfetch configs.",
        "custom_lang": "Select runtime (1 - Bash, 2 - Python): ",
        "custom_code": "Enter command or script (type END on a new line to execute):",
        "revert_ok": "[OK] Restored from .bak:",
        "revert_no": "[!] No .bak backups found.",
        "set_title": "SETTINGS",
        "s1": "1. Interface language (RU / EN / HU)",
        "s2": "2. Auto-backup (.bak) before patching",
        "s3": "3. Show ASCII banner",
        "s4": "4. Color theme (green / red / mono)",
        "s5": "5. Set furrboot.efi path manually",
        "s6": "6. Set wallpaper directory manually",
        "s0": "0. Back to menu"
    },
    "HU": {
        "scan_title": "Rendszerkönyvtárak vizsgálata...",
        "found": "[MEGTALÁLVA]",
        "not_found": "[NEM TALÁLHATÓ]",
        "menu_title": "FŐMENÜ",
        "m1": "1. Sprite-ok cseréje (Rendszerbetöltő / OS / Mindkettő)",
        "m2": "2. Élő videó háttérkép beállítása (automatikus)",
        "m3": "3. fastfetch ASCII logó cseréje (/usr/share/furros/logo.txt)",
        "m4": "4. fastfetch / neofetch felirat módosítása",
        "m5": "5. Újraindítás a rendszerbetöltőbe / Root mód",
        "m6": "6. Egyéni opció (Bash / Python)",
        "m7": "7. Beállítások (config.json)",
        "m8": "8. Visszaállítás .bak mentésekből",
        "m9": "9. Könyvtárak újrakeresése",
        "m0": "0. Kilépés",
        "prompt": "Válasszon menüpontot: ",
        "invalid": "Érvénytelen bevitel.",
        "enter_cont": "\nNyomjon Entert a folytatáshoz...",
        "efi_ask": "Új sprite fájl elérési útja (.png / .jpg / .qoi): ",
        "backup_ok": "[BACKUP] Biztonsági mentés létrehozva:",
        "patch_ok": "[OK] Erőforrás frissítve a libzentcore.so segítségével!",
        "patch_err": "[HIBA] A módosítás sikertelen (kód:",
        "vid_ask": "Forrásvideó elérési útja (.mp4 / .webm / .mkv): ",
        "vid_ok": "[OK] Videó átkódolva és beállítva háttérképként!",
        "logo_ask": "Új ASCII fájl elérési útja (.txt): ",
        "logo_ok": "[OK] ASCII logó frissítve ->",
        "fetch_cur": "Jelenlegi felirat:",
        "fetch_ask": "Új felirat: ",
        "fetch_ok": "[OK] Felirat frissítve itt:",
        "fetch_no": "[!] A felirat nem található a konfigurációkban.",
        "custom_lang": "Futtatási környezet (1 - Bash, 2 - Python): ",
        "custom_code": "Írja be a parancsot vagy kódot (új sorban END a futtatáshoz):",
        "revert_ok": "[OK] Visszaállítva a .bak mentésből:",
        "revert_no": "[!] Nem találhatók .bak biztonsági mentések.",
        "set_title": "BEÁLLÍTÁSOK",
        "s1": "1. Felület nyelve (RU / EN / HU)",
        "s2": "2. Automatikus .bak mentés",
        "s3": "3. ASCII logó megjelenítése",
        "s4": "4. Színséma (green / red / mono)",
        "s5": "5. furrboot.efi útvonal kézi megadása",
        "s6": "6. Háttérkép mappa kézi megadása",
        "s0": "0. Vissza a főmenübe"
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
            "color_theme": "green"
        }
        self.load_config()
        self.lib = None
        if os.path.exists(LIB_PATH):
            self.lib = ctypes.CDLL(LIB_PATH)
            self.lib.patch_qoi_slot.argtypes = [
                ctypes.c_char_p,
                ctypes.c_long,
                ctypes.c_size_t,
                ctypes.c_char_p,
                ctypes.c_size_t,
            ]
            self.lib.patch_qoi_slot.restype = ctypes.c_int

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

    def render_header(self, xp_bar="[░░░░░░░░░░]"):
        os.system("clear")
        c = self.accent()
        w = COLORS["mono"]
        r = COLORS["reset"]
        version_tag = f"{w}[ZentEditor {VERSION}]{r}"
        xp_tag = f"{c}{xp_bar}{r}"

        if self.config.get("show_banner", True) and os.path.exists(BANNER_PATH):
            with open(BANNER_PATH, "r", encoding="utf-8") as f:
                raw_lines = f.read().splitlines()
            out = []
            for idx, line in enumerate(raw_lines):
                if idx == 0:
                    out.append(f"{c}{line}{r}    {version_tag}")
                elif idx == 1:
                    out.append(f"{c}{line}{r}    {xp_tag}")
                else:
                    out.append(f"{c}{line}{r}")
            print("\n".join(out))
        else:
            print(f"{c}:: ZENTEDITOR ::{r}    {version_tag}\n{' ' * 20}{xp_tag}")
        print("-" * 56)

    def xp_boot_animation(self, duration=1.5):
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
            self.render_header(frames[idx % len(frames)])
            idx += 1
            time.sleep(0.12)
        self.render_header("[██████████]")

    def t(self, key):
        lang = self.config.get("language") or "RU"
        return TEXTS.get(lang, TEXTS["RU"]).get(key, key)

    def select_language(self):
        self.render_header("[██████████]")
        print("Select language / Выберите язык / Válasszon nyelvet:\n")
        print("1. Русский (RU)")
        print("2. English (EN)")
        print("3. Magyar (HU)")
        choice = input("\n> ").strip()
        self.config["language"] = {"1": "RU", "2": "EN", "3": "HU"}.get(choice, "RU")
        self.save_config()

    def auto_scan_paths(self):
        self.xp_boot_animation(1.2)
        print(f"{self.accent()}{self.t('scan_title')}{COLORS['reset']}\n")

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

        print(f"FurrBoot EFI : {self.t('found') if efi_found else self.t('not_found')} -> {self.config['target_efi_path']}")
        print(f"Wallpapers   : {self.t('found') if wall_found else self.t('not_found')} -> {self.config['wallpaper_dir']}")
        time.sleep(1.3)

    def make_backup(self, path):
        if self.config.get("backup_enabled", True) and os.path.exists(path):
            bak = path + ".bak"
            if not os.path.exists(bak):
                shutil.copy2(path, bak)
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

        print(f"\n{c}Select FurrBoot sprite slot:{r}")
        for idx, (label, off, sz, _) in enumerate(slots, 1):
            print(f"{idx}. {label} [{hex(off)} | max {sz // 1024} KB]")
        sel = input(f"\n{self.t('prompt')}").strip()
        if sel not in ["1", "2", "3", "4", "5", "6", "7"]:
            return

        label, offset, max_size, scale_res = slots[int(sel) - 1]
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
            print(f"{c}{self.t('patch_ok')} ({label}, {len(new_bytes)} bytes){r}")
        elif res == -3:
            print(f"{COLORS['red']}[!] Image too large ({len(new_bytes)} > {max_size} bytes).{r}")
        else:
            print(f"{COLORS['red']}{self.t('patch_err')} {res}){r}")

    def _apply_os_sprites(self, img_path):
        c = self.accent()
        r = COLORS["reset"]
        dirs = {
            "1": ["/usr/share/furros/lapa"],
            "2": ["/usr/share/furros/mascot"],
            "3": ["/usr/share/furros/pixie"],
            "4": ["/usr/share/furros/lapa", "/usr/share/furros/mascot", "/usr/share/furros/pixie"],
        }

        print(f"\n{c}Select target OS sprite pack:{r}")
        print("1. Lapa (/usr/share/furros/lapa)")
        print("2. Mascot / Danyok (/usr/share/furros/mascot)")
        print("3. Pixie (/usr/share/furros/pixie)")
        print("4. ALL packs at once")
        choice = input(f"\n{self.t('prompt')}").strip()
        if choice not in dirs:
            return

        replaced = 0
        mod_list = self.config.get("modified_fetch_files", [])

        for folder in dirs[choice]:
            if not os.path.isdir(folder):
                continue
            for fn in os.listdir(folder):
                if not fn.lower().endswith(".png"):
                    continue
                target_png = os.path.join(folder, fn)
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
                print(f"{c}[OK]{r} OS Sprite replaced: {target_png}")

        if replaced > 0:
            self.config["modified_fetch_files"] = mod_list
            self.save_config()

    def replace_sprites_menu(self):
        c = self.accent()
        r = COLORS["reset"]
        print(f"\n{c}1.{r} Bootloader only (FurrBoot EFI)")
        print(f"{c}2.{r} OS UI sprites only (Lapa / Mascot / Pixie)")
        print(f"{c}3.{r} BOTH (Bootloader + OS UI sprites)")
        print(f"{c}0.{r} Cancel")
        mode = input(f"\n{self.t('prompt')}").strip()
        if mode not in ["1", "2", "3"]:
            return

        img_path = input(self.t("efi_ask")).strip()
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
                ["su", "-", sudo_user, "-c", f"{env_cmd} kquitapp6 plasmashell || kquitapp5 plasmashell; nohup plasmashell >/dev/null 2>&1 &"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )

    def live_wallpapers(self):
        src = input(self.t("vid_ask")).strip()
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

    def change_fetch_logo(self):
        c = self.accent()
        r = COLORS["reset"]
        target_logo = "/usr/share/furros/logo.txt"
        src = input(self.t("logo_ask")).strip()
        if not os.path.exists(src):
            print(f"{COLORS['red']}[!] File not found: {src}{r}")
            return

        self.make_backup(target_logo)
        os.makedirs(os.path.dirname(target_logo), exist_ok=True)
        shutil.copy2(src, target_logo)

        mod_list = self.config.get("modified_fetch_files", [])
        if target_logo not in mod_list:
            mod_list.append(target_logo)
            self.config["modified_fetch_files"] = mod_list
            self.save_config()

        print(f"{c}{self.t('logo_ok')} {target_logo}{r}")

    def edit_fetch_tagline(self):
        c = self.accent()
        r = COLORS["reset"]
        old_tag = self.config.get("fetch_tagline", "good dogs only")
        print(f"\n{self.t('fetch_cur')} {c}{old_tag}{r}")
        new_tag = input(self.t("fetch_ask")).strip()
        if not new_tag:
            return

        search_paths = [
            "/etc/xdg/fastfetch",
            "/usr/share/furros/fastfetch",
            "/etc/issue",
            os.path.expanduser("~/.config/fastfetch"),
            "/home/zent/.config/fastfetch",
        ]

        replaced = 0
        mod_list = self.config.get("modified_fetch_files", [])
        for target in search_paths:
            if not os.path.exists(target):
                continue
            files = [target] if os.path.isfile(target) else [
                os.path.join(dp, fn) for dp, _, fns in os.walk(target) for fn in fns
            ]
            for fp in files:
                try:
                    with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    if old_tag in content:
                        self.make_backup(fp)
                        updated = content.replace(f"💖 {old_tag} 💖", new_tag).replace(old_tag, new_tag)
                        with open(fp, "w", encoding="utf-8") as f:
                            f.write(updated)
                        print(f"{self.t('fetch_ok')} {fp}")
                        if fp not in mod_list:
                            mod_list.append(fp)
                        replaced += 1
                except Exception:
                    pass

        if replaced > 0:
            self.config["fetch_tagline"] = new_tag
            self.config["modified_fetch_files"] = mod_list
            self.save_config()
        else:
            print(f"{COLORS['red']}{self.t('fetch_no')}{COLORS['reset']}")

    def reboot_to_bootloader(self):
        c = self.accent()
        r = COLORS["reset"]
        print(f"\n{c}1.{r} Reboot -> UEFI / Bootloader menu (firmware-setup)")
        print(f"{c}2.{r} Reboot -> Normal reboot (to FurrBoot)")
        print(f"{c}3.{r} Switch -> Root Rescue Shell (systemd rescue.target)")
        print(f"{c}0.{r} Cancel")
        sub = input(f"\n{self.t('prompt')}").strip()
        if sub == "1":
            subprocess.run(["systemctl", "reboot", "--firmware-setup"])
        elif sub == "2":
            subprocess.run(["reboot"])
        elif sub == "3":
            subprocess.run(["systemctl", "rescue"])

    def custom_option(self):
        rt = input(self.t("custom_lang")).strip()
        print(self.t("custom_code"))
        lines = []
        while True:
            line = input()
            if line.strip() == "END":
                break
            lines.append(line)
        code = "\n".join(lines)
        if rt == "2":
            exec(code, {"config": self.config})
        else:
            subprocess.run(["bash", "-c", code])

    def revert_backup(self):
        restored = 0
        targets = [self.config["target_efi_path"]] + self.config.get("modified_fetch_files", [])
        for path in targets:
            if not path:
                continue
            bak = path + ".bak"
            if os.path.exists(bak):
                shutil.copy2(bak, path)
                print(f"{self.accent()}{self.t('revert_ok')} {path}{COLORS['reset']}")
                restored += 1
        if restored > 0:
            self.config["fetch_tagline"] = "good dogs only"
            self.save_config()
        else:
            print(f"{COLORS['red']}{self.t('revert_no')}{COLORS['reset']}")

    def settings_menu(self):
        while True:
            self.render_header("[██████████]")
            print(f"{self.accent()}=== {self.t('set_title')} ==={COLORS['reset']}\n")
            print(f"{self.t('s1')} -> [{self.config['language']}]")
            print(f"{self.t('s2')} -> [{self.config['backup_enabled']}]")
            print(f"{self.t('s3')} -> [{self.config['show_banner']}]")
            print(f"{self.t('s4')} -> [{self.config['color_theme']}]")
            print(f"{self.t('s5')} -> [{self.config['target_efi_path']}]")
            print(f"{self.t('s6')} -> [{self.config['wallpaper_dir']}]")
            print(self.t("s0"))
            ch = input(f"\n{self.t('prompt')}").strip()
            if ch == "1":
                self.select_language()
            elif ch == "2":
                self.config["backup_enabled"] = not self.config["backup_enabled"]
            elif ch == "3":
                self.config["show_banner"] = not self.config["show_banner"]
            elif ch == "4":
                themes = ["green", "red", "mono"]
                cur = themes.index(self.config["color_theme"]) if self.config["color_theme"] in themes else 0
                self.config["color_theme"] = themes[(cur + 1) % len(themes)]
            elif ch == "5":
                val = input("EFI path: ").strip()
                if val:
                    self.config["target_efi_path"] = val
            elif ch == "6":
                val = input("Wallpaper dir: ").strip()
                if val:
                    self.config["wallpaper_dir"] = val
            elif ch == "0":
                break
            self.save_config()

    def run(self):
        if not self.config.get("language"):
            self.select_language()
        if not self.config.get("target_efi_path") or not self.config.get("wallpaper_dir"):
            self.auto_scan_paths()
        else:
            self.xp_boot_animation(1.2)

        while True:
            self.render_header("[██████████]")
            print(f"{self.accent()}=== {self.t('menu_title')} ==={COLORS['reset']}\n")
            for k in ["m1", "m2", "m3", "m4", "m5", "m6", "m7", "m8", "m9", "m0"]:
                print(self.t(k))
            choice = input(f"\n{self.t('prompt')}").strip()

            if choice == "1":
                self.replace_sprites_menu()
            elif choice == "2":
                self.live_wallpapers()
            elif choice == "3":
                self.change_fetch_logo()
            elif choice == "4":
                self.edit_fetch_tagline()
            elif choice == "5":
                self.reboot_to_bootloader()
            elif choice == "6":
                self.custom_option()
            elif choice == "7":
                self.settings_menu()
                continue
            elif choice == "8":
                self.revert_backup()
            elif choice == "9":
                self.auto_scan_paths()
                continue
            elif choice == "0":
                break
            else:
                print(self.t("invalid"))

            input(self.t("enter_cont"))


if __name__ == "__main__":
    ZentEditor().run()
