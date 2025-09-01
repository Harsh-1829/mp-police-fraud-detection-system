@echo off
echo Creating project package...

set "project_name=Police_Financial_Crime_Detection"
set "timestamp=%date:~-4%%date:~3,2%%date:~0,2%_%time:~0,2%%time:~3,2%"
set "zip_file=%project_name%_%timestamp%.zip"

:: Create temporary directory
set "temp_dir=%project_name%_temp"
if exist "%temp_dir%" rmdir /s /q "%temp_dir%"
mkdir "%temp_dir%"

:: Copy files
xcopy /E /Y /I "backend" "%temp_dir%\backend"
xcopy /E /Y /I "frontend" "%temp_dir%\frontend"
xcopy /E /Y /I "models" "%temp_dir%\models"
xcopy /E /Y /I "data" "%temp_dir%\data"

:: Copy root files
copy "requirements.txt" "%temp_dir%\" >nul
copy "README.md" "%temp_dir%\" >nul
copy "init_database.py" "%temp_dir%\" >nul
copy "start_police_system.bat" "%temp_dir%\" >nul
copy "docker-compose.yml" "%temp_dir%\" >nul
copy "Dockerfile" "%temp_dir%\" >nul

:: Create ZIP
powershell -command "Compress-Archive -Path '%temp_dir%\*' -DestinationPath '%zip_file%' -Force"

:: Clean up
rmdir /s /q "%temp_dir%"

echo.
echo Package created: %zip_file%
pause
