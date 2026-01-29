@echo off
cd /d "%~dp0dashboard"
if not exist node_modules (
  echo Installing npm deps...
  call npm install
)
echo Starting dashboard on http://localhost:3000
call npm start
