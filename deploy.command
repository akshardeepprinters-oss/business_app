#!/bin/bash
cd ~/business_app

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  STEP 1: Pushing to GitHub..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
git push origin main
echo "✔ GitHub push done"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  STEP 2: Deploying on PythonAnywhere..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh -o StrictHostKeyChecking=accept-new -T akshardeepprinters@ssh.pythonanywhere.com << 'REMOTE'
set -e
echo "→ Pulling latest code..."
cd ~/business_app/business_app
git pull origin main

echo "→ Installing dependencies..."
source ~/.virtualenvs/business_app/bin/activate 2>/dev/null || \
  source ~/business_app/venv/bin/activate 2>/dev/null || \
  source ~/business_app/business_app/venv/bin/activate 2>/dev/null

pip install -r requirements.txt --quiet

echo "→ Running migrations..."
python manage.py migrate --noinput

echo "→ Collecting static files..."
python manage.py collectstatic --noinput --clear

echo "→ Reloading web app..."
touch /var/www/akshardeepprinters_pythonanywhere_com_wsgi.py

echo "✔ Deployment complete!"
REMOTE

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅  Live at: https://akshardeepprinters.pythonanywhere.com"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
