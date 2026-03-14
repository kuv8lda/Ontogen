# Запуск Онтогена с ограничениями памяти
# Использование: .\run_with_memory_limit.ps1

Write-Host "=== Запуск Онтогена с ограничениями памяти ===" -ForegroundColor Cyan

# Применяем переменные окружения из файла
Get-Content .env.memory_limit | ForEach-Object {
    if ($_ -match '^([^#][^=]+)=(.+)$') {
        $name = $matches[1].Trim()
        $value = $matches[2].Trim()
        [Environment]::SetEnvironmentVariable($name, $value, "Process")
        Write-Host "Set $name = $value" -ForegroundColor Green
    }
}

Write-Host "`nЗапуск run_ontogen.py..." -ForegroundColor Yellow
python run_ontogen.py
