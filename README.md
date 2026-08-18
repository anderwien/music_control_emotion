# Music Controlled by Emotion

An interactive music prototype that analyses facial expressions from a webcam and chooses beats, backing and vocal clips in Ableton Live to match the estimated emotional state.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![Ableton Live](https://img.shields.io/badge/Ableton%20Live-11%2B-black) ![License](https://img.shields.io/badge/License-MIT-green)

> Facial-expression recognition estimates visible expressions, not a person's actual feelings. Treat the results as an artistic interaction, never as a diagnostic or decision-making tool.

## Demo video

[Watch the demo video](assets/emotion-music-demo.mp4)

## What it does

1. Captures webcam frames and estimates expression scores with [FER](https://github.com/JustinShenk/fer).
2. Maps them to **valence** (pleasantness) and **arousal** (energy).
3. Finds the nearest beat, backing and vocal entries in CSV catalogues.
4. Fires those clips in Ableton Live through [AbletonOSC](https://github.com/ideoforms/AbletonOSC), aligns vocal pitch with the backing, and maps arousal to 50–180 BPM.

## Quick start: no Ableton required

The included catalogues are illustrative only and contain no audio. Test the selection logic:

```bash
git clone https://github.com/YOUR-USERNAME/music-controlled-by-emotion.git
cd music-controlled-by-emotion
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/emotion_detector.py --demo --valence 8 --arousal 6.5
```

`--demo` does not access a camera or send OSC. It prints the clips, pitch change and BPM that would be selected.

## Full Ableton experience

You need Python 3.10+, a webcam, Ableton Live 11 or later, AbletonOSC, and audio clips you have permission to use.

1. Follow [the Ableton setup guide](docs/ableton-setup.md).
2. Prepare three catalogues whose row order matches the corresponding Ableton Session View clip slots.
3. Run the application:

   ```bash
   python src/emotion_detector.py --data-dir /path/to/catalogues
   ```

4. Press `q` in the camera window to quit.

Useful options:

```bash
# Test camera and expression detection without changing Ableton
python src/emotion_detector.py --data-dir /path/to/catalogues --no-osc

# Use another camera or OSC endpoint
python src/emotion_detector.py --camera-index 1 --osc-ip 127.0.0.1 --osc-port 11000
```

## Project layout

```text
src/                  Application code
data/example/         Safe, audio-free catalogue examples
docs/                 Ableton configuration guide
```

## Audio and data policy

This repository intentionally contains no Ableton set, Logic project, original analysis catalogues, or reusable audio clips. The included demo video is for viewing the project in action; you must provide only content you are authorised to redistribute. The example catalogues are synthetic placeholders.

## License

The code is released under the [MIT License](LICENSE). Third-party audio, models and software retain their own licences.
