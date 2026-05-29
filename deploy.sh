#!/bin/bash
# ─────────────────────────────────────────────────────────────
# deploy.sh — Push to GitHub + Deploy to PythonAnywhere
# Run: bash ~/business_app/deploy.sh
# ─────────────────────────────────────────────────────────────

set -e

PA_USER="akshardeepprinters"
PA_HOST="ssh.pythonanywhere.com"
PA_PROJECT_DIR="/home/$PA_USER/business_app/business_app"
PA_VENV="/home/$PA_USER/.virtualenvs/business_app"
PA_WSGI="/var/www/${PA_USER}_pythonanywhere_com_wsgi.py"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  STEP 1: Push to GitHub"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
cd ~/business_app
git push origin main
echo "✔ Pushed to GitHub"

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  STEP 2: Deploy on PythonAnywhere"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
ssh "$PA_USER@$PA_HOST" bash << REMOTE
  set -e
  echo "→ Pulling latest code..."
  cd $PA_PROJECT_DIR
  git pull origin main

  echo "→ Installing/updating dependencies..."
  source $PA_VENV/bin/activate
  pip install -r requirements.txt --quiet

  echo "→ Running migrations..."
  python manage.py migrate --noinput

  echo "→ Collecting static files..."
  python manage.py collectstatic --noinput --clear

  echo "→ Reloading web app..."
  touch $PA_WSGI

  echo "✔ Deployment complete!"
REMOTE

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅  All done!"
echo "  https://akshardeepprinters.pythonanywhere.com"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
