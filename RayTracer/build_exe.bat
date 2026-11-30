@echo off
rem RayTracer.exe 만들기 (PyInstaller). 결과: 프로젝트 폴더의 dist\RayTracer.exe
rem pico2d 가 설치된 파이썬을 쓴다. 기본 python 이 아니면 PYTHON 환경변수로 지정:
rem   set PYTHON=C:\Users\hanhd\AppData\Local\Python\bin\python.exe
rem 처음 한 번: %PYTHON% -m pip install pyinstaller
cd /d "%~dp0"
if "%PYTHON%"=="" set PYTHON=python
"%PYTHON%" -m PyInstaller --noconfirm --onefile --windowed --name RayTracer ^
  --add-data "%~dp0fonts;fonts" --add-data "%~dp0sound;sound" ^
  --collect-all sdl2dll --collect-submodules sdl2 ^
  --workpath "%~dp0..\build" --specpath "%~dp0..\build" --distpath "%~dp0..\dist" ^
  main.py
