# shared
btn-back = Назад
btn-yes = Да
btn-no = Нет
btn-cancel = Отмена

## main menu
welcome = Добро пожаловать в <b>{ $brand }!</b>
btn-how-to-use = Как пользоваться?
btn-profile = Профиль
btn-settings = Настройки
btn-admin-panel = Админ-панель
usage-guide-text = Гайд доступен по <a href='{$guide_url}'>этой ссылке</a>.

## profile
profile-text =
    <b>👤 {$user}</b>

    <b>• Зарегистрирован</b>: <code>{$registered}</code>
    <b>• Скачано треков</b>: <code>{$tracks_downloaded}</code>

## settings
settings-text = Настройки
option-already-selected = Эта опция уже выбрана.

btn-language = Язык
choose-language = Выберите язык:
language-changed = 🇷🇺 Язык изменён!

btn-music-engine = Музыкальная платформа
choose-engine = Выберите платформу по умолчанию:
engine-changed = ✅ Движок по умолчанию изменен
btn-scrobbling = Скробблинг

btn-track-previews = Превью треков
choose-previews = Выберите вид превью треков:
previews-changed = ✅ Превью треков изменено
previews-already-selected = ☑️ Эта опция уже выбрана

btn-show-covers = Показывать обложки
btn-show-mp3-previews = Показывать MP3-фрагменты

feature-not-available = 🔒 Эта функция пока недоступна.

## scrobbling
scrobbling-description =
    <b>Скробблинг</b>

    Войдите в свой аккаунт Last.fm и получите возможность быстро скачивать треки прослушанные в других плеерах.
scrobbling-already-setup = Скробблинг уже настроен!
scrobbling-enter-username = Введите ваш юзернейм на Last.fm:
scrobbling-invalid-username = Неверный юзернейм, попробуйте ещё раз.
scrobbling-no-data = Нет данных о прослушиваниях.
scrobbling-is-that-right =
    Последний трек: <i>{ $artist } - { $title }</i>

    Всё верно?
scrobbling-success = ✅ Скробблинг Last.fm настроен.
btn-setup-scrobbling = Настроить скробблинг
btn-setup-scrobbling-again = Изменить юзернейм

## admin panel
admin-panel-text = Админ-панель
btn-export-users = Экспорт пользователей
btn-mailing = Рассылка
btn-mailing-send = Отправить
mailing-enter-message = <i>Введите сообщение для рассылки:</i>
mailing-enter-buttons =
    <i>Введите кнопки в таком формате:</i>

    <code>
    кнопка1 - ссылка1
    кнопка2 - ссылка2
    { "[...]" }
    </code>

mailing-restricted-content-type = <i>Такой тип контента нельзя разослать, отправьте другое сообщение.</i>
mailing-approve-message = <i>Разослать это всем пользователям?</i>
mailing-invalid-format = <i>Неверный формат, попробуйте ещё раз.</i>
mailing-canceled = <i>Отменено.</i>
mailing-sending = <i>Отправляю всем пользователям...</i>
mailing-finished = <i>Рассылка завершена ({ $succeed }/{ $all } успешно).</i>

## track info
track-info =
    <blockquote><b><i>{ $artist_name } - { $title }</i></b></blockquote>

    • <b>Движок</b>: {$engine_emoji}  <code>{$engine_name}</code>
track-info-admin =
    • <b>ID трека</b>: <code>{ $track_id }</code>
    • <b>Скачал</b>: { $downloaded_by }
track-not-found = Этот трек не скачивался через { $brand }.
btn-album = Альбом
btn-artist = Исполнитель

## inline search
usage-guide-title = Как пользоваться расширенным поиском?
usage-guide-description = Нажмите, чтобы открыть руководство.
usage-guide-message = <b>Как пользоваться расширенным поиском?</b>

    i dont know
feature-soundcloud-link-search = Поиск по ссылке SoundCloud
feature-yandex-link-search = Поиск по ссылке Яндекс Музыки
feature-entity-tracks = Список треков этого исполнителя
entity-not-available = Не получилось узнать это у источника трека.
entity-album-unknown = Источник не говорит, из какого это альбома.
entity-artist-unknown = Источник не говорит, чей это трек.
engine-disabled = Этот движок сейчас отключён.
feature-spotify-link-search = Поиск по ссылке Spotify (плейлист/исполнитель)
feature-youtube-advanced-search = Расширенный поиск по YouTube
not-supported-title = { $feature } пока не поддерживается.
not-supported-description = :(
not-supported-message = Эта функция пока недоступна.
setup-scrobbling-title = Скробблинг Spotify
setup-scrobbling-description = Настройте скробблинг, чтобы мгновенно скачивать то, что слушаете!
setup-scrobbling-message = <b>Скробблинг Spotify</b>

    Настройте скробблинг чтобы быстро скачивать треки которые вы слушаете! мямямямя

## downloading
invalid-link = Неверная ссылка.
downloading = Скачиваю...
downloaded = Скачано!
entity-truncated = Тут слишком много треков — качаю первые { $limit }.
batch-already-running = Я ещё качаю твой прошлый альбом. Дождись, пока закончу.
bot-busy = Сейчас качаю сразу несколько альбомов, попробуй через пару минут.
btn-search-for-track = Найти трек
btn-download-all = Скачать все треки
btn-downloading = Скачиваю...
btn-click-to-download = Нажми, чтобы скачать

## entities
entity-album =
    <b>{$title}</b>
    <i>{$artist_name}</i>
    <a href="{$cover_url}">︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎</a>
entity-playlist =
    <b>{$title}</b>
    <i>{$track_count} треков</i>
    <a href="{$cover_url}">︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎</a>
entity-artist =
    <b>{$name}</b>
    <i>{$listeners} слушателей</i>
    <a href="{$cover_url}">︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎</a>

# other
recognizing = <i>Распознаю...</i>
not-recognized = <i>Не распознано!</i>

## support / errors
error-track-unavailable = Трек недоступен для загрузки.
error-track-too-large = Файл больше 50 МБ — телеграм не пропускает такие. Обычно это длинная запись, а не трек.
error-rate-limited = { $provider } временно ограничил запросы бота. Попробуй через { $wait } или выбери другой источник в настройках.
error-rate-limited-title = { $provider } временно недоступен
error-rate-limited-description = Попробуй через { $wait } или выбери другой источник
wait-minutes = { $n } мин
wait-hours = { $n } ч
support-hint = Если проблема осталась — напиши в поддержку @koshkesupportbot

## support menu
btn-support = Поддержка
btn-write-support = Contact support
support-text =
    <b>Поддержка</b>

    Есть вопрос, баг или трек не скачивается? Напиши нам — ответим здесь же, в телеграме.

## top
top-title = 🏆 <b>Топ по загрузкам</b>
top-empty = Пока никто ничего не скачал.

## moderation
unban-notice = 🔓 <b>Тебя разбанили.</b> Ботом снова можно пользоваться — с возвращением!
