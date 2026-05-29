#!/bin/bash

# --- StankinHub Production Deployment Script ---
# Targets a clean Ubuntu server environment.

set -e

# Terminal colors
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0;0m'

echo -e "${BLUE}===============================================${NC}"
echo -e "${BLUE}       🚀 Инициализация StankinHub 🚀          ${NC}"
echo -e "${BLUE}===============================================${NC}"

# 1. Check if running as root
if [ "$EUID" -ne 0 ]; then
  echo -e "${RED}❌ Пожалуйста, запустите этот скрипт с правами sudo:${NC}"
  echo "sudo ./setup.sh"
  exit 1
fi

# 2. Check and install Docker & Compose
if ! [ -x "$(command -v docker)" ]; then
  echo -e "${BLUE}📦 Установка Docker Engine...${NC}"
  apt-get update
  apt-get install -y apt-transport-https ca-certificates curl software-properties-common
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg | apt-key add -
  add-apt-repository "deb [arch=amd64] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable"
  apt-get update
  apt-get install -y docker-ce docker-ce-cli containerd.io
  systemctl enable docker
  systemctl start docker
  echo -e "${GREEN}✓ Docker успешно установлен.${NC}"
else
  echo -e "${GREEN}✓ Docker уже установлен в системе.${NC}"
fi

if ! [ -x "$(command -v docker-compose)" ]; then
  echo -e "${BLUE}📦 Установка Docker Compose...${NC}"
  curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
  chmod +x /usr/local/bin/docker-compose
  echo -e "${GREEN}✓ Docker Compose успешно установлен.${NC}"
else
  echo -e "${GREEN}✓ Docker Compose уже установлен в системе.${NC}"
fi

# 3. Setup configuration variables
if [ ! -f .env ]; then
  echo -e "${BLUE}⚙️ Копирование файла конфигурации .env...${NC}"
  cp .env.example .env
  echo -e "${RED}⚠️ ВНИМАНИЕ: Пожалуйста, отредактируйте файл .env и укажите ваш TELEGRAM_BOT_TOKEN перед запуском!${NC}"
  echo "Например: nano .env"
else
  echo -e "${GREEN}✓ Файл конфигурации .env уже существует.${NC}"
fi

# Create persistent storage directories
echo -e "${BLUE}📁 Создание каталогов для баз данных...${NC}"
mkdir -p backend/data
chmod 777 backend/data

# 4. Start all containers in detached mode
echo -e "${BLUE}🐳 Сборка и запуск Docker контейнеров StankinHub...${NC}"
docker-compose up -d --build

# 5. Model pre-warming & download
echo -e "${BLUE}🧠 Инициализация Ollama и загрузка модели gemma4:e2b...${NC}"
echo "Это может занять некоторое время в зависимости от скорости интернета."

# Wait for Ollama service to become healthy
until [ "$(docker inspect -f '{{.State.Health.Status}}' stankinhub-ollama)" == "healthy" ]; do
    echo "Ожидание запуска контейнера Ollama (проверка healthcheck)..."
    sleep 3
done

# Trigger pull in Ollama container
docker exec -it stankinhub-ollama ollama pull gemma4:e2b

echo -e "${GREEN}✓ Модель gemma4:e2b успешно скачана и готова к работе.${NC}"
echo -e "${GREEN}================================================================${NC}"
echo -e "${GREEN}🎉 Установка StankinHub завершена! 🎉${NC}"
echo -e "${GREEN}================================================================${NC}"
echo -e "Платформа доступна по адресу: http://localhost"
echo -e "Telegram-бот запущен в фоновом режиме контейнера backend."
echo -e "Проверить статус контейнеров можно командой: docker-compose ps"
echo -e "Посмотреть логи бэкенда: docker-compose logs -f backend"
echo -e "================================================================"
