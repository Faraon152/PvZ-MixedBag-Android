# Проверка архива Mixed Bag 1.0.4

Полученный архив `mixed-bag-1.0.4.zip` содержит `main.pak` размером 113 242 012 байт.
Проверка PAK подтвердила:
- magic после XOR-декодирования: `0xBAC04AC0`;
- версия: `0`;
- 3 438 записей;
- конец таблицы: 154 995 байт;
- сумма данных: 113 087 017 байт;
- длина таблицы и данных точно совпадает с размером архива.

Из `main.pak` извлечён `properties\\resources.xml` (64 154 байта).
Проверка C++-тестами на host:
- AndroidPakFile stream test: PASS;
- Resource manifest unit tests: PASS;
- PAK archive test: PASS (3 438 entries; resources.xml and 2 PNG assets validated);
- Resource manifest test: PASS (741 images, 176 sounds, 21 fonts).

Важно: тесты проверяют чтение PAK и разбор манифеста, а не запуск игры.
В манифесте 741 Image, 176 Sound и 21 Font. Декодер изображений Android в текущем коде
пока поддерживает только PNG; JPG и GIF ещё требуют реализации. Игровая логика,
аудиобэкенд и полноценный рендеринг также не перенесены.
