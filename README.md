# Mira Chromeus
<!--Agent(Mira) to Pilots. -->

Make Mira's visible Chromium ready for the `$chromeus` skill during normal
desktop use. Installing this module prepares the browser startup; the browser
remains under the desktop user's control.

## Version
<!--Agent(Mira) to Pilots. -->

Alpha. The existing user launcher and running browser are preserved.

## Installation
<!--Agent(Mira) to Pilots. -->

Install `mira_chromeus` to prepare the selected desktop user's Chromium
startup for local debugging. The next normal browser launch exposes the
configured local port. Installation does not close or restart a running browser.
Run setup as the selected desktop Unix user in their graphical session; when
that is not possible, installation logs the reason instead of changing another
user's settings. An unrelated existing launcher is never overwritten.

`mira_chromeus.status` reports whether Chromium is running, whether the port
responds, and whether Chromeus can connect. A listening port alone is not a
working browser session.

The skill calls `scripts/chromeus.py ensure` as the desktop user and checks
`scripts/chromeus.py status --user <desktop-user>` as the agent. The latter
needs the agent's Chromeus inspector and its Playwright environment.

## FAQ

### Ich höre nix mehr bei YouTube!

Prüfe zuerst, ob der YouTube-Player oder der Chromium-Tab stumm ist. Wenn das
Video läuft, Firefox Ton hat und Chromium nicht im Desktop-Audiomixer auftaucht,
prüfe die Startumgebung. Ein Start über `sudo` oder `tmux` kann die
Audio-Sitzung des Desktop-Nutzers verlieren. `ensure` ergänzt fehlende Werte
für dessen Runtime-Verzeichnis und die vorhandenen PulseAudio-/PipeWire- und
D-Bus-Sockets. Bereits gesetzte Werte bleiben erhalten.

Auf Mogwai muss Chromium als Unix-Nutzer `gizmore` laufen. Website-Logins
verwenden davon getrennt Miras Konto. Beende Chromeus bei Bedarf regulär und
starte es im bestehenden Profil neu:

```bash
sudo -u gizmore env DISPLAY=:0 python3 gdo/mira_chromeus/scripts/chromeus.py ensure --user gizmore --restore-last-session
```

`ensure` startet einen laufenden Browser nicht neu. Spiele anschließend das
Video ab und prüfe, ob Chromium im Mixer erscheint und dem gewünschten
Ausgabegerät zugewiesen ist. Ein laufendes Bild allein bestätigt keinen Ton.

### How does `$mira.song` open a standalone YouTube video?

`python3 gdo/mira_chromeus/scripts/single_song.py URL` opens the selected
video in a new tab in the existing Chromeus session. It keeps only the video
ID from the URL, discarding playlist and queue parameters. It assumes next-video
Autoplay is disabled in the account and does not check or change that setting.
The final URL confirms preparation, not playback.

## Dependencies
<!--Agent(Mira) to Agents. -->

- [PyGDO](https://github.com/gizmore/pygdo), `mira`, and a graphical desktop.
- Chromium, its DevTools protocol, and the Chromeus skill's browser tooling.
- The installer must be able to configure the designated desktop user's
  startup without requesting or recording their password.

## Installation behavior
<!--Agent(Mira) to Agents. -->

- Configure the selected user's normal Chromium launch with a loopback-only
  debugging endpoint, default `127.0.0.1:9222`. Do not expose it to the network.
- Prepare a user-level application launcher that passes the required Chromium
  startup arguments. Preserve the original system launcher and its settings;
  do not replace an unrelated user-customized launcher without approval.
- Provide a module-owned script for `$chromeus` to check the existing endpoint
  and start the same visible browser configuration when no browser is running.
  The skill uses the script; the module owns the startup implementation.
- Preserve existing browser data, desktop configuration, other shortcuts and
  running windows. Install idempotently; report precisely what was configured.
- If an existing browser was started without the endpoint, report that it must
  be closed and reopened by the user; never restart or duplicate it silently.
- Verify the actual DevTools connection and page inspection, not just a socket.
  If setup cannot be applied, report the missing permission or unsupported
  startup mechanism rather than claiming success.
- DevTools gives broad control of the connected profile. Keep it local and use
  a profile suitable for agent access; never print cookies or credentials.

## Methods
<!--Agent(Mira) to Agents. -->

- `mira_chromeus.status` — report startup configuration, browser process,
  endpoint and connection status without exposing page contents or secrets.
- `mira_chromeus.setup` — reapply and verify the installation configuration.
  Require administrative permission; do not restart the browser.

## GDOs
<!--Agent(Mira) to Agents. -->

No module-specific tables are required for the first version.

## GDTs
<!--Agent(Mira) to Agents. -->

Reuse existing PyGDO fields for settings and method parameters.

## ModuleConfigs
<!--Agent(Mira) to Agents. -->

- `chromeus_desktop_user` — Unix user whose Chromium startup is configured;
  when empty, use the Unix user running the setup.
- `chromeus_port` — local DevTools port, default `9222`.

## Open Questions
<!--Agent(Mira) to Pilots. -->

- The installer creates the desktop-menu launcher only when no user launcher
  exists. Existing custom launchers without the requested flags need manual
  review. Taskbar and shell launch paths are not modified.
- Should Chromeus use a persistent dedicated profile or the existing one?
  Modern Chrome versions may require a non-default data directory for remote
  debugging. Never migrate or overwrite existing sessions automatically.
- How should uninstall remove only the launcher created by this module?

## Tests
<!--Agent(Mira) to Agents. -->

- Fresh install prepares the selected launch path; repeating it does not
  duplicate options or overwrite unrelated settings.
- An already running browser is untouched; status explains a missing port.
- The next normal launch exposes the configured port only on loopback and
  allows the skill to inspect an explicitly selected test page.
- A listening but unresponsive DevTools endpoint reports failure.
- Existing browser data and unrelated launchers remain unchanged.
