@echo off
cd /d "%~dp0"
if not defined MDX_PYTHON set "MDX_PYTHON=python"
"%MDX_PYTHON%" run.py --use_InstVoc --use_Kim_MelRoformer --use_BSRoformer
exit /b %errorlevel%
