# Нагрузочное тестирование: MySQL + PDO (10 000 строк)

Задание выполнено локально через Docker: на хосте CachyOS (Arch-based) нет `apt`,
а установка MySQL/PHP в систему не требовалась. Использованы образы из локального
кэша: `mysql:8.0` и `laravel_begin-php:latest` (в нём есть расширение `pdo_mysql`).

- ОС: CachyOS Linux (Arch-based), ядро 7.3.4
- MySQL: 8.0.46 в контейнере `loadtest-mysql`
- PHP: 8.x CLI в контейнере (образ `laravel_begin-php:latest`), модуль `pdo_mysql`
- Порт БД: только `127.0.0.1:3307` (существующие контейнеры `zabbix-mysql`, `blog_app-db-1` не затрагивались)

## Состав

| Файл | Назначение |
|---|---|
| `schema.sql` | БД `test`, таблица `movies`, пользователь `test` с полными правами на таблицу |
| `insert.php` | PDO-скрипт: вставка 10 000 случайных строк одной транзакцией + замер времени |
| `run.sh` | Полный прогон: контейнер → схема → вставка → проверка количества |
| `output/insert.log` | Вывод скрипта (время вставки, скорость) |
| `output/count.log` | `SELECT COUNT(*)` и первые 5 строк |
| `output/time.log` | Вывод команды `time` |
| `output/grants.log` | Выданные права пользователя `test` |
| `output/run.log` | Полный лог прогона |

## Результаты

```
Вставлено строк: 10000
Всего строк в таблице movies: 10000
Время вставки: 0.738 сек
Скорость: 13553 строк/сек
```

```
rows_in_table
10000
```

```
real    0m2,297s   # весь run.sh: старт контейнера, схема, вставка, проверка
```

Время замерено и внутри PHP (`microtime(true)` вокруг транзакции), и снаружи
командой `time`. Внутренний замер — чистое время вставки 10 000 строк.

## Структура таблицы

```sql
CREATE TABLE movies (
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
```

## Пользователь и права

```sql
CREATE USER IF NOT EXISTS 'test'@'%' IDENTIFIED BY 'test123';
GRANT ALL PRIVILEGES ON test.movies TO 'test'@'%';
FLUSH PRIVILEGES;
```

Фактически выданные права (`SHOW GRANTS FOR 'test'@'%';`):

```
GRANT USAGE ON *.* TO `test`@`%`
GRANT ALL PRIVILEGES ON `test`.`movies` TO `test`@`%`
```

## Текст программы (`insert.php`)

```php
<?php
declare(strict_types=1);

const ROWS = 10000;

$host = getenv('DB_HOST') ?: 'loadtest-mysql';
$name = getenv('DB_NAME') ?: 'test';
$user = getenv('DB_USER') ?: 'test';
$pass = getenv('DB_PASS') ?: 'test123';

$dsn = sprintf('mysql:host=%s;dbname=%s;charset=utf8mb4', $host, $name);

$db = new PDO($dsn, $user, $pass, [
    PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION,
    PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
    PDO::ATTR_EMULATE_PREPARES   => false,
]);

$firstWords  = ['Тёмный', 'Последний', 'Красный', 'Летний', 'Тайный', /* ... */];
$secondWords = ['рыцарь', 'город', 'берег', 'поезд', 'садовник', /* ... */];
$genres      = ['драма', 'комедия', 'триллер', 'фантастика', 'детектив', /* ... */];

$start = microtime(true);

$db->beginTransaction();
$stmt = $db->prepare('INSERT INTO movies (title, year, genre, rating)
                      VALUES (:title, :year, :genre, :rating)');

for ($i = 0; $i < ROWS; $i++) {
    $stmt->execute([
        ':title'  => $firstWords[array_rand($firstWords)] . ' '
                   . $secondWords[array_rand($secondWords)] . ' ' . random_int(1, 999),
        ':year'   => random_int(1950, 2026),
        ':genre'  => $genres[array_rand($genres)],
        ':rating' => number_format(random_int(10, 100) / 10, 1, '.', ''),
    ]);
}

$db->commit();
$elapsed = microtime(true) - $start;

printf("Вставлено строк: %d\n", ROWS);
printf("Время вставки: %.3f сек\n", $elapsed);
printf("Скорость: %.0f строк/сек\n", ROWS / $elapsed);
```

> Полные версии без сокращений: `insert.php` и `schema.sql` в этой же папке.

## Как воспроизвести

```bash
cd /home/corax/networks/generated_data
./run.sh
```

Скрипт идемпотентен: перед вставкой таблица очищается (`TRUNCATE`), поэтому
в ней всегда остаётся ровно 10 000 строк.

## Команды для скриншотов

Число записей в БД:

```bash
docker exec loadtest-mysql mysql -utest -ptest123 --default-character-set=utf8mb4 test \
  -e "SELECT COUNT(*) AS rows_in_table FROM movies;"
```

Содержимое таблицы:

```bash
docker exec loadtest-mysql mysql -utest -ptest123 --default-character-set=utf8mb4 test \
  -e "SELECT * FROM movies LIMIT 5;"
```

Время работы скрипта (два варианта — внутренний замер и `time`):

```bash
docker run --rm --network loadtest-net -v "$PWD":/app -w /app \
  --entrypoint php laravel_begin-php:latest insert.php
time ./run.sh
```

## Остановка / удаление

```bash
docker rm -f loadtest-mysql
docker network rm loadtest-net
```

Данные БД хранятся в контейнере и не затрагивают файлы хоста. Контейнер
оставлен запущенным, чтобы можно было сделать скриншоты.
