# The video (2 minutes maximum)

Each team needs either a pitch video of up to two minutes or a live working demo. Do both: the video
is also the fallback if the live demo dies, and the thing judges can rewatch. Record it at 17:15 from the
frozen build. A video of a feature you then break is worse than none.

## Storyboard (1920×1080, one take, voice recorded live)

Split the laptop screen with a Hyprland tile: the UI on the left half, the real apps on the right half.
Start from a reset world, then:

| Time | On screen | Voice |
|---|---|---|
| 0:00–0:08 | Empty timeline, empty apps | "Nobody gives an AI agent their real inbox, because it can't take anything back. This one can." |
| 0:08–0:35 | Run card 4 (multi-step); the apps fill | "I ask Grok to set up the team offsite. It invites, posts, charges and emails, across real apps." |
| 0:35–0:45 | Rename the calendar event by hand | "Now a person changes something after the agent." |
| 0:45–1:15 | Drag the slider to the start; rows reverse newest first | "Drag it back. Every action is undone newest first, and each undo is proven by reading the app again." |
| 1:15–1:25 | The conflict dialog | "It won't overwrite a person: it stops and asks." |
| 1:25–1:35 | The email row: held = green, sent = red + correction | "And it tells you honestly what it couldn't undo." |
| 1:35–1:50 | Card 6: the unknown tool undone, re-read ✓ | "Even tools nobody wrote an undo for: Grok works out the undo, and the proxy proves it." |
| 1:50–2:00 | The timeline | "One proxy, any agent. Built with parallel Grok Build agents. Strg+Z für die Welt." |

If Mazed voice works by then, swap 1:35–1:50 for "Undo everything since I sat down" spoken aloud. The
voice entry is your challenge track, so it deserves screen time.

## Record

```bash
scripts/video.sh record            # 3 s countdown, then records; Ctrl+C stops
```

It uses `gpu-screen-recorder` on the laptop panel (`eDP-1`, 1920×1080, 60 fps, h264) and mixes system
audio with the default mic (the noise-suppressed ThinkPad mic). Override with
`STRGZ_MONITOR=<name>` (`hyprctl monitors`) or `STRGZ_AUDIO='default_input'` for mic only. Files land in
`~/Videos/strgz-demo-<time>.mp4`.

Tips:

- Font sizes up (`?stage=1`), and the mouse slow and deliberate.
- Speak over the action instead of pausing for it; silence reads as lag.
- Do two takes at most and keep the better one. Perfect costs time you don't have.

## Trim, compress and check

```bash
scripts/video.sh finish ~/Videos/strgz-demo-XXXX.mp4 00:00:03 00:02:01   # from, to
scripts/video.sh check  ~/Videos/strgz-demo-XXXX-final.mp4
```

`finish` cuts to the range, levels the audio to broadcast loudness (EBU R128, -16 LUFS), so the voice is
neither too quiet on a laptop nor clipping on venue speakers, and re-encodes to h264 + AAC with faststart (it
plays everywhere and streams before fully downloading). `check` prints the duration and size, and fails if
it's longer than 120 s.

For the README, cut an 8-second GIF of the slider moment:

```bash
scripts/video.sh gif ~/Videos/strgz-demo-XXXX-final.mp4 00:00:48 8   # start, seconds
```

Move it to `docs/demo-preview.gif`, and keep it under about 5 MB.

## Upload

The organisers don't name a host. Use one a judge can open without an account: **YouTube (unlisted)** or
**Google Drive (anyone with the link can view)**. Open the link in a private window to make sure it plays
without signing in. Also keep the file on the desktop for playing locally at the table.
