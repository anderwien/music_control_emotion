"""Drive an Ableton Live session from facial-expression analysis.

Use --demo to test the clip-selection logic without a webcam or Ableton Live.
"""

from __future__ import annotations

import argparse
import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd

EMOTION_VA = {"angry": (2, 7), "disgust": (1, 4), "fear": (4, 9), "happy": (9, 7), "sad": (2, 3), "surprise": (6, 7), "neutral": (5, 5)}
REQUIRED_COLUMNS = {"filename", "arousal", "valence", "key", "majmin"}
ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "example")
    parser.add_argument("--demo", action="store_true", help="Run without webcam, OSC or Ableton Live.")
    parser.add_argument("--valence", type=float, default=6.0)
    parser.add_argument("--arousal", type=float, default=6.0)
    parser.add_argument("--camera-index", type=int, default=0)
    parser.add_argument("--osc-ip", default="127.0.0.1")
    parser.add_argument("--osc-port", type=int, default=11000)
    parser.add_argument("--update-seconds", type=float, default=5.0)
    parser.add_argument("--no-osc", action="store_true", help="Detect emotions without sending Ableton commands.")
    return parser.parse_args()


def load_catalogues(data_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    frames = []
    for name in ("beats_analysis.csv", "backing_analysis.csv", "vocals_analysis.csv"):
        path = data_dir / name
        if not path.is_file():
            raise FileNotFoundError(f"Missing {path}. See docs/ableton-setup.md.")
        frame = pd.read_csv(path)
        missing = REQUIRED_COLUMNS - set(frame.columns)
        if missing or frame.empty:
            raise ValueError(f"Invalid catalogue {path}; missing columns: {', '.join(sorted(missing))}")
        frames.append(frame)
    return tuple(frames)  # type: ignore[return-value]


def emotion_to_va(scores: dict[str, float]) -> tuple[str, float, float]:
    emotion = max(scores, key=scores.get) if scores else "neutral"
    weighted = [(EMOTION_VA[name], score) for name, score in scores.items() if name in EMOTION_VA]
    total = sum(score for _, score in weighted)
    if not total:
        return emotion, 5.0, 5.0
    return emotion, sum(pair[0] * score for pair, score in weighted) / total, sum(pair[1] * score for pair, score in weighted) / total


def closest_index(frame: pd.DataFrame, valence: float, arousal: float) -> int:
    distances = np.linalg.norm(frame[["arousal", "valence"]].to_numpy() - np.array([arousal, valence]), axis=1)
    return int(np.argmin(distances))


def selection(catalogues, valence: float, arousal: float) -> tuple[int, int, int]:
    return tuple(closest_index(frame, valence, arousal) for frame in catalogues)


def vocal_pitch_shift(vocals: pd.DataFrame, backing: pd.DataFrame, vocal_index: int, backing_index: int) -> int:
    vocal, accompaniment = vocals.iloc[vocal_index], backing.iloc[backing_index]
    key = int(vocal["key"])
    if vocal["majmin"] != accompaniment["majmin"]:
        key = (key - 3 if vocal["majmin"] == "maj" else key + 3) % 12
    upward = (key - int(accompaniment["key"])) % 12
    return int(upward - 12 if upward > 6 else upward)


def arousal_to_tempo(arousal: float) -> float:
    arousal = max(min(arousal, 7.5), 4)
    return (arousal - 4) / 3.5 * 130 + 50


def print_selection(catalogues, indices, valence: float, arousal: float) -> None:
    print(f"Valence: {valence:.1f} | Arousal: {arousal:.1f} | Target tempo: {arousal_to_tempo(arousal):.0f} BPM")
    for label, frame, index in zip(("Beat", "Backing", "Vocal"), catalogues, indices):
        print(f"{label:7} clip {index}: {frame.iloc[index]['filename']}")
    print(f"Vocal pitch shift: {vocal_pitch_shift(catalogues[2], catalogues[1], indices[2], indices[1]):+d} semitones")


def interpolate_tempo(client, current: float, target: float) -> None:
    current, target = round(current), round(target)
    while current != target:
        current += 1 if target > current else -1
        client.send_message("/live/song/set/tempo", float(current))
        time.sleep(0.1)


def run_live(args: argparse.Namespace) -> None:
    import cv2
    from fer import FER
    from pythonosc.udp_client import SimpleUDPClient
    catalogues, camera = load_catalogues(args.data_dir), cv2.VideoCapture(args.camera_index)
    if not camera.isOpened():
        raise RuntimeError(f"Could not open camera {args.camera_index}.")
    client, detector, bpm, last_update = (None if args.no_osc else SimpleUDPClient(args.osc_ip, args.osc_port)), FER(), 120.0, 0.0
    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                break
            now = time.time()
            if now - last_update >= args.update_seconds:
                results = detector.detect_emotions(frame)
                if results:
                    emotion, valence, arousal = emotion_to_va(results[0]["emotions"])
                    indices, target = selection(catalogues, valence, arousal), arousal_to_tempo(arousal)
                    print(f"{emotion}: valence={valence:.2f}, arousal={arousal:.2f}")
                    if client:
                        for track, clip in enumerate(indices):
                            client.send_message("/live/clip/fire", [track, clip])
                        shift = vocal_pitch_shift(catalogues[2], catalogues[1], indices[2], indices[1])
                        client.send_message("/live/clip/set/pitch_coarse", [2, indices[2], shift])
                        threading.Thread(target=interpolate_tempo, args=(client, bpm, target), daemon=True).start()
                    bpm, last_update = target, now
            cv2.putText(frame, f"BPM: {bpm:.0f}  Press q to quit", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.imshow("Music controlled by emotion", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    args = parse_args()
    if args.demo:
        catalogues = load_catalogues(args.data_dir)
        print_selection(catalogues, selection(catalogues, args.valence, args.arousal), args.valence, args.arousal)
    else:
        run_live(args)
