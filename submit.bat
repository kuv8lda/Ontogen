@echo off
echo Подготовка предложения...

:: Создаём временный файл с описанием
set /p desc="Кратко опишите, что вы добавили/изменили: "

:: Добавляем изменения в Git
git add .

:: Создаём commit
git commit -m "%desc%"

:: Создаём патч-файл
git format-patch origin/main --stdout > предложение_%date:~-4%%date:~3,2%%date:~0,2%.patch

:: Открываем GitHub Issues в браузере
start https://gitlab.com/kuv8lda/studentco/issues/new

echo Патч-файл создан: предложение_%date:~-4%%date:~3,2%%date:~0,2%.patch
echo Загрузите его на странице GitHub Issues.
pause