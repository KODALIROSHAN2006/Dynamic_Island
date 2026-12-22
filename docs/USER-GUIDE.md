# Dynamic Island for Windows: User guide

[Download v1.0](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases/tag/v1.0)

**Historical guide:** This page documents the earlier baseline and is retained for reference. For the exact current published v1.0 package, use the [installation guide](installation.md), [configuration](configuration.md), [features](features.md), and [FAQ](faq.md). Older filenames, defaults and screenshots below may differ.

## 1. Start the Island

1. On Windows 11 x64, download **Dynamic_Island_v1.0.exe** from the v1.0 release's **Assets**. GitHub's **Source code** archives are not the runnable app.
2. Open the EXE directly; no extraction is needed.
3. Look for the pill at the top of your display. Right-click it to open the app menu.
4. For automatic startup, open **Settings → Launch at startup**. Otherwise, run the EXE whenever you want the Island.

The build is unsigned. Download only from the official release and compare the checksum in the [Windows verification notes](WINDOWS-QA.md). A matching checksum is not proof of safety. If antivirus flags or quarantines the EXE, leave it quarantined and follow the [security guidance](../SECURITY.md#4-respond-to-antivirus-alerts). Settings, keys, and clipboard data are kept separately.

For current source builds, choose a stable folder before enabling startup. If the app stays Off, check **Task Manager → Startup apps** and the shortcut in **Win+R → shell:startup**. Windows can disable a registered entry. Move the program only after turning the switch off, then enable it from the new path. If it still fails, report the issue; do not repeatedly reinstall or bypass any antivirus alert.

## 2. Use the pill

<img src="images/v1.0/preview-menu.png" width="320" alt="Archived v1.0 preview of menu">

| Gesture | What it does |
| --- | --- |
| **Left-click** an empty area of the pill | Expands or collapses the clock, player, or timer, depending on what the Island is showing. |
| **Right-click** | Opens the full app menu. |
| **Middle-click** or **hold the left button** | Opens Quick Controls. Use it for playback, mute, Do Not Disturb, brightness, volume, and shortcuts. |
| **Scroll over the left half** | Adjusts brightness when Windows exposes a brightness control for the display. |
| **Scroll over the right half** | Adjusts Windows system volume. |
| **Drag left or right across the pill** | Goes to the next or previous track, respectively, when the active player supports it. |
| **Hold Ctrl and scroll** | Cycles between available media sessions. |
| **Esc**, when the Island has focus | Goes back or dismisses the current panel. In the live timer view, Esc stops the timer. |

In the released v1.0, a standard wheel scroll **down** raises the level and **up** lowers it. Touchpad settings can change which physical gesture sends those directions. The pop-up shows the resulting level. If brightness is unavailable, use your display’s own controls.

When the Island has keyboard focus, arrow keys move between controls, **Enter** or **Space** activates the focused control, and left/right adjusts a focused slider. In the running timer view, **Space** pauses or resumes.

## 3. Play music and manage audio

1. Start music in a Windows player or browser that exposes playback controls to Windows.
2. Click the playing pill to open the player. Use previous, play/pause, next, or the seek bar. Lyrics appear automatically for supported tracks when synchronized lyrics are available.
3. Use the player’s volume slider or mute button for that media app, if supported. Use the **right-half wheel gesture** or **Quick Controls → Volume** for overall Windows volume.
4. For Bluetooth audio, connect or disconnect the device through Windows. The Island can show a pop-up with the device name and, where available, its battery percentage.


### If pop-ups do not appear

- Keep Dynamic Island running, turn off **Do Not Disturb** in Quick Controls, and switch out of **Game** mode. If fullscreen hiding is enabled, leave fullscreen before testing.
- For the earbuds pop-up, connect the device in Windows and select it as the **default sound output**. A device that is only paired or isn't the active output may not show a pop-up.
- If airplane mode is on, check that Bluetooth is still enabled. Disconnect and reconnect the earbuds after changing these settings; the pop-up reports a new connection, not a device already connected.
- Windows may not report an earbud battery level. **Battery n/a** is different from a missing connection pop-up. If the pop-up still doesn't show, note the app version, Windows version and audio device name when reporting it.

## 4. Reuse a clipboard item

1. Copy text, a link, a file, or an image through Windows. Then open **Clipboard History** from the menu.
2. Click a card and paste with **Ctrl+V**, or drag the card to an app that accepts that type of content.
3. Click the **pin** on an item to keep it after restart. Unpinned entries are not retained. The panel shows up to 20 recent items in five columns.
4. Use the card’s **×** to remove one entry or **Clear all** to empty the history. Right-click inside the panel for **Turn off capture and clear history**. Clearing history does not delete your original files.

Clipboard history is local to your Windows profile. Don’t rely on automatic filtering to catch every secret.

## 5. Run a timer or Pomodoro

<img src="images/v1.0/preview-timer-setup.png" width="320" alt="Archived v1.0 preview of timer-setup">

1. Open **Timer & Pomodoro**.
2. Pick **5 min**, **10 min**, or **25 min**, or set your own duration with **− / +**. Select **Start** for a countdown, or **Pomodoro 25/5** for a focus session followed by a break.
3. Click the running timer pill to expand it and use the pause/resume or stop controls.
4. Click the completion pop-up to dismiss it. Do Not Disturb can silence the alarm sound.

## 6. Plan in Study Hub

Open **Study Hub** from the menu or **Quick Controls → Study**.

| Tab | How to use it |
| --- | --- |
| **To Do** | Select **Add task**, enter a title and an optional due date, and save. Check the circle to complete it. Use **All**, **Open**, or **Done** to filter the list. |
| **Notes** | Add a note with a title and body. Supply a due date only if you want a dated reminder. |
| **Reminders** | Add a title and date/time. Edit the entry or mark it done when you no longer need it. |
| **Calendar** | Open **All**, **Events**, **Classes**, or **Exams**. Add an item from the appropriate view, or use **Import .ics** to import an iCalendar file. |

Dated items can alert one day before they’re due. The Island must be running; if it was closed or Do Not Disturb was on, it can catch up before the deadline if the alert hasn’t already been delivered.

## 7. Scan a QR code

Open **Screen QR Code**. Choose **All screens** to look across the desktop, or choose **Select area** and drag around the QR code. When the Island finds a code, it copies the decoded result. Paste it where you need it and inspect unfamiliar addresses before opening them.

## 8. Check weather and system status

Typing a city shows local suggestions first. Online results may follow. Select a row to save it. Use **Automatic** to return to Windows location.

- **Weather:** Open it from the menu or click the weather area of the expanded clock. Click the location name to search for your city or choose Windows location. The panel shows current conditions and an hourly forecast for that location.
- **System Monitor:** Open it from the menu to see CPU load, memory use, and recent CPU activity.
- **Battery and connection pop-ups:** The expanded clock shows battery and active audio-device information when available. Short notices may appear for power, network, audio-device, and playback changes. [See examples.](../README.md#compact-island)

## 9. Set up the AI Assistant

Current builds use Google Search automatically where Gemini supports it. OpenRouter uses free chat models. Use **Back** to leave the conversation or **New Chat** to start a fresh one.

1. Open **Settings → AI Provider** and choose the Gemini or OpenRouter key option. Use your own provider key.
2. Check the connection. If using OpenRouter, keep Auto or choose an available free model. The app does not automatically fall back to paid OpenRouter models.
3. Open **AI Assistant** from the menu or **Assistant** in Quick Controls. Enter a prompt. Use follow-up, history, copy, or new chat as needed.

Keys are stored in Windows Credential Manager; requests go to the provider you configure. Provider usage and limits vary. Other features work without an AI key. See the [privacy notes](../PRIVACY.md).

## 10. Personalize, update, or quit

<img src="images/v1.0/preview-settings.png" width="320" alt="Archived v1.0 preview of settings">

- **Appearance:** Choose Auto, Light, or Dark; adjust scale and top gap; choose the accent, equalizer, seek-hover style, and player background. Accent applies only to selected UI elements.
- **Settings:** Toggle Do Not Disturb, fullscreen hiding, or sign-in startup. Choose a lyric transition; the display option appears on multi-monitor setups. When the app detects fullscreen video, hiding remains active while the video is paused and ends on fullscreen exit.
- **Updates:** Download future builds from [GitHub Releases](https://github.com/KODALIROSHAN2006/Dynamic_Island/releases). The current public asset checks this repository. If Software Update fails, compare the downloaded file with the [published checksum](WINDOWS-QA.md).
- **Quit Island:** Choose it at the bottom of Settings to stop the app entirely. Reopen the EXE to bring the pill back.

## 11. Remove the portable app or recover settings

Turn off **Launch at startup**, choose **Quit Island**, then remove only the downloaded EXE. This leaves your data intact.

For a reversible reset of the current source build, quit first. Back up the profile described in [Privacy](../PRIVACY.md), then rename desktop-v2 to an unused backup name. Restarting can import older preferences and location again. To restore, quit and move the newly created profile aside before restoring the original name. This procedure leaves Credential Manager untouched. Revoke unwanted keys at the provider.
