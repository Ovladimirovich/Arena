# Arena Router Setup

Скрипт [`setup.sh`](setup.sh) подключает [Claude Code](https://claude.com/claude-code), [OpenCode](https://opencode.ai) и/или [Codex](https://github.com/openai/codex) к **Arena Router** — сервису маршрутизации моделей — или отключает это подключение.

Скрипт **не** ставит npm-пакет `arenarouter` и не создаёт команду `arena`. Он редактирует конфиги самих инструментов.

## Требования

- `bash`
- `python3` (используется для безопасной работы с JSON/TOML конфигами)
- `curl` (скрипт проверяет его наличие при установке и использует для проверки токена)

## Быстрый старт

Официальный способ — через portal:

```bash
curl -fsSL https://platform.arena.ai/setup.sh | bash
```

Из репозитория:

```bash
bash setup.sh
```

Скрипт запускает интерактивное меню:

- **setup** — выбрать инструменты и создать/ввести API-ключ;
- **update models** — обновить список доступных моделей;
- **uninstall** — откатить изменения (восстановить прежние конфигы).

Предварительно выбрать инструменты можно переменной окружения:

```bash
ARENA_SETUP_HARNESSES=claude,opencode,codex bash setup.sh
```

## API-ключ

Токен создаётся на portal: <https://platform.arena.ai/dashboard/keys>. При первом запуске скрипт откроет portal для браузерной авторизации, либо можно передать ключ через переменную `ARENA_SETUP_AUTH=key` и вставить его в stdin.

Путь к файлу токена: `~/.arena/token` (доступ только для текущего пользователя).

## Переменные окружения

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `ARENA_BASE_URL` | `https://api.arena.ai` | Базовый URL API |
| `ARENA_DEFAULT_MODEL` | `coding-router-preview` | Модель по умолчанию |
| `ARENA_PORTAL_URL` | `https://platform.arena.ai` | Portal для ключей |
| `ARENA_SETUP_HARNESSES` | все найденные | Предвыбор инструментов: `claude`, `opencode`, `codex` |
| `ARENA_SETUP_AUTH` | `auto` | `auto` (браузер/ввод), `browser`, `key` |

Пример:

```bash
curl -fsSL https://platform.arena.ai/setup.sh | ARENA_DEFAULT_MODEL=my-model bash
```

## Что создаёт/редактирует скрипт

- `~/.arena/token` — API-ключ (0600)
- `~/.arena/install-state.json` — receipt владения (0600)
- `~/.arena/claude-api-key-helper.sh` — helper для Claude Code и Codex
- `~/.arena/codex-models.json` — каталог моделей для Codex
- `~/.claude/settings.json` — конфиг Claude Code
- `~/.config/opencode/opencode.json` — конфиг OpenCode
- `~/.codex/config.toml` — конфиг Codex

После установки перезапустите уже открытые сессии Claude Code, OpenCode и Codex.

## Ручная настройка (примеры)

Если не использовать скрипт, можно вручную добавить провайдер `arena` в конфиги инструментов. Примеры (в корне репозитория):

- [`opencode.json`](opencode.json) — конфиг OpenCode (провайдер `arena` с моделью `arena/coding-router-preview`, выбрать её можно через `/models`)
- [`claude-settings.json`](claude-settings.json) — конфиг Claude Code
- [`codex-config.toml`](codex-config.toml) — конфиг Codex

В примерах пути к файлам токена/хелпера заменены на `~` (`~/.arena/...`) — замените их на реальные пути вашей машины. Сами ключи в примерах не заданы.

## Удаление

```bash
bash setup.sh
# выберите uninstall
```

Скрипт восстанавливает прежние конфигы (пока в них не внесли свои правки) и удаляет файлы, которые он создавал.

## Работа над репозиторием с помощником

Можно поручить помощнику изучить проект, предложить улучшение или изменить код. Правила работы и важные ограничения описаны в [`AGENTS.md`](AGENTS.md). Помощник должен объяснять изменения простыми словами и не запускать настоящую установку без вашего разрешения.

Чтобы проверить изменения локально, из папки репозитория выполните:

```bash
bash -n setup.sh
python3 -m unittest discover -s tests -v
```

Первая команда проверяет синтаксис Bash, вторая — несколько основных сценариев установки и удаления. Тесты используют временную домашнюю папку, фиктивный ключ и ответы API; настоящий ключ и доступ к сети не нужны. Они не проверяют все возможные ситуации и не заменяют проверку на реальных системах. При отправке изменений на GitHub эти проверки также запускаются автоматически.

**Важно:** `setup.sh` меняет настройки пользователя и файлы ключа. Не проверяйте его настоящей установкой на рабочей машине без понимания последствий. Не добавляйте ключи и личные файлы настроек в репозиторий.
