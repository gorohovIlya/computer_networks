<?php
declare(strict_types=1);

const ROWS = 10000;

$host = getenv('DB_HOST') ?: 'loadtest-mysql';
$name = getenv('DB_NAME') ?: 'test';
$user = getenv('DB_USER') ?: 'test';
$pass = getenv('DB_PASS') ?: 'test123';

$dsn = sprintf('mysql:host=%s;dbname=%s;charset=utf8mb4', $host, $name);

try {
    $db = new PDO($dsn, $user, $pass, [
        PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        PDO::ATTR_EMULATE_PREPARES   => false,
    ]);
} catch (PDOException $e) {
    fwrite(STDERR, 'Ошибка подключения: ' . $e->getMessage() . PHP_EOL);
    exit(1);
}

echo 'Подключение: ' . $dsn . ' (пользователь ' . $user . ')' . PHP_EOL;

$firstWords = [
    'Тёмный', 'Последний', 'Красный', 'Летний', 'Тайный', 'Железный',
    'Бесконечный', 'Стеклянный', 'Ночной', 'Забытый', 'Северный', 'Дикий',
    'Тихий', 'Огненный', 'Холодный', 'Быстрый', 'Золотой', 'Чёрный',
];
$secondWords = [
    'рыцарь', 'город', 'берег', 'поезд', 'садовник', 'шторм', 'горизонт',
    'остров', 'портрет', 'маршрут', 'фонарь', 'свидетель', 'полёт',
    'эксперимент', 'двойник', 'перевал', 'маяк', 'сигнал',
];
$genres = [
    'драма', 'комедия', 'триллер', 'фантастика', 'детектив',
    'приключения', 'ужасы', 'мелодрама', 'документальный',
];

$start = microtime(true);

try {
    $db->beginTransaction();

    $sql = 'INSERT INTO movies (title, year, genre, rating) VALUES (:title, :year, :genre, :rating)';
    $stmt = $db->prepare($sql);

    for ($i = 0; $i < ROWS; $i++) {
        $title = $firstWords[array_rand($firstWords)]
            . ' ' . $secondWords[array_rand($secondWords)]
            . ' ' . random_int(1, 999);

        $stmt->execute([
            ':title'  => $title,
            ':year'   => random_int(1950, 2026),
            ':genre'  => $genres[array_rand($genres)],
            ':rating' => number_format(random_int(10, 100) / 10, 1, '.', ''),
        ]);
    }

    $db->commit();
} catch (PDOException $e) {
    if ($db->inTransaction()) {
        $db->rollBack();
    }
    fwrite(STDERR, 'Ошибка вставки: ' . $e->getMessage() . PHP_EOL);
    exit(1);
}

$elapsed = microtime(true) - $start;

$count = (int) $db->query('SELECT COUNT(*) FROM movies')->fetchColumn();

printf('Вставлено строк: %d' . PHP_EOL, ROWS);
printf('Всего строк в таблице movies: %d' . PHP_EOL, $count);
printf('Время вставки: %.3f сек' . PHP_EOL, $elapsed);
printf('Скорость: %.0f строк/сек' . PHP_EOL, ROWS / max($elapsed, 0.000001));
