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
if (($_GET['format'] ?? '') === 'json') {
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode($tables, JSON_UNESCAPED_UNICODE | JSON_THROW_ON_ERROR);
    exit;
}
header('Content-Type: text/html; charset=utf-8');
require __DIR__ . '/view.php';
