@echo off
pyinstaller --onefile --windowed --icon=assets/icon.png --name=Minecraft-Clone --add-data "assets;assets" --add-data "saves;saves" __main__.py
pause