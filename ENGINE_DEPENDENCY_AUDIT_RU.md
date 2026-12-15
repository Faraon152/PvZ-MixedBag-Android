# Статическая карта зависимостей игрового движка PvZ

Проверено по исходникам reference-репозитория `ruslan831/PlantsVsZombies-decompilation`. Это статический аудит; правила `AGENTS.md` соблюдаются: reference-репозиторий не собирается и не изменяется.

## 1. Что показали заголовки

| Узел | Подтверждённая роль | Платформенная связанность / риск |
|---|---|---|
| `main.cpp` | Windows entry point: `WinMain`, создаёт `LawnApp`, вызывает `Init/Start/Shutdown` | Высокая: заменить точку входа Android lifecycle, не переносить WinMain |
| `LawnApp` | Верхнеуровневое состояние приложения; владеет/связывает Board, экраны, звук, профиль, музыку, эффекты, reanimation | Высокая: наследуется от `SexyApp`, содержит `HICON`, registry/URL/window hooks |
| `Board` | Игровое поле; содержит массивы Zombies, Plants, Projectiles, Coins, LawnMowers, GridItems; отвечает за состояние уровня, волны, сохранение и рендер-порядок | Средняя/высокая: наследуется от UI Widget и ButtonListener; использует Graphics, WidgetManager, часы и файловые функции |
| `Plant` | Игровая сущность растения, множество состояний и специальных действий | Средняя: наследуется от GameObject; графика через Graphics/Reanimation |
| `Zombie` | Игровая сущность зомби, состояния, части тела, движение и атаки | Средняя: наследуется от GameObject; графика/анимации и игровые эффекты |
| `Projectile` | Снаряд: положение, скорость, ускорение, тип, столкновения, урон и цель | Ниже, чем у Board: наследуется от GameObject; логика может быть отделена от Draw |
| `SexyAppBase` | Базовая инфраструктура приложения и UI framework | Очень высокая: `Common.h` включает Windows headers; типы MSG/HWND и оконные сообщения |
| `SoundManager` | Абстракция звука, но интерфейс всё ещё содержит HWND и Windows cooperative-window API | Высокая: контракт требует Android-specific backend или очистки интерфейса |
| `SaveGameContext` | Сериализация Board, reanimation, частиц и trail в Buffer | Средняя: полезную сериализацию можно сохранить, но файловые пути и ресурсные ссылки надо адаптировать |

## 2. Конкретные факты из исходников

### Точка входа и приложение
- `main.cpp` использует `WinMain(HINSTANCE, ..., LPSTR, ...)`.
- После создания `LawnApp` исходная программа выбирает рабочую директорию по наличию `properties\\resources.xml`, затем вызывает `Init()`, `Start()`, `Shutdown()`.
- `LawnApp` наследуется от `SexyApp`; в его заголовке есть ссылки на Board, TitleScreen, GameSelector, SeedChooserScreen, ChallengeScreen, музыку, sound system, профиль, reanimation cache и particle/effect systems.
- В `LawnApp` есть поле `HICON mBigArrowCursor`, а виртуальные методы включают фокус, registry, URL, dialogs, screen mode и app update. Android-порту не нужно переносить Windows cursor/window/registry реализацию буквально.

### Board и сущности
- `Board` наследуется от `Widget` и `ButtonListener`.
- В конструкторе Board инициализируются DataArray для Zombies, Plants, Projectiles, Coins, LawnMowers и GridItems.
- В Board есть поля состояния уровня, паузы, волн, поля, счётчиков, эффектов, tutorial, курсора и интерфейсных кнопок.
- В `Board.cpp` сохранение вызывает `LawnSaveGame`, создание папок — `MkDir`, время/статистику — Windows-подобные tick APIs.
- `Plant`, `Zombie`, `Projectile` — отдельные GameObject-derived типы. У Projectile в заголовке явно отделимы данные движения/столкновений от методов Draw.

### Framework
- `SexyAppFramework/Common.h` напрямую включает `windows.h`, `shellapi.h`, `mmsystem.h`.
- `SexyAppBase.h` использует `MSG` в `WindowsMessageList` и объявляет платформенные подсистемы, включая DDInterface.
- `SoundManager.h` включает `windows.h` и предоставляет `SetCooperativeWindow(HWND, bool)`. Даже интерфейс звука не полностью платформенно-независим.
- `Widget.h` использует `Graphics` и методы UI Update/Draw, поэтому перенос всего UI framework одновременно с логикой Board резко увеличит объём первого этапа.

## 3. Архитектурный вывод

Не начинать с компиляции всего `SexyAppFramework` и не делать массовую замену `windows.h`. Это создаст слишком большой недифференцированный пласт ошибок.

Более безопасная стратегия — вертикальный срез:

1. Сначала отделить чистую модель уровня и сущности от отрисовки и UI.
2. Сохранить оригинальные алгоритмы обновления Board/Plant/Zombie/Projectile, где это возможно.
3. Временно дать этим системам тонкие адаптеры времени, случайных чисел, файлов/сохранений и событий.
4. Подключить рендеринг через существующий Android OpenGL ES backend отдельным слоем.
5. Переносить UI и меню после того, как минимальная игровая симуляция проходит тесты.

Это не означает, что текущие классы уже можно скомпилировать отдельно: include-граф и определения зависимостей ещё нужно исследовать глубже.

## 4. Следующие файлы для статического анализа

Приоритетный порядок:
1. `Lawn/GameObject.h` — базовый контракт игровых сущностей.
2. `Lawn/Board.h` и методы `Board::Update`, `Board::UpdateGame`, `Board::Draw` — фактический цикл обновления.
3. `Lawn/Plant.h/.cpp`, `Lawn/Zombie.h/.cpp`, `Lawn/Projectile.h/.cpp` — зависимости логики от Draw/Graphics.
4. `SexyAppFramework/SexyAppBase.h/.cpp` — какие сервисы реально обязательны при запуске.
5. `Lawn/System/SaveGame.cpp`, `PakLib/PakInterface.cpp` — перенос файлового слоя.
6. `Sexy.TodLib/Reanimator.*` и `TodParticle.*` — анимации и эффекты после базовой симуляции.

## 5. Границы подтверждения

- Эта карта описывает базовую декомпиляцию из reference-репозитория, а не подтверждённую точную реализацию Mixed Bag 1.0.4.
- Совместимость бинарного EXE с XDelta-патчами пока не подтверждена.
- Наличие ресурсов в `main.pak` не доказывает, что игровая логика мода совпадает с базовой декомпиляцией.
- Никакие исходники reference-репозитория не копировались и не изменялись этим аудитом.


## 6. Дополнительная проверка реального update path

После чтения фрагментов `Board.cpp` и заголовков сущностей уточнён порядок:

- `Board::Update()` сначала вызывает `Widget::Update()`, обновляет cutscene, mouse position, эффекты, tutorial, UI-кнопки и слои.
- Затем, если нет паузы/time-stop, выполняет обновление grid items, fwoosh, `UpdateGame()`, fog, challenge и последовательности завершения уровня.
- `Board::UpdateGame()` вызывает `UpdateGameObjects()`, затем при активной игровой сцене обновляет основной счётчик, генерацию солнца, генерацию зомби, лёд, fog/timers и progress meter.
- `Board::Draw(Graphics*)` отдельно выполняет отрисовку игровых объектов и использует Windows tick counter для FPS-статистики.
- У `Plant`, `Zombie`, `Projectile` методы `Update()` и `Draw(Graphics*)` разделены на уровне API. Это хороший шов для адаптации, но их update-код всё ещё обращается к Board, LawnApp, reanimation, particles, sound и другим системам.
- `GameObject` хранит ссылки на `LawnApp*` и `Board*`, базовую геометрию/строку/render order и предоставляет методы Draw через `Graphics*`. Значит, даже базовая сущность не полностью изолирована от приложения и графического framework.

### Практическое следствие

Нельзя безопасно взять только `Plant.cpp` или `Zombie.cpp` и добавить в текущий CMake: их include и runtime dependencies проходят через Board, LawnApp, Resources, TodLib и SexyAppFramework. Минимальный вертикальный срез должен сначала определить необходимые сервисы и типы, а затем либо предоставить совместимые узкие интерфейсы, либо адаптировать вызовы в отдельных Android-файлах.

Также нельзя просто вызывать `Board::UpdateGame()` из нового цикла: до него нужны инициализированные объекты и сервисы Board, а сама функция вызывает широкий набор подсистем. Сначала потребуется перенести/реализовать корректную инициализацию и контролируемый набор update dependencies.
