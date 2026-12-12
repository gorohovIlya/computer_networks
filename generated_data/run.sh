#!/usr/bin/env bash
# Полный прогон: MySQL в Docker -> схема/пользователь -> вставка 10 000 строк -> проверка.
set -euo pipefail

cd "$(dirname "$0")"

NET=loadtest-net
CT=loadtest-mysql
ROOT_PASS=root123
APP_USER=test
APP_PASS=test123
PORT=3307
PHP_IMAGE=laravel_begin-php:latest

mysql_root() { docker exec -i "$CT" mysql -uroot -p"$ROOT_PASS" "$@"; }

echo "== 1. Сеть и контейнер MySQL"
docker network inspect "$NET" >/dev/null 2>&1 || docker network create "$NET" >/dev/null

if docker inspect "$CT" >/dev/null 2>&1; then
  docker start "$CT" >/dev/null
else
  docker run -d --name "$CT" --network "$NET" \
    -e MYSQL_ROOT_PASSWORD="$ROOT_PASS" \
    -p 127.0.0.1:"$PORT":3306 \
    mysql:8.0 >/dev/null
fi

# Ждём не просто ping, а успешный SQL-запрос: при первичной инициализации
# контейнера временный сервер некоторое время отвечает, но доступ уже закрыт.
echo -n "Ожидание готовности MySQL"
for _ in $(seq 1 60); do
  if mysql_root -e "SELECT 1" >/dev/null 2>&1; then
    echo " — готов"
    break
  fi
  echo -n "."
  sleep 2
done
mysql_root -e "SELECT 1" >/dev/null

echo "== 2. Создание БД, таблицы и пользователя (schema.sql)"
mysql_root < schema.sql
mysql_root -e "SHOW GRANTS FOR '$APP_USER'@'%';"
mysql_root -e "DESC test.movies;"

echo "== 3. Вставка 10 000 строк через PDO (insert.php)"
# Очистка, чтобы повторный запуск скрипта давал ровно 10 000 строк.
mysql_root -e "TRUNCATE TABLE test.movies;"
docker run --rm --network "$NET" \
  -v "$PWD":/app -w /app \
  --entrypoint php "$PHP_IMAGE" insert.php

echo "== 4. Проверка числа записей"
docker exec "$CT" mysql -u"$APP_USER" -p"$APP_PASS" --default-character-set=utf8mb4 test \
  -e "SELECT COUNT(*) AS rows_in_table FROM movies; SELECT * FROM movies LIMIT 5;"
