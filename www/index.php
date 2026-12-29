<?php
declare(strict_types=1);

function readPeople(string $dsn, string $userKey, string $passwordKey, string $query): array
{
    $pdo = new PDO($dsn, getenv($userKey), getenv($passwordKey), [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
    ]);
    return $pdo->query($query)->fetchAll();
}

$sources = [
    'mysql' => [
        'MySQL', 'mysql:host=db;port=3306;dbname=' . getenv('MYSQL_DATABASE') . ';charset=utf8mb4',
        'MYSQL_USER', 'MYSQL_PASSWORD', 'SELECT id, name FROM Person ORDER BY id',
    ],
    'postgresql' => [
        'PostgreSQL', 'pgsql:host=postgresql;port=5432;connect_timeout=4;dbname=' . getenv('PGDATABASE'),
        'PGUSER', 'PGPASSWORD', 'SELECT id, name FROM public.person ORDER BY id',
    ],
];

$tables = [];
$ready = true;
foreach ($sources as $key => [$title, $dsn, $user, $password, $query]) {
    try {
        $tables[$key] = readPeople($dsn, $user, $password, $query);
    } catch (PDOException $error) {
        $tables[$key] = null;
        $ready = false;
        error_log($title . ' query failed, SQLSTATE ' . $error->getCode());
    }
}

header('Cache-Control: no-store');
if (!$ready) {
    http_response_code(503);
}
header('Content-Type: text/html; charset=utf-8');

function html(string $s): string {
    return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}
?>
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>MySQL и PostgreSQL</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
<main>
  <header>
    <h1>Таблица Person</h1>
    <a class="reload" href="./">Обновить</a>
  </header>
  <div class="grid">
  <?php foreach ($tables as $key => $people): ?>
    <section class="<?= html($key) ?>">
      <h2><?= html($sources[$key][0]) ?></h2>
      <?php if ($people === null): ?>
        <p class="error" role="alert">Запрос не выполнен. Проверьте подключение к базе.</p>
      <?php else: ?>
        <p class="status">Строк в таблице: <?= count($people) ?></p>
        <table aria-label="<?= html($sources[$key][0]) ?>">
          <thead><tr><th scope="col">ID</th><th scope="col">Имя</th></tr></thead>
          <tbody>
          <?php foreach ($people as $person): ?>
            <tr><td><?= (int) $person['id'] ?></td><td><?= html($person['name']) ?></td></tr>
          <?php endforeach; ?>
          </tbody>
        </table>
      <?php endif; ?>
    </section>
  <?php endforeach; ?>
  </div>
</main>
</body>
</html>
