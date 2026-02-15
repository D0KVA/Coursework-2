@echo off
chcp 65001 >nul
echo Installing locust and Faker...
pip install locust Faker -q
echo.
echo Starting load test (25 users, 45 sec). Start server in another terminal: python manage.py runserver
echo.
locust -f locustfile.py --host=http://127.0.0.1:8000 --headless -u 25 -r 5 -t 45s
pause
