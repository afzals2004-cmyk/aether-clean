@echo off
if exist .git\index.lock del /F /Q .git\index.lock
git rm -r --cached .
git add .
git commit -m "Fix: Use .gitignore to exclude node_modules and other large files"
git push -u origin main --force
