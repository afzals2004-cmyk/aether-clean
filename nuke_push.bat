@echo off
taskkill /F /IM git.exe
timeout /t 2
rmdir /s /q .git
timeout /t 2
git init
git add .
git commit -m "Initial commit for Aether Clean"
git branch -M main
git remote add origin https://github.com/afzals2004-cmyk/aether-clean.git
git push -u origin main --force
