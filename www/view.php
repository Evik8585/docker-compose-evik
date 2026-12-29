<?php
declare(strict_types=1);
if (!isset($tables, $sources)) {
    http_response_code(404);
    exit;
}
function html(string $s): string {
    return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}
?>
<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Список имён · MySQL и PostgreSQL</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
<main>
  <header>
    <div><p class="label">DOCKER COMPOSE &nbsp; / &nbsp; PHP</p>
    <h1>Список имён</h1></div>
    <a class="reload" href="./">Обновить данные</a>
  </header>
  <div class="grid">
  <?php foreach ($tables as $key => $people): ?>
    <section class="<?= html($key) ?>">
      <h2><?= html($sources[$key][0]) ?></h2>
      <?php if ($people === null): ?>
        <p class="error" role="alert">Запрос не выполнен. Проверьте подключение к базе.</p>
      <?php else: ?>
        <p class="status">Получено записей — <?= count($people) ?></p>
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
  <footer><span>Таблица Person</span><a href="?format=json">Открыть JSON</a></footer>
</main>
</body>
</html>
