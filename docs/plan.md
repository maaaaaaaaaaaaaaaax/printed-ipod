# printed-ipod: plan

Each step becomes one issue. Do them in order, except 12, which comes right after 9.

1. **Scaffold**
   Requires: `uv` project, `ruff`, `ty`, `pytest`, import-linter, `just check`, `printkit` as dependency, folders from architecture, `fake` printer backend working.

2. **Library**
   Requires: scan `assets/audio/` for mp3s, read title/artist/album/length with `mutagen`, group by artist, load `.m3u` playlists, all in memory; tests with a few fixture files.

3. **Player**
   Requires: `Player` protocol, `pygame.mixer` implementation (play, pause, next, previous, position, track ended), a fake player for tests.

4. **Input**
   Requires: `Action` enum, keyboard reader mapping the five controls to Actions, runs without blocking the main loop.

5. **State and reducer**
   Requires: `State`, navigation stack, selection and scroll window, `reduce()` covering every control on every screen, unit tests (no printer, no audio).

6. **UI components**
   Requires: header, menu row, scrollbar, track details, timeline matching Figma; 160x128 canvas, 3x upscale to 480x384; font chosen to match the designs; PNG snapshot tests.

7. **UI screens**
   Requires: home, list, now playing, about, built from components; every Figma frame reproducible from a state.

8. **Print orchestrator**
   Requires: `quiet_ms` and `max_wait_ms` settings, latest-state-wins, one print in flight, submits during a print merge into the next; tests with a fake clock.

9. **Wire the app**
   Requires: main loop connecting input, reducer, player, orchestrator; track-ended event triggers next track and a print; runs end to end on the fake backend (PNG output).

10. **Real printer on the Pi**
    Requires: `usb` backend, udev rule, audio output working, tune delays and cut/feed per frame, a full listening session on paper.

11. **GPIO buttons**
    Requires: `gpiozero` input emitting the same Actions, debounce, wiring notes.

12. **Desktop simulator** (do before 10)
    Requires: the full app running on a Mac with frames shown in a pygame window instead of printed; window keys emitting the same Actions; real audio; print delays kept by default, with an instant mode and an optional fake print time; PNG saving optional; Mac setup notes.

## Notes
- Test music: the royalty-free tracks in `assets/audio/`, tagged across several artists and albums, with one long title, one track without album and one without tags. The library tests use them as fixtures. Credit the artists wherever the project is shown.

- Font: ChiKareGo2 by Giles Booth, CC BY (https://www.pentacom.jp/pentacom/bitfontmaker2/gallery/?id=3780). Commit the TTF under src/printed_ipod/ui/fonts/ with its license note. Draw with antialiasing off, at the size where one font pixel equals one canvas pixel.
## After the MVP

14. **Cover Flow**
    Requires: browse albums as 1-bit cover art from a home row, open an album's tracks and play one. Details in `issues/14.md`.
