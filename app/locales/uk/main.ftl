# shared
btn-back = Назад
btn-yes = Так
btn-no = Ні
btn-cancel = Скасувати

## main menu
welcome = Ласкаво просимо до <b>{ $brand }!</b>
btn-how-to-use = Як користуватись?
btn-profile = Профіль
btn-settings = Налаштування
btn-admin-panel = Адмін-панель
usage-guide-text = Гайд доступний по <a href='{$guide_url}'>цьому посиланню</a>.

## profile
profile-text =
    <b>👤 {$user}</b>

    <b>• Зареєстрований</b>: <code>{$registered}</code>
    <b>• Завантажено треків</b>: <code>{$tracks_downloaded}</code>

## settings
settings-text = Налаштування
option-already-selected = Цей варіант вже вибрано.

btn-language = Мова
choose-language = Оберіть мову:
language-changed = 🇺🇦 Мову змінено!

btn-music-engine = Музичний рушій
choose-engine = Оберіть рушій за замовчуванням:
engine-changed = ✅ Рушій за замовчуванням змінено
btn-scrobbling = Скроблінг

btn-track-previews = Превʼю треку
choose-previews = Оберіть вигляд превʼю треку:
previews-changed = ✅ Превʼю треку змінено
previews-already-selected = ☑️ Ця опція вже вибрана

btn-show-covers = Показувати обкладинки
btn-show-mp3-previews = Показувати MP3-фрагменти

feature-not-available = 🔒 Ця функція поки недоступна.

## scrobbling
scrobbling-description =
    <b>Скроблінг</b>

    Увійдіть у свій акаунт Last.fm і отримайте можливість швидко завантажувати треки прослухані в інших плеєрах.
scrobbling-already-setup = Скроблінг вже налаштовано!
scrobbling-enter-username = Введіть ваш юзернейм на Last.fm:
scrobbling-invalid-username = Невірний юзернейм, спробуйте ще раз.
scrobbling-no-data = Немає даних про прослуховування.
scrobbling-is-that-right =
    Останній трек: <i>{ $artist } - { $title }</i>

    Все вірно?
scrobbling-success = ✅ Скроблінг Last.fm налаштовано.
btn-setup-scrobbling = Налаштувати скроблінг
btn-setup-scrobbling-again = Змінити юзернейм

## admin panel
admin-panel-text = Програ́мний руші́й
btn-export-users = Експорт користувачів
btn-mailing = Розсилка
btn-mailing-send = Надіслати
mailing-enter-message = <i>Введіть повідомлення для розсилки:</i>
mailing-enter-buttons =
    <i>Введіть кнопки в такому форматі:</i>

    <code>
    кнопка1 - посилання1
    кнопка2 - посилання2
    { "[...]" }
    </code>

mailing-restricted-content-type = <i>Такий тип контенту не можна розіслати, надішліть інше повідомлення.</i>
mailing-approve-message = <i>Розіслати це всім користувачам?</i>
mailing-invalid-format = <i>Невірний формат, спробуйте ще раз.</i>
mailing-canceled = <i>Скасовано.</i>
mailing-sending = <i>Надсилаю всім користувачам...</i>
mailing-finished = <i>Розсилку завершено ({ $succeed }/{ $all } успішно).</i>

## track info
track-info =
    <blockquote><b><i>{ $artist_name } - { $title }</i></b></blockquote>

    • <b>Рушій</b>: {$engine_emoji}  <code>{$engine_name}</code>
track-info-admin =
    • <b>ID треку</b>: <code>{ $track_id }</code>
    • <b>Завантажив</b>: { $downloaded_by }
track-not-found = Цей трек не завантажувався через { $brand }.
btn-album = Альбом
btn-artist = Виконавець

## inline search
usage-guide-title = Як користуватись розширеним пошуком?
usage-guide-description = Натисніть, щоб відкрити інструкцію.
usage-guide-message =
    <b>Як користуватись розширеним пошуком?</b>

    i dont know
feature-soundcloud-link-search = Пошук за посиланням SoundCloud
feature-yandex-link-search = Пошук за посиланням Яндекс Музики
feature-entity-tracks = Список треків цього виконавця
entity-not-available = Не вдалося дізнатися це в джерела треку.
entity-album-unknown = Джерело не каже, з якого це альбому.
entity-artist-unknown = Джерело не каже, чий це трек.
engine-disabled = Цей рушій зараз вимкнено.
feature-spotify-link-search = Пошук за посиланням Spotify (плейлист/виконавець)
feature-youtube-advanced-search = Розширений пошук по YouTube
not-supported-title = { $feature } поки не підтримується.
not-supported-description = :(
not-supported-message = Ця функція поки недоступна.
setup-scrobbling-title = Скроблінг
setup-scrobbling-description = Налаштуйте скроблінг, щоб миттєво завантажувати те, що слухаєте!
setup-scrobbling-message =
    <b>Скроблінг Spotify</b>

    Налаштуйте ьлициштзцкитзц ТУДУ швидко завантажувати треки з плеєра.

## downloading
invalid-link = Невірне посилання.
downloading = Завантажую...
downloaded = Завантажено!
entity-truncated = Тут забагато треків — качаю перші { $limit }.
batch-already-running = Я ще качаю твій попередній альбом. Дочекайся, поки закінчу.
bot-busy = Зараз качаю одразу декілька альбомів, спробуй за пару хвилин.
btn-search-for-track = Знайти трек
btn-download-all = Завантажити всі треки
btn-downloading = Завантажую...
btn-click-to-download = Натисни, щоб завантажити

## entities
entity-album =
    <b>{$title}</b>
    <i>{$artist_name}</i>
    <a href="{$cover_url}">︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎</a>
entity-playlist =
    <b>{$title}</b>
    <i>{$track_count} треків</i>
    <a href="{$cover_url}">︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎</a>
entity-artist =
    <b>{$name}</b>
    <i>{$listeners} слухачів</i>
    <a href="{$cover_url}">︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎</a>

# other
recognizing = <i>Розпознаю...</i>
not-recognized = <i>Не розпознано!</i>

## support / errors
error-track-unavailable = Трек недоступний для завантаження.
error-track-too-large = Файл більший за 50 МБ — телеграм такі не пропускає. Зазвичай це довгий запис, а не трек.
error-rate-limited = { $provider } тимчасово обмежив запити бота. Спробуй через { $wait } або вибери інше джерело в налаштуваннях.
error-rate-limited-title = { $provider } тимчасово недоступний
error-rate-limited-description = Спробуй через { $wait } або вибери інше джерело
wait-minutes = { $n } хв
wait-hours = { $n } год
support-hint = Якщо проблема лишилась — напиши в підтримку @koshkesupportbot

## support menu
btn-support = Підтримка
btn-write-support = Contact support
support-text =
    <b>Підтримка</b>

    Є питання, баг або трек не завантажується? Напиши нам — відповімо тут же, у телеграмі.

## top
top-title = 🏆 <b>Топ за завантаженнями</b>
top-empty = Поки ніхто нічого не завантажив.

## moderation
unban-notice = 🔓 <b>Тебе розбанили.</b> Ботом знову можна користуватися — з поверненням!
