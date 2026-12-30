# Результаты полного сравнения Reanimation Mixed Bag и vanilla

Источник: артефакт CI #34 `mixedbag-reanimation-delta-report`, SHA-256
`1983de06d0313ef100108219bb748fc6ea1036df4ed00918ccf99331fe011dfb`.

## Общая статистика

- Mixed Bag: 190 reanimation definitions.
- Vanilla baseline: 146.
- Сопоставлено: 144.
- Изменено: 144 из 144 сопоставленных.
- Только в Mixed Bag: 46.
- Только в vanilla: 2.
- Добавлено tracks: 62.
- Удалено tracks: 5.
- Изменено tracks: 2 411.
- Изменено keyframes: 386 689.

Сравнение учитывает имена tracks, FPS, порядок keyframes и поля трансформации/визуальных данных. Это карта отличий анимационных ресурсов, не карта игровых алгоритмов.

## 46 reanimation-наборов, которых нет в vanilla baseline

Это не просто дополнительные tracks у старых объектов. В Mixed Bag есть отдельные наборы анимаций для новых существ и растений:

**Растения и эффекты:** `beet`, `bubbleshroom`, `bunnychillypepper`, `buttercup`, `candypea`, `chilly_pepper`, `explode_o_nut`, `fanilla`, `fireworks`, `iceburg`, `lemonaid`, `mistshroom`, `mortarshroom`, `popcorn`, `snowshroom`, `springbean`, `stoolshroom`, `sweetpea`, `tomatopult`, `vampshroom`.

**Зомби:** `zombie_baseball`, `zombie_blackfootball`, `zombie_ice`, `zombie_scout`, `zombie_scout_fire`, `zombie_summer`, `zombie_tombstone`, `zombie_trucker`, `zombie_trucker_barrel`, `zombie_vimpire`, `zombie_winter`.

**Остальные окружение/служебные наборы:** `bushes3`, `bushes3w`, `bushes4`, `bushes4w`, `bushes5`, `bushes5w`, `dizzy`, `healparticles`, `night_bushes3`, `night_bushes4`, `night_bushes5`, `placeholderreanim`, `sunflower_ds`, `sunflower_tombstone`.

Два набора из vanilla baseline отсутствуют в Mixed Bag: `zombatar_zombie_head` и `zombie_dancer`. Первое согласуется с уже отключённой неподдерживаемой загрузкой Zombatar. Второе требует отдельной проверки использования, прежде чем считать его ошибкой или удалять код.

## Новые tracks по объектам

| Объект | Добавленные tracks | Что подтверждает |
|---|---|---|
| `zombie` | `anim_bash`, `anim_brick`, `anim_screendoor_whitewater` | Новая анимация Brickhead, bash и вариант screen-door в воде |
| `zombie_balloon` | `anim_swim`, `anim_waterdeath`, `anim_waterpop`, `Zombie_duckytube`, `Zombie_duckytube_back`, `whitewater` | Полный дополнительный набор водных визуальных состояний Balloon Zombie |
| `zombie_imp` | `anim_dance`, `anim_eat_water`, `anim_idle`, `anim_land_water`, `anim_swim`, `anim_waterdeath`, водные attachment tracks | Водные состояния и дополнительные анимации Imp |
| `zombie_jackbox` | `anim_swim`, `anim_waterdeath`, `Zombie_duckytube`, `whitewater` | Дополнительные водные визуальные состояния Jack-in-the-Box |
| `zombie_digger` | `Zombie_digger_rise2` ... `Zombie_digger_rise6` | Пять отдельных rise-вариантов; старый `Zombie_digger_rise` удалён |
| `seashroom` | `anim_shooting_aquarium`, `anim_sleep_aquarium` | Дополнительные состояния Sea-shroom |
| `tanglekelp` | `anim_grab_land`, `anim_idle_land`, `Tanglekelp_dirt`, `Tanglekelp_ground_kelp` | Наземные варианты анимации и окружения Tangle Kelp |
| `sunflower` | `anim_face`, `anim_sleep`, `anim_yawn`, `SunFlower_blink`, `SunFlower_head_yawn`, `SunFlower_mouth` | Дополнительные мимика и idle-состояния |
| `twinsunflower` | `anim_sleep`, `anim_yawn`, два комплекта head/mouth yawn tracks | Аналогичные состояния для обеих голов |

Также изменены многочисленные существующие tracks у большинства зомби и растений. Среди заметных наборов: Digger, Snorkel, Dolphin Rider, Jack-in-the-Box, Newspaper Zombie, Ladder Zombie, Pogo Zombie, Pole Vaulter, Gargantuar, Yeti, Zamboni, Peashooter, Cabbage-pult, Chomper, Snow Pea, Split Pea, Threepeater, Torchwood, Potato Mine, Jalapeno и Spikerock.

## Что уже подключено в движок

- Brickhead: добавлены тип зомби, тип брони, загрузка Brickhead image/sound/particle ресурсов, стадии повреждения брони и снятие брони. Баланс и появление пока намеренно заблокированы неподтверждёнными параметрами.
- Imp: `anim_eat_water` и `anim_land_water` подключены с проверкой TrackExists и vanilla fallback.
- Balloon Zombie: `anim_waterpop` подключён при потере шара в pool row, если track присутствует; иначе остаётся vanilla `anim_pop`. Это визуальная интеграция по структуре состояний и имени нового track, её точное соответствие GOTY executable ещё нужно подтвердить.
- M3 animation layer: `anim_brick` скрывается в общем наборе слоёв, чтобы не показываться у обычных зомби.

## Следующие точки переноса

1. **Balloon Zombie:** сопоставить `PHASE_BALLOON_FLYING`, `PHASE_BALLOON_POPPING`, посадку и pool death с новыми `anim_waterpop`, `anim_swim`, `anim_waterdeath`. Нельзя включать эти tracks только по факту их наличия: нужно восстановить точное условие из Mixed Bag executable.
2. **Jack-in-the-Box:** проверить его pool/flyer state flow и подключить подтверждённые водные переходы с vanilla fallback.
3. **Digger:** изучить пять новых rise-вариантов и установить, являются ли они стадиями одного перехода, случайными вариантами или зависят от окружения. Не подменять их случайным выбором.
4. **Snorkel и Dolphin Rider:** проверить уже существующие отдельные водные state machines. Не переносить на них логику Imp.
5. **Растения:** отдельно проверить Sea-shroom и Tangle Kelp, затем новые idle/face состояния Sunflower и Twin Sunflower. Новые tracks не доказывают наличие новых атак.
6. **Остальные зомби и снаряды:** сопоставлять каждую новую атаку с Projectile/Plant/Zombie code, а не только подключать animation.

## Ограничения

- `source-fallback.zip` и PAK содержат визуальные определения, но не C++-условия запуска новых состояний.
- Отчёт не определяет точные характеристики, damage flags, wave weights, projectile collision rules, cooldowns или Quick Play progression.
- Для переноса поведения требуется статический анализ патченного GOTY executable. Строки/RTTI сами по себе недостаточны.
- Нельзя считать успешную компиляцию доказательством того, что новая механика уже работает в игре.
