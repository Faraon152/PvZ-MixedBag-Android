# Сборка APK через GitHub Actions

## Важно: игровой архив больше 100 МБ

GitHub не принимает обычные Git-файлы размером более 100 МБ. Поэтому `*.pak` уже настроены на Git LFS через `.gitattributes`. Перед первой загрузкой установите Git LFS и выполните `git lfs install`. Если загружаете файлы через браузер, не пытайтесь добавить `main.pak` обычной загрузкой: используйте Git LFS через Git-клиент.

## Загрузка проекта

1. Создайте **Private** репозиторий `PvZ-MixedBag-Android`.
2. Распакуйте архив и откройте папку `PvZ_MixedBag_Android_Native_Starter`.
3. Загрузите в репозиторий всё содержимое этой папки, включая скрытые `.github` и `.gitattributes`.
4. Убедитесь, что оба `main.pak` отслеживаются Git LFS. Git LFS должен быть установлен до `git add`.
5. Отправьте файлы в ветку `main` или `master`.

Пример команд из корня проекта:

```bash
git lfs install
git init
git add .
git commit -m "Initial Android port project"
git branch -M main
git remote add origin https://github.com/ВАШ_АККАУНТ/PvZ-MixedBag-Android.git
git push -u origin main
```

## Запуск сборки

1. Откройте вкладку **Actions** и разрешите запуск workflows, если GitHub попросит.
2. Выберите workflow **Android APK** → **Run workflow** → **Run workflow**.
3. Откройте завершившийся запуск и скачайте artifact `PvZ-MixedBag-Android-debug`.

Workflow скачивает LFS-объекты, устанавливает JDK 17, Android SDK Platform 35, NDK 27.0.12077973, CMake 3.22.1 и Gradle 8.7. Затем выполняет host-side проверки и запускает `:app:assembleDebug`.

У Git LFS есть отдельные лимиты хранения и трафика, зависящие от тарифа GitHub. Если лимита не хватит, отправка архива или checkout в Actions остановится.

## Что будет в APK

Успешная сборка даст APK текущего нативного прототипа. Это пока не полноценная игра: на экране демонстрируются две игровые текстуры; игровой цикл, поле, растения, зомби, волны, звук и прочие системы ещё не перенесены.
