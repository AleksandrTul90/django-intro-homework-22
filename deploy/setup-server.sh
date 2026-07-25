#!/usr/bin/env bash
# Первичная настройка VPS для LMS (Ubuntu 22.04+).
# Запуск: sudo bash deploy/setup-server.sh

set -euo pipefail

APP_USER="${APP_USER:-deploy}"
APP_DIR="${APP_DIR:-/opt/lms}"

echo "==> Обновление пакетов"
apt-get update
apt-get install -y \
  ca-certificates \
  curl \
  gnupg \
  ufw \
  git \
  openssh-server

echo "==> Установка Docker"
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
fi

echo "==> Docker Compose plugin"
docker compose version >/dev/null

echo "==> Пользователь для деплоя: ${APP_USER}"
if ! id -u "${APP_USER}" >/dev/null 2>&1; then
  adduser --disabled-password --gecos "" "${APP_USER}"
fi
usermod -aG docker "${APP_USER}"

echo "==> Каталог приложения: ${APP_DIR}"
mkdir -p "${APP_DIR}"
chown -R "${APP_USER}:${APP_USER}" "${APP_DIR}"

echo "==> Firewall (UFW): только 22 и 80"
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH
ufw allow 80/tcp
# HTTPS при необходимости: ufw allow 443/tcp
ufw --force enable
ufw status

echo "==> Systemd unit для автозапуска Docker Compose при перезагрузке"
cat >/etc/systemd/system/lms.service <<EOF
[Unit]
Description=LMS Docker Compose stack
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=${APP_DIR}
User=${APP_USER}
Group=${APP_USER}
ExecStart=/usr/bin/docker compose -f docker-compose.prod.yml up -d
ExecStop=/usr/bin/docker compose -f docker-compose.prod.yml down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable lms.service

echo "==> SSH: рекомендуется вход только по ключу"
SSHD_CONFIG=/etc/ssh/sshd_config
if grep -q '^PasswordAuthentication' "${SSHD_CONFIG}"; then
  sed -i 's/^PasswordAuthentication.*/PasswordAuthentication no/' "${SSHD_CONFIG}"
else
  echo 'PasswordAuthentication no' >>"${SSHD_CONFIG}"
fi
if grep -q '^PubkeyAuthentication' "${SSHD_CONFIG}"; then
  sed -i 's/^PubkeyAuthentication.*/PubkeyAuthentication yes/' "${SSHD_CONFIG}"
else
  echo 'PubkeyAuthentication yes' >>"${SSHD_CONFIG}"
fi
systemctl reload ssh || systemctl reload sshd || true

echo
echo "Готово."
echo "1. Добавьте публичный SSH-ключ в /home/${APP_USER}/.ssh/authorized_keys"
echo "2. Скопируйте проект в ${APP_DIR} (или дождитесь GitHub Actions deploy)"
echo "3. Создайте ${APP_DIR}/.env из .env.template"
echo "4. Запустите: cd ${APP_DIR} && docker compose -f docker-compose.prod.yml up -d --build"
echo "5. Проверьте: curl http://SERVER_IP/"
