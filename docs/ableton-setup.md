# Ableton Live setup

Create a Session View set with three tracks in this exact order: beats (track 0), backing (track 1), and vocals (track 2). The clip slots in each track must match the row order of its CSV catalogue; the program selects clips by slot number.

Install [AbletonOSC](https://github.com/ideoforms/AbletonOSC), restart Ableton Live, and select **AbletonOSC** in **Settings/Preferences > Link, Tempo & MIDI > Control Surface**. It listens on `127.0.0.1:11000` by default.

Keep audio and `.als` files outside this public repository unless you own redistribution rights. Run with your own catalogues:

```bash
python src/emotion_detector.py --data-dir /path/to/catalogues
```

Every catalogue needs `filename`, `type`, `bpm`, `key`, `majmin`, `arousal`, and `valence`. Keys are pitch classes from 0 to 11; modes are `maj` or `min`.
