"""Сборка, проверка и отдельная публикация образа PostgreSQL. Нужен Python 3.9+."""
import argparse
from html import escape
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time
from urllib import request, error

ROOT = Path(__file__).resolve().parent
PORT = "http://127.0.0.1:8001/"
VARS = ("DB_PASSWORD", "DB_ROOT_PASSWORD", "PG_OWNER_PASSWORD", "PG_READER_PASSWORD")
SERVICES = {"www", "db", "postgresql", "phpmyadmin"}


def ensure_env():
    path = ROOT / ".env"
    if not path.exists():
        with path.open("x", encoding="ascii") as output:
            if os.name == "posix":
                os.chmod(path, 0o600)
            for key in VARS:
                output.write(f"{key}={secrets.token_hex(24)}\n")
        print("Создан локальный .env. Не публикуйте его и храните вместе с данными стенда.")


def compose(*args, capture=False, username=None):
    env = os.environ.copy()
    if username:
        env["DOCKERHUB_USER"] = username
    cmd = ["docker", "compose", "--env-file", ".env", "-f", "docker-compose.yml", *args]
    p = subprocess.run(cmd, check=True, cwd=ROOT, env=env, encoding="utf-8",
                       stdout=subprocess.PIPE if capture else None)
    return p.stdout if capture else ""


def get(url):
    client = request.build_opener(request.ProxyHandler({}))
    for attempt in range(25):
        try:
            with client.open(url, timeout=6) as result:
                if result.status == 200:
                    return result.read().decode("utf-8")
        except (OSError, error.URLError):
            if attempt == 24:
                raise
        time.sleep(2)
    raise RuntimeError(f"Нет ответа от {url}")


def postgres_image():
    cid = compose("ps", "-q", "postgresql", capture=True).strip()
    if not re.fullmatch(r"[a-f0-9]{12,64}", cid):
        raise RuntimeError("Не удалось определить контейнер PostgreSQL")
    image_id = subprocess.check_output(
        ["docker", "inspect", "--format={{.Image}}", cid], text=True
    ).strip()
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", image_id):
        raise RuntimeError("Не удалось определить образ PostgreSQL")
    return image_id


def check():
    services = set(compose("ps", "--status", "running", "--services", capture=True).split())
    if not SERVICES.issubset(services):
        raise RuntimeError("Не запущены: " + ", ".join(sorted(SERVICES - services)))
    print("Контейнеры запущены: " + ", ".join(sorted(services)))
    html = get(PORT)
    if html.count("<table ") != 2 or not all(name in html for name in ("MySQL", "PostgreSQL")):
        raise RuntimeError("На странице нет обеих таблиц")
    data = json.loads(get(PORT + "?format=json"))
    mysql = compose("exec", "-T", "db", "sh", "-ec",
                    'MYSQL_PWD="$MYSQL_PASSWORD" mysql -u"$MYSQL_USER" -N -B '
                    '--default-character-set=utf8mb4 "$MYSQL_DATABASE" '
                    '-e "SELECT id, name FROM Person ORDER BY id"', capture=True)
    pg = compose("exec", "-T", "postgresql", "sh", "-ec",
                 'PGPASSWORD="$PG_READER_PASSWORD" psql -h 127.0.0.1 -U lab_reader '
                 '-d "$POSTGRES_DB" -At -F "\t" -v ON_ERROR_STOP=1 '
                 '-c "SELECT id, name FROM public.person ORDER BY id"', capture=True)
    for name, result in (("mysql", mysql), ("postgresql", pg)):
        actual = [(int(r["id"]), str(r["name"])) for r in data[name]]
        expected = [(int(i), n) for i, n in (line.split("\t", 1) for line in result.splitlines())]
        if not actual or actual != expected:
            raise RuntimeError(f"Данные PHP и SQL для {name} не совпадают или таблица пуста")
        rendered = [f"<td>{i}</td><td>{escape(n).replace('&#x27;', '&#039;')}</td>" for i, n in expected]
        section = html.split(f'<section class="{name}">')[-1].split('</section>')[0]
        if any(row not in section for row in rendered):
            raise RuntimeError(f"В таблице {name} на странице отсутствует строка из базы")
        print(f"{name}: получено {len(actual)} записей. PHP и SQL совпадают.")
    pma = get("http://127.0.0.1:8000/")
    if "phpmyadmin" not in pma.lower():
        raise RuntimeError("Не найдена страница phpMyAdmin")
    print("phpMyAdmin доступен. Откройте " + PORT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["up", "check", "stop", "publish", "from-hub", "init"], nargs="?", default="up")
    parser.add_argument("username", nargs="?", help="Логин Docker Hub для publish или from-hub")
    args = parser.parse_args()
    action, user = args.action, args.username
    if action in ("publish", "from-hub"):
        if not user or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,39}", user):
            parser.error("Укажите логин Docker Hub после команды")
    elif user:
        parser.error("Логин нужен только для publish и from-hub")
    if action in ("up", "init", "from-hub"):
        ensure_env()
    if action == "init":
        return
    if not (ROOT / ".env").exists():
        raise RuntimeError("В этой папке нет .env. Для нового стенда сначала выполните python lab.py")
    compose("config", "--quiet", username=user)
    if action == "stop":
        compose("down")
        return
    if action == "publish":
        check()
        local_id = postgres_image()
        tag = f"{user}/evik-postgres:1.0"
        subprocess.run(["docker", "tag", local_id, tag], check=True)
        subprocess.run(["docker", "push", tag], check=True)
        path = ROOT / "docker-compose.yml"
        conf = path.read_text(encoding="utf-8")
        line = f"    image: ${{DOCKERHUB_USER:-{user}}}/evik-postgres:1.0"
        updated, count = re.subn(r"(?m)^    image: .*?/evik-postgres:1\.0$", line, conf)
        if count == 1 and updated != conf:
            path.write_text(updated, encoding="utf-8")
            print("Логин добавлен в docker-compose.yml. Сохраните изменение в Git.")
        print(f"https://hub.docker.com/r/{user}/evik-postgres")
        return
    if action in ("up", "from-hub"):
        if action == "from-hub":
            compose("pull", "postgresql", username=user)
            compose("build", "www", username=user)
        else:
            compose("build", "postgresql", "www")
        compose("up", "--detach", "--no-build", "--wait", "--wait-timeout", "240", username=user)
    check()


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, RuntimeError, ValueError, KeyError, TypeError) as exc:
        sys.exit(f"Проверка остановлена. {exc}")
