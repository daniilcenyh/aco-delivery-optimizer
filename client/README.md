# Клиент — оптимизация маршрута доставки

Одностраничное React-приложение для построения оптимального маршрута курьера через REST API бэкенда (`POST /optimize`).

## Стек

- React 18+ / TypeScript / Vite
- TailwindCSS (via `@tailwindcss/vite` — отдельный `postcss.config.js` не нужен)
- Leaflet + react-leaflet (OpenStreetMap)
- React Context + useReducer
- react-hook-form + zod
- axios

## Требования

- Node.js 18+
- Запущенный бэкенд на `http://localhost:8000` (см. корневой README проекта)

## Установка и запуск

```bash
cd client
npm install
npm run dev
```

Приложение откроется на [http://localhost:5173](http://localhost:5173).

**Если `npm run dev` сразу завершается без сообщения `VITE ready`**, запустите напрямую:

```bash
node ./node_modules/vite/bin/vite.js
```

или в Windows:

```bat
dev.bat
```

Частая причина — баг npm 11 на Windows/Git Bash; в проекте добавлен `client/.npmrc` с `script-shell=cmd.exe`.

## Переменные окружения

Скопируйте `.env.example` в `.env` при необходимости:

```env
VITE_API_URL=http://localhost:8000
```

## Сборка для production

```bash
npm run build
npm run preview
```

## Функциональность

- Ввод координат депо и списка заказов (ID, координаты, время обслуживания, приоритет, обязательность)
- Лимит времени смены (секунды / минуты)
- Отправка запроса на `/optimize` (матрица расстояний вычисляется на бэкенде)
- Карта с маркерами, полилинией маршрута и нумерацией точек
- Сводка результатов и таблица последовательности
- Сохранение формы в `localStorage`
- Обработка ошибок API и сетевых сбоев

## Структура

```
src/
├── components/     # UI-компоненты
├── context/        # React Context + reducer
├── hooks/          # useOptimize, useLocalStorage
├── services/       # HTTP-клиент
├── types/          # TypeScript-типы API
└── utils/          # валидация, геометрия
```
