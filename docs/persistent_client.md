# Persistent Client Documentation

## Overview
Persistent client обеспечивает долгоживущий процесс для взаимодействия с backend через TCP socket. Используется для сбора данных, тестирования и длительных экспериментов.

## Режимы работы

### Dry Mode
Эмуляция без реального backend. Mock responses для тестирования инфраструктуры.
```powershell
python scripts/spawn_persistent_runner.py --dry
```

### Normal Mode
Полноценное взаимодействие с backend через TCP socket (по умолчанию порт 5005).
```powershell
python scripts/spawn_persistent_runner.py --port 5005
```

### Autorestart Mode
Автоматический перезапуск при падении процесса.
```powershell
python scripts/spawn_persistent_runner.py --autorestart
```

## Ping Protocol

Клиент принимает JSON команды через TCP socket:

### Команды
```json
{"cmd": "ping"}
{"cmd": "generate", "prompt": "...", "max_tokens": 100}
{"cmd": "health"}
```

### Ответы
JSON строка с полями:
- `status`: "ok" | "error"
- `message`: описание результата
- `result`: опциональные данные (для generate — сгенерированный текст)

### Пример использования
```python
import socket, json

s = socket.create_connection(('127.0.0.1', 5005), timeout=5)
f = s.makefile('rwb')
payload = json.dumps({'cmd': 'ping'}) + '\n'
f.write(payload.encode('utf-8'))
f.flush()
resp = f.readline().decode('utf-8')
print(resp)  # {"status": "ok", "message": "pong"}
s.close()
```

## ENV Управление

### Основные переменные
- `PERSISTENT_HELPER_PORT` — порт для TCP socket (default: 5005)
- `PERSISTENT_HELPER_READY_FILE` — путь к файлу-маркеру готовности (создаётся при старте)
- `PERSISTENT_HELPER_HEALTH_PORT` — HTTP порт для `/health` endpoint (опционально)
- `ONT_PERSISTENT_ENABLE=0` — отключение persistent режима (fallback к прямым вызовам)

### Пример конфигурации
```powershell
$env:PERSISTENT_HELPER_PORT='5672'
$env:PERSISTENT_HELPER_READY_FILE='logs/saiga_persistent.ready'
$env:PERSISTENT_HELPER_HEALTH_PORT='5673'
```

## Failure Modes и Rollback

### Автоматический Fallback
При недоступности socket: автоматический fallback к direct backend calls (если `ONT_PERSISTENT_ENABLE` не установлен явно в 1).

### Логирование ошибок
При ошибке в runner: логирование в `logs/spawn_*.log`, опциональный autorestart.

### Безопасный Rollback
`start_helper.ps1` останавливает старые процессы перед запуском новых, предотвращая конфликты портов:
```powershell
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'saiga_persistent_runner.py' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

### Health Probe
`_probe_health_ping_gen.py` проверяет доступность после старта; при неудаче возвращает ненулевой exit code.

## Использование

### Запуск через Helper (рекомендуется)
```powershell
.\scripts\start_helper.ps1
```

Helper автоматизирует:
- Архивацию старых логов в `backups/`
- Остановку зависших persistent процессов
- Запуск persistent runner и health probe

### Ручной запуск с параметрами
```powershell
python scripts/spawn_persistent_runner.py --port 5005 --log logs/persist.log --dry --autorestart
```

Параметры:
- `--port` — TCP порт (default: 5005 или PERSISTENT_HELPER_PORT)
- `--log` — путь к лог-файлу
- `--dry` — dry mode (mock backend)
- `--autorestart` — автоматический перезапуск при падении
- `--ready-file` — путь к файлу-маркеру готовности
- `--health-port` — HTTP порт для health endpoint
- `--wait-timeout` — таймаут ожидания готовности (default: 30s)
- `--wait-interval` — интервал polling (default: 0.2s)

### Проверка доступности
```powershell
python scripts/ping_runner.py
```

## Архитектура

### Компоненты
- `spawn_persistent_runner.py` — wrapper для запуска и мониторинга runner
- `saiga_persistent_runner.py` — основной TCP server (в `src/core/`)
- `start_helper.ps1` — PowerShell helper для Windows
- `ping_runner.py` — утилита для проверки доступности

### Жизненный цикл
1. `start_helper.ps1` останавливает старые процессы
2. Архивирует логи в `backups/`
3. Запускает `spawn_persistent_runner.py`
4. Runner создаёт TCP socket и пишет ready-file
5. Health probe проверяет доступность
6. Runner обрабатывает команды до остановки

### Мониторинг
- Логи: `logs/spawn_*.log`
- Ready marker: `logs/saiga_persistent.ready` (опционально)
- HTTP health: `http://127.0.0.1:<health_port>/health` (опционально)

## Troubleshooting

### Порт занят
```
OSError: [WinError 10048] Only one usage of each socket address
```
Решение: остановить старые процессы через `start_helper.ps1` или вручную.

### Timeout при старте
Увеличить `--wait-timeout`:
```powershell
python scripts/spawn_persistent_runner.py --wait-timeout 60
```

### Fallback к direct calls
Проверить `ONT_PERSISTENT_ENABLE` и доступность порта. Логи в `logs/spawn_*.log`.

## Best Practices

1. Используйте `start_helper.ps1` для запуска — он обеспечивает чистое состояние.
2. Включайте `--autorestart` для длительных экспериментов.
3. Мониторьте `logs/spawn_*.log` при проблемах.
4. Используйте `--dry` для тестирования без backend.
5. Настраивайте `PERSISTENT_HELPER_PORT` для параллельных инстансов.
