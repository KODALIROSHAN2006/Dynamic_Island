# Windows Dynamic Island privacy

## Profiles

The restored desktop build uses `%LOCALAPPDATA%\DynamicIslandPython\desktop-v2`. On first run it imports supported preferences, the weather location and the target's shelf from the parent folder. It checks the file or text digest before staging a copy. A previous reference build's separate `windows-island` folder stays separate. The two shelves are never merged automatically.

A failed import leaves the originals in place. Quit the app and back up the whole DynamicIslandPython folder before attempting recovery. Preserve shelf.json, shelf.json.bak, shelf-cache and preferences.json together. Do not replace one layout's cache with another.

## Local data

The current profile stores settings in `extended.json`. Enabling Launch at startup
adds a shortcut in your Windows Startup folder. The app can also recognize and
remove its matching legacy Run entry. Windows may separately disable a startup item.

Clipboard History captures copied text, files, and clipboard images locally by default. It does not monitor screenshot folders. Items flagged private by Windows and text that looks like a secret are skipped where detectable; the filter cannot identify every secret. Only pinned items persist after restart. Right-click Clipboard History to turn off capture and clear the history. Clear all removes local history copies, not your original files.

A requested QR scan captures the selected screen area or displays and decodes it locally. It copies the result to the clipboard. Opening a decoded HTTP or HTTPS link is a separate action.

The Windows media player reads the current session's metadata. During playback the equalizer analyzes system output in short blocks, which it discards. The capture worker stops on pause or when playback ends. Microphone and camera indicators use Windows activity information.

## Network access

Open-Meteo receives city searches and forecast coordinates. Windows location is used for automatic weather when permitted. If online lyrics are enabled, LRCLIB receives the current track title, artist, and length. The software update screen queries GitHub Releases. These features may be unavailable without a connection.

Gemini is optional. If you set a Gemini key, it is stored in Windows Credential Manager under your Windows account, not in the preferences file or app package. For direct Gemini requests, the key goes only to Google's Gemini API over HTTPS, along with submitted prompts and the current conversation. Gemini requests automatically include Google Search when supported. If the model rejects the search tool, the app can retry the same question without it. Removing the key from **AI Provider** stops direct Gemini requests until you set another key. When OpenRouter is selected, prompts and the active conversation go to OpenRouter and its model provider. The OpenRouter key is kept separately in Windows Credential Manager and sent only to OpenRouter. Changing providers clears the in-memory chat history so it is not sent to a different service. A custom relay retained from an older settings profile does not receive either stored key.

The desktop executable does not start a web server. The separate web project keeps chat history in browser storage and sends submitted conversations to the configured Gemini backend.
