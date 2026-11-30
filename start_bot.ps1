Set-Location -LiteralPath $PSScriptRoot

while ($true) {
    Write-Host "Запуск Pings n Roles..."
    py -u bot.py

    Write-Host "Бот остановился. Повторный запуск через 10 секунд..."
    Start-Sleep -Seconds 10
}
