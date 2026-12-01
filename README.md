<div align="center">
  <img src="logo.jpg" alt="ZentEditor" width="128" />
  <h1>ZentEditor</h1>
  <p><b>Версия / Version / Verzió: v0.23.1</b></p>
  <p>
    <a href="#русский">Русский🇷🇺</a> •
    <a href="#english">English🇬🇧</a> •
    <a href="#magyar">Magyar🇭🇺</a>
  </p>
</div>

---

## Русский🇷🇺

**ZentEditor** — низкоуровневая утилита с гибридным TUI-интерфейсом для глубокой кастомизации **FurrOS** и дистрибутивов на основе Arch Linux: патч спрайтов в загрузчике `FurrBoot` (конвертация в `.qoi` через ядро на C), точечная замена ассетов ОС, автоприменение живых видео-обоев через `ffmpeg`, кастомизация `fastfetch`, проверка цельности файлов по `SHA-256` и экспериментальный прозрачный Verbose HUD.

> **Внимание:** Утилита работает с системными разделами (`/boot/efi`) и бинарными файлами загрузчика. Перед использованием убедитесь, что включено автоматическое резервное копирование (`.bak`).

### Как запустить

1. Склонируйте репозиторий и перейдите в папку проекта:
   `git clone https://github.com/unicohji/ZentEditor && cd ZentEditor`
2. Выдайте права на выполнение и запустите скрипт (сборка `libzentcore.so` выполнится автоматически):
   `chmod +x zent.sh && sudo -E ./zent.sh`

### Основные разделы меню

* **Гибридный TUI и проверка цельности:** навигация стрелками (`↑/↓` + `Enter`), живые индикаторы статуса (`INT`, `BAK`, `EXP`, `EFI`), сверка контрольных сумм `SHA-256` и загрузка ASCII-баннера из `assets/`.
* **Замена спрайтов (Загрузчик / ОС / Оба сразу):** конвертация `.png`/`.jpg` в `.qoi` для 7 слотов `furrboot.efi` и точечная замена отдельных `.png` или целых паков (`Lapa`, `Mascot`, `Pixie`) с авто-масштабированием.
* **Живые видео-обои:** перекодировка видео в `H.264` (`yuv420p`, без звука) и автоматическое применение на рабочий стол KDE Plasma.
* **Настройка `fastfetch`:** смена ASCII-логотипа, подписи, названия ОС, версии ядра, оболочки, терминала и железа из единого меню.
* **Перезагрузка и своя опция:** прямой ребут в UEFI / загрузчик / Root-режим, а также выполнение пользовательского кода на `Bash` или `Python`.
* **Experimental (включается в Options):** тихий монохромный Verbose HUD поверх экрана без фона (`zent.log` или системный поток `journalctl`) и загрузка в **ZentOS [alpha]** на реальном железе через UEFI `BootNext`.
* **Откат изменений:** восстановление оригинальных файлов из резервных копий `.bak`.

---

## English🇬🇧

**ZentEditor** is a low-level hybrid TUI customization suite for **FurrOS** and Arch-based Linux distributions: patching `FurrBoot` bootloader sprites (`.qoi` conversion via a C shared core), granular OS sprite replacement, auto-applied live video wallpapers via `ffmpeg`, unified `fastfetch` customization, `SHA-256` file integrity verification, and an experimental transparent Verbose HUD.

> **Note:** The utility modifies system partitions (`/boot/efi`) and bootloader binaries. Keep automatic `.bak` backups enabled before applying changes.

### Quick start

1. Clone the repository and enter the directory:
   `git clone https://github.com/unicohji/ZentEditor && cd ZentEditor`
2. Make the launcher executable and run it (`libzentcore.so` will be compiled automatically):
   `chmod +x zent.sh && sudo -E ./zent.sh`

### Menu overview

* **Hybrid TUI & Integrity Check:** Arrow-key navigation (`↑/↓` + `Enter`), live status badges (`INT`, `BAK`, `EXP`, `EFI`), `SHA-256` checksum verification, and ASCII banner loading from `assets/`.
* **Sprite Patcher (Bootloader / OS / Both):** Convert `.png`/`.jpg` images to `.qoi` for 7 `furrboot.efi` slots and replace individual `.png` files or entire packs (`Lapa`, `Mascot`, `Pixie`) with auto-scaling.
* **Live Video Wallpapers:** Transcode video files to `H.264` (`yuv420p`, audio stripped) and automatically apply them to KDE Plasma.
* **Customize `fastfetch`:** Edit ASCII logo, tagline, OS name, kernel version, shell, terminal, and hardware info from a single menu.
* **Reboot & Custom Option:** Direct reboot to UEFI / Bootloader / Root rescue shell, plus an integrated `Bash` and `Python` snippet runner.
* **Experimental (enable in Options):** Frameless transparent monochrome Verbose HUD overlay (`zent.log` or system `journalctl` stream) and real-hardware boot into **ZentOS [alpha]** via UEFI `BootNext`.
* **Restore:** Revert modified files from `.bak` backups.

---

## Magyar🇭🇺

A **ZentEditor** egy hibrid TUI felületű, alacsonyszintű testreszabó segédprogram **FurrOS** és Arch alapú Linux rendszerekhez: a `FurrBoot` rendszerbetöltő sprite-jainak cseréje (`.qoi` konverzió C magon keresztül), egyedi rendszer-sprite csere, automatikus élő videó háttérképek `ffmpeg` használatával, egységes `fastfetch` testreszabás, `SHA-256` fájl-épség ellenőrzés és kísérleti átlátszó Verbose HUD.

> **Figyelem:** A program rendszerpartíciókat (`/boot/efi`) és rendszerbetöltő fájlokat módosít. Használat előtt hagyja bekapcsolva az automatikus `.bak` biztonsági mentést.

### Indítás

1. Klónozza a tárolót és lépjen be a könyvtárba:
   `git clone https://github.com/unicohji/ZentEditor && cd ZentEditor`
2. Adjon futtatási jogot az indítófájlnak (a `libzentcore.so` fordítása automatikusan megtörténik):
   `chmod +x zent.sh && sudo -E ./zent.sh`

### Fő menüpontok

* **Hibrid TUI és fájl-épség ellenőrzés:** Nyílbillentyűs navigáció (`↑/↓` + `Enter`), élő állapotjelzők (`INT`, `BAK`, `EXP`, `EFI`), `SHA-256` ellenőrzés és ASCII logó betöltése az `assets/` mappából.
* **Sprite-ok cseréje (Rendszerbetöltő / OS / Mindkettő):** `.png`/`.jpg` képek konvertálása `.qoi` formátumba a `furrboot.efi` 7 helyére, valamint egyedi `.png` fájlok vagy teljes csomagok (`Lapa`, `Mascot`, `Pixie`) cseréje automatikus átméretezéssel.
* **Élő videó háttérképek:** Videófájlok átkódolása `H.264` (`yuv420p`, hang nélkül) formátumba és azonnali alkalmazása KDE Plasma alatt.
* **`fastfetch` testreszabása:** ASCII logó, felirat, OS név, kernel verzió, shell, terminál és hardver adatok módosítása egyetlen menüből.
* **Újraindítás és egyéni opció:** Közvetlen újraindítás UEFI / rendszerbetöltő / Root módba, valamint saját `Bash` vagy `Python` kód futtatása.
* **Experimental (az Options menüben kapcsolható be):** Átlátszó, keret nélküli monokróm Verbose HUD (`zent.log` vagy rendszer `journalctl`) és valódi hardveres indítás a **ZentOS [alpha]** rendszerbe UEFI `BootNext` segítségével.
* **Visszaállítás:** Az eredeti fájlok helyreállítása a `.bak` biztonsági mentésekből.
