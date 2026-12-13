@echo off
rem Double-click this file (or run it) to log into the local MUD as the character.
rem Type "quit" to leave the game before closing the window.
python -X utf8 "%~dp0bot\play.py"
if errorlevel 1 pause
