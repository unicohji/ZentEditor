<div align="center">
  <img src="logo.jpg" alt="ZentEditor" width="128" />
  <h1>ZentEditor</h1>
  <p><b>Версия / Version / Verzió: v0.20.1</b></p>
  <p>
    <a href="#русский">Русский🇷🇺</a> •
    <a href="#english">English🇬🇧</a> •
    <a href="#magyar">Magyar🇭🇺</a>
  </p>
</div>

---

## Русский🇷🇺

**ZentEditor** — консольная утилита кастомизации FurrOS и дистрибутивов на основе Arch Linux: замена спрайтов в загрузчике `FurrBoot` (конвертация в `.qoi` через ядро на C), установка живых видео-обоев через `ffmpeg`, настройка параметров в `config.json` и выполнение пользовательских сценариев на Bash и Python.

> **Внимание:** Это ранняя версия (`v0.20.1`). Программа работает с системными разделами (`/boot/efi`) и бинарными файлами загрузчика. Перед использованием убедитесь, что включено автоматическое резервное копирование (`.bak`).

### Как запустить

1. Склонируйте репозиторий и перейдите в папку проекта:
   `git clone https://github.com/unicohji/ZentEditor && cd ZentEditor`
2. Выдайте права на выполнение и запустите скрипт (сборка `libzentcore.so` выполнится автоматически):
   `chmod +x zent.sh && sudo ./zent.sh`

### Основные разделы меню

* **Замена спрайта загрузчика:** конвертирует входной `.png`/`.jpg` в формат `.qoi` и подменяет ассеты в `furrboot.efi`.
* **Живые видео-обои:** перекодирует видео в `H.264` (`yuv420p`, без звука) и обновляет фоновое видео системы.
* **Настройки (`config.json`):** пути к `furrboot.efi` и папке обоев, включение/отключение `.bak`, выбор цветовой схемы и отображение `ascii-art.txt`.
* **Своя опция:** ввод и запуск собственного кода на `Bash` или `Python` прямо из интерфейса утилиты.
* **Откат изменений:** восстановление оригинальных файлов из резервных копий `.bak`.

---

## English🇬🇧

**ZentEditor** is a command-line customization utility for FurrOS and Arch-based Linux distributions: replacing `FurrBoot` sprites (`.qoi` conversion via a C shared core), setting up live video wallpapers with `ffmpeg`, managing settings in `config.json`, and executing custom Bash and Python snippets.

> **Note:** This is an early release (`v0.20.1`). The utility modifies system partitions (`/boot/efi`) and bootloader binaries. Keep automatic `.bak` backups enabled before applying changes.

### Quick start

1. Clone the repository and enter the directory:
   `git clone https://github.com/unicohji/ZentEditor && cd ZentEditor`
2. Make the launcher executable and run it (`libzentcore.so` will be compiled automatically):
   `chmod +x zent.sh && sudo ./zent.sh`

### Menu overview

* **Bootloader sprite patcher:** converts `.png`/`.jpg` images to `.qoi` and patches assets inside `furrboot.efi`.
* **Live video wallpapers:** transcodes video files to `H.264` (`yuv420p`, audio stripped) and applies them to the desktop.
* **Settings (`config.json`):** paths to `furrboot.efi` and wallpaper directory, `.bak` toggle, UI color scheme, and `ascii-art.txt` banner toggle.
* **Custom option:** write and execute custom `Bash` or `Python` code directly inside the tool.
* **Restore:** revert modified files from `.bak` backups.

---

## Magyar🇭🇺

A **ZentEditor** egy parancssori testreszabó segédprogram FurrOS és Arch alapú Linux rendszerekhez: a `FurrBoot` sprite-ok cseréje (`.qoi` konverzió C magon keresztül), élő videó háttérképek beállítása `ffmpeg` használatával, konfiguráció kezelése a `config.json` fájlban, valamint egyéni Bash és Python kódok futtatása.

> **Figyelem:** Ez egy korai verzió (`v0.20.1`). A program rendszerpartíciókat (`/boot/efi`) és rendszerbetöltő fájlokat módosít. Használat előtt hagyja bekapcsolva az automatikus `.bak` biztonsági mentést.

### Indítás

1. Klónozza a tárolót és lépjen be a könyvtárba:
   `git clone https://github.com/unicohji/ZentEditor && cd ZentEditor`
2. Adjon futtatási jogot az indítófájlnak (a `libzentcore.so` fordítása automatikusan megtörténik):
   `chmod +x zent.sh && sudo ./zent.sh`

### Fő menüpontok

* **Bootloader sprite cseréje:** `.png`/`.jpg` képek konvertálása `.qoi` formátumba és cseréje a `furrboot.efi` fájlban.
* **Élő videó háttérképek:** videófájlok átkódolása `H.264` (`yuv420p`, hang nélkül) formátumba és beállítása háttérképként.
* **Beállítások (`config.json`):** a `furrboot.efi` és a háttérképek elérési útja, `.bak` mentés kapcsoló, színséma és az `ascii-art.txt` megjelenítése.
* **Egyéni opció:** saját `Bash` vagy `Python` kód írása és futtatása közvetlenül a programból.
* **Visszaállítás:** az eredeti fájlok helyreállítása a `.bak` biztonsági mentésekből.
