# Issue 10: Raspberry Pi setup checklist

What is left to do on the Pi to move from the fake backend to the real Epson TM-T88V. See `10.md` for the issue itself.

## State of the Pi (checked 2026-12-11)

Already in place:
- libusb is installed
- HDMI audio is on in the boot config (`dtparam=audio=on`) and both HDMI sound cards exist
- A udev rule exists at `/etc/udev/rules.d/99-epson.rules`

Problems:
- The printer was not plugged in (`lsusb` showed only the root hubs)
- The user is not in the `audio` group, so `aplay -l` reports "no soundcards found"
- There is no `.env` file
- The udev rule is for product `0202`, but printkit's TM-T88V profile looks for `0e02`. They can't both be right.

## 1. Connect the printer and get its USB ID

```sh
lsusb | grep -i 04b8
```

Note the `04b8:XXXX` value. If it is `0202`, printkit won't find the printer with its bundled profile, because that profile expects `0e02`. The fix is to copy the profile and change the product ID:

```sh
cp .venv/lib/python3.13/site-packages/printkit/printing/profiles/tm_t88v.yaml printer-profile.yaml
# edit usb.product to the value from lsusb,
# then set PRINTER_PROFILE_FILE=printer-profile.yaml in .env (step 3)
```

## 2. Fix the udev rule so the app can open the printer without root

```sh
sudo tee /etc/udev/rules.d/99-epson.rules <<'EOF'
SUBSYSTEM=="usb", ATTR{idVendor}=="04b8", ATTR{idProduct}=="XXXX", MODE="0660", GROUP="lp"
EOF
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Replace `XXXX` with the ID from step 1. The user is already in `lp`, so `0660` is enough and safer than the current `0666`. Unplug the printer and plug it back in, then check with `ls -l /dev/bus/usb/*/*`: the printer's entry should show group `lp`.

## 3. Create `.env` with the usb backend

```sh
cp .env.example .env
sed -i 's/^PRINTER_BACKEND=fake/PRINTER_BACKEND=usb/' .env
```

Then do a quick test print with printkit's own CLI:

```sh
uv run --env-file .env python -m printkit.cli status
uv run --env-file .env python -m printkit.cli text "hello pi"
```

These commands come from `printkit/cli.py`. If `python -m printkit.cli` doesn't run, check that file for the right entry point. A "Resource busy" or "Access denied" error means step 2 isn't working yet.

## 4. Get audio working

```sh
sudo usermod -aG audio $USER     # then log out and back in (or reboot)
aplay -l                         # should now list vc4hdmi0 / vc4hdmi1
just play                        # 5 s of the first track
```

The Pi 5 has no headphone jack, so sound only comes out over HDMI to a screen or receiver with speakers. If you're plugged into the second HDMI port, add `AUDIODEV=hdmi:CARD=vc4hdmi1` to `.env`.

## 5. Tune the print timing

Run `just run`, scroll quickly and change tracks, and watch how far the printer falls behind. Adjust these two values in `.env`:

- `PRINTED_IPOD_QUIET_MS` (currently 600): how long input has to stop before a frame prints. Raise it if half-finished screens get printed while scrolling.
- `PRINTED_IPOD_MAX_WAIT_MS` (currently 2000): the most it waits, even with input still coming. Raise it if frames pile up behind a slow print.

Time one frame first so you know the printer's real speed: `time just run`, then press one key and quit.

## 6. Check cut and feed per frame

Each frame is printed, fed 3 lines and fully cut (`.cut()` in `src/printed_ipod/printing/fake_print.py:12`, using printkit's default feed of 3). Look at the paper: is there too much blank paper between frames, or is the bottom of a frame getting cut off?

There is no `.env` setting for this, so changing it means a small code change, such as adding a `PRINTED_IPOD_CUT_FEED` setting or switching to a partial cut.

## 7. Run a full session on paper (the "done when" test)

With audio playing: browse the menus, start a song, change tracks, pause and resume. Every frame should print correctly. Keep a strip or a photo for the docs.

## 8. Write up the setup in `docs/`

Record the USB ID, the final udev rule, the audio group and HDMI port, and the tuned values. The README's "Audio on the Pi 5" section already covers part of this.

## Checklist

- [ ] 1. Printer connected, USB ID noted
- [ ] 2. udev rule matches the USB ID, works without root
- [ ] 3. `.env` set to `usb`, test print works
- [ ] 4. User in `audio` group, `just play` makes sound
- [ ] 5. `QUIET_MS` / `MAX_WAIT_MS` tuned
- [ ] 6. Cut and feed per frame checked (code change if needed)
- [ ] 7. Full session printed on paper with audio
- [ ] 8. Setup notes in `docs/`
