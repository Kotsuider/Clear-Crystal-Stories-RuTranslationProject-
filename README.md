# Проект перевода Clear Crystal Stories на русский язык

## Общие сведения

Патч рассчитан на оригинальную японскую версию. Перевод выполнен с помощью Gemini 4 Neon.

## Статус

**Progress:**
`[▩▩▩▩▩▩▩▩▩▩▩▩▩▩▩▩▩▩▩▩] 100%`

- [x] Полный перевод
- [x] Перевод графики

## Установка

1. Скачайте архив с переводом.
2. Распакуйте архив в папку игры. Установите шрифт `OUCTSfontD1.ttf` из корня игры и запустите `ExHIBIT.exe`.
3. Профит!

## Обновления перевода

Закройте программу и запустите `ПроверкаОбновленийПеревода.exe`.

## Сборка

Запустите `python -B tools/build_translation.py` из корня рабочего проекта. Нужны Pillow, NumPy, локальные `md`, `packages_clear/reference/speakers.md`, `UI_Translation` и утилиты Clear из папки основной игры. Задайте путь к ней в переменной среды `CLEAR_ROOT` (по умолчанию `E:\Games\Clear`). Сборка `version.dll` — `HOOK/build_hook.bat` (MinGW i686).

Оригинальные ресурсы, рабочие таблицы перевода и сохранения в репозиторий не входят.

# Licenses, Credits & Disclaimers

## Original Game

**[Clear Crystal Stories (Clear クリスタルストーリーズ)](https://www.moon-stone.jp/product/ms07/spec07.html)** is a visual novel by **MOONSTONE**. This patch targets the original 2008 Japanese Windows release (ExHIBIT, RLD v2). Rights to the original script, characters, artwork, music, voice recordings, and game code belong to their respective rights holders.

## Build Credits

- **[Universal Injector Framework](https://github.com/AtomCrafty/UniversalInjectorFramework)** (UIF, `winmm.dll`) by AtomCrafty provides the runtime features configured in `uif_config.json`.
- **[Locale Emulator Core](https://github.com/xupefei/Locale-Emulator-Core)** (`LoaderDll.dll`, `LocaleEmulator.dll`) by xupefei provides Japanese locale emulation. These libraries are licensed under the GNU Lesser General Public License v3.0 (LGPL-3.0).
- **Clear Crystal Stories translation module** (`version.dll`) loads translated scripts and graphics from `translation/` and applies the character mapping in `fontconf.ini`.
- **[Clear translation tools](https://github.com/Kotsuider/Clear-RuTranslationProject-)** are used to rebuild RLD scripts and GYU images. The graphics pipeline also uses [Pillow](https://python-pillow.org/) and [NumPy](https://numpy.org/).

## Fan Patch Disclaimer

This is a free, unofficial fan translation patch. It requires an installed copy of the original game. The patch grants no rights to the original game materials.
