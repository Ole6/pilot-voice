@echo off
title Pilot Funk Test
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
py pilot_funk_test.py
pause
