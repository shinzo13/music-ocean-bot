# shared
btn-back = Back
btn-yes = Yes
btn-no = No
btn-cancel = Cancel

## main menu
welcome = Welcome to <b>{ $brand }!</b>
btn-how-to-use = How to use?
btn-profile = Profile
btn-settings = Settings
btn-admin-panel = Admin panel
usage-guide-text = Usage guide is available via <a href='{$guide_url}'>this link</a>.

## profile
profile-text =
    <b>👤 {$user}</b>

    <b>• Registered</b>: <code>{$registered}</code>
    <b>• Tracks downloaded</b>: <code>{$tracks_downloaded}</code>

## settings
settings-text = Settings
option-already-selected = This option is already selected.


btn-language = Language
choose-language = Choose language:
language-changed = 🇬🇧 Language changed!

btn-music-engine = Music engine
choose-engine = Choose a default engine to use:
engine-changed = ✅ Engine changed successfully
btn-scrobbling = Scrobbling

btn-track-previews = Track previews
choose-previews = Choose track preview appearance:
previews-changed = ✅ Track preview options changed successfully
previews-already-selected = ☑️ This option is already selected

btn-show-covers = Show covers
btn-show-mp3-previews = Show MP3 previews

feature-not-available = 🔒 This feature is not available at the moment.

## scrobbling
scrobbling-description =
    <b>Scrobbling</b>

    Log in into your Last.fm account and get ability to quickly download tracks you have listened to in other players.
scrobbling-already-setup = Scrobbling is already configured!
scrobbling-enter-username = Enter your Last.fm username:
scrobbling-invalid-username = Invalid username, try again.
scrobbling-no-data = No listening data available.
scrobbling-is-that-right =
    Last track: <i>{ $artist } - { $title }</i>

    Is that right?
scrobbling-success = ✅ Last.fm scrobbling successfully set up.
btn-setup-scrobbling = Setup scrobbling
btn-setup-scrobbling-again = Edit username

## admin panel
admin-panel-text = Admin panel
btn-export-users = Export users
btn-mailing = Mailing
btn-mailing-send = Send
mailing-enter-message = <i>Send a message for mailing:</i>
mailing-enter-buttons =
    <i>Enter buttons formatted in this way:</i>

    <code>
    button1 - link1
    button2 - link2
    { "[...]" }
    </code>

mailing-restricted-content-type = <i>This content type can't be mailed, send another message.</i>
mailing-approve-message = <i>Send this to all users?</i>
mailing-invalid-format = <i>Invalid format, try again.</i>
mailing-canceled = <i>Canceled.</i>
mailing-sending = <i>Sending to all users...</i>
mailing-finished = <i>Mailing finished ({ $succeed }/{ $all } succeeded).</i>

## track info
track-info =
    <blockquote><b><i>{ $artist_name } - { $title }</i></b></blockquote>

    • <b>Engine</b>: {$engine_emoji}  <code>{$engine_name}</code>
track-info-admin =
    • <b>Track ID</b>: <code>{ $track_id }</code>
    • <b>Downloaded by</b>: { $downloaded_by }
track-not-found = This track was not downloaded via { $brand }.
btn-album = Album
btn-artist = Artist

## inline search
usage-guide-title = How to use advanced search?
usage-guide-description = Click here to see the usage guide.
usage-guide-message =
    <b>How to use advanced search?</b>

    i dont know
feature-soundcloud-link-search = SoundCloud link search
feature-yandex-link-search = Yandex Music link search
feature-entity-tracks = Track list for this entity
entity-not-available = Could not get this from the track's source.
entity-album-unknown = The source does not say which album this is from.
entity-artist-unknown = The source does not say whose track this is.
engine-disabled = This engine is currently switched off.
feature-spotify-link-search = Spotify playlist/artist link search
feature-youtube-advanced-search = YouTube-based advanced search
not-supported-title = { $feature } is not supported at the moment.
not-supported-description = :(
not-supported-message = This feature is not supported yet.
setup-scrobbling-title = Spotify scrobbling
setup-scrobbling-description = Set up scrobbling to instantly download tracks you're listening to!
setup-scrobbling-message =
    <b>Spotify scrobbling</b>

    Log in into your Spotify account and get ability to quickly download tracks from your player.

## downloading
invalid-link = Invalid link.
downloading = Downloading...
downloaded = Downloaded!
entity-truncated = Too many tracks here — downloading the first { $limit }.
batch-already-running = I'm still downloading your previous album. Wait until it's done.
bot-busy = I'm downloading several albums right now, try again in a couple of minutes.
btn-search-for-track = Search for track
btn-download-all = Download all tracks
btn-downloading = Downloading...
btn-click-to-download = Click to download

## entities
entity-album =
    <b>{$title}</b>
    <i>{$artist_name}</i>
    <a href="{$cover_url}">︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎</a>
entity-playlist =
    <b>{$title}</b>
    <i>{$track_count}</i>
    <a href="{$cover_url}">︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎</a>
entity-artist =
    <b>{$name}</b>
    <i>{$listeners} listeners</i>
    <a href="{$cover_url}">︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎︎</a>

# other
recognizing = <i>Recognizing...</i>
not-recognized = <i>Not recognized!</i>

## support / errors
error-track-unavailable = This track is unavailable for download.
error-track-too-large = The file is over 50 MB — telegram won't take it. That's usually a long recording rather than a track.
error-rate-limited = { $provider } is limiting the bot's requests for now. Try again in { $wait } or pick another source in the settings.
error-rate-limited-title = { $provider } is unavailable for now
error-rate-limited-description = Try again in { $wait } or pick another source
wait-minutes = { $n } min
wait-hours = { $n } h
support-hint = Still not working? Contact support @koshkesupportbot

## support menu
btn-support = Support
btn-write-support = Contact support
support-text =
    <b>Support</b>

    Got a question, a bug, or a track won't download? Message us — we'll reply right here in Telegram.

## top
top-title = 🏆 <b>Top by downloads</b>
top-empty = Nobody has downloaded anything yet.

## moderation
unban-notice = 🔓 <b>You're unbanned.</b> You can use the bot again — welcome back!
