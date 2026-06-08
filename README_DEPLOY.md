# Деплой проекта

Проект подготовлен для Django-хостинга с переменными окружения.

## Переменные окружения

Скопируйте значения из `.env.example` в настройки хостинга и замените:

- `SECRET_KEY` - длинный секретный ключ.
- `ALLOWED_HOSTS` - домен сайта без `https://`.
- `CSRF_TRUSTED_ORIGINS` - домен сайта с `https://`.
- `DATABASE_URL` - строка подключения к PostgreSQL.
- `DEBUG=False` - обязательно для продакшена.

## Команды на хостинге

Установка зависимостей:

```bash
pip install -r requirements.txt
```

Миграции базы:

```bash
python manage.py migrate
```

Сборка статики:

```bash
python manage.py collectstatic --noinput
```

Запуск:

```bash
gunicorn cookbook_project.wsgi:application
```

Для Render/Railway/Heroku-совместимых платформ команда запуска уже описана в `Procfile`.

## Локальный запуск после изменений

Если локальное виртуальное окружение сломалось или Python был переустановлен, создайте его заново:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

## Важно про картинки

Пользовательские изображения рецептов лежат в `media/`. На хостинге нужно выбрать платформу с постоянным диском или подключить внешнее хранилище. Иначе загруженные картинки могут пропадать после перезапуска сервера.
