-- Схема БД для нагрузочного тестирования
-- База: test, таблица: movies, пользователь: test

CREATE DATABASE IF NOT EXISTS test
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE test;

CREATE TABLE IF NOT EXISTS movies (
  id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  title      VARCHAR(100) NOT NULL,
  year       SMALLINT UNSIGNED NOT NULL,
  genre      VARCHAR(30) NOT NULL,
  rating     DECIMAL(3,1) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY idx_year (year),
  KEY idx_genre (genre)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Отдельный пользователь приложения
CREATE USER IF NOT EXISTS 'test'@'%' IDENTIFIED BY 'test123';

-- Полные права именно на таблицу movies
GRANT ALL PRIVILEGES ON test.movies TO 'test'@'%';

-- (при желании можно выдать права на всю БД: GRANT ALL PRIVILEGES ON test.* TO 'test'@'%';)
FLUSH PRIVILEGES;
