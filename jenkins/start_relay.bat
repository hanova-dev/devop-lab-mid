@echo off
rem Forwards GitHub webhook deliveries to Jenkins on this computer. Keep this window open.
cd /d %~dp0
for /f "tokens=1,* delims==" %%a in (.env) do if "%%a"=="SMEE_URL" set SMEE_URL=%%b
npx -y smee-client --url %SMEE_URL% --target http://localhost:8081/github-webhook/
