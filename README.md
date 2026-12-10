# Palette API — ЛР №6

Тема №32: коллекция цветовых палитр. Python 3, HTTP JSON API, файловое хранилище, Docker, unittest, OpenAPI и GitHub Actions. Код подготовлен с помощью ChatGPT.

## Запуск

```bash
docker run --rm -p 127.0.0.1:8765:8765 -v palette-data:/data ghcr.io/trustmebeer-ux/palette-api:latest
```

Проверка: `curl http://localhost:8765/health`. Docker volume сохраняет палитры между запусками.

Локальная сборка: `docker build -t palette-api .`. Тесты: `python -m unittest -v`.

## API

- `GET /health` — состояние.
- `GET /palettes` — список.
- `POST /palettes` — создание, например `{"name":"Sunset","colors":["#FF8844","#334455"]}`.
- `DELETE /palettes/{id}` — удаление.

Документация: https://trustmebeer-ux.github.io/palette-api/ . При использовании Swagger UI разрешите доступ к локальному серверу, если браузер запросит разрешение. Сервер предназначен для локальной учебной демонстрации, без аутентификации.

Pull Request запускает тесты; push в main после тестов публикует документацию на Pages и образ в GHCR.

Автоматические проверки CI/CD.
