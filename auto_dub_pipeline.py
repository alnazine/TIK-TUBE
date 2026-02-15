#!/usr/bin/env python3
"""Pipeline de doblaje multi-hablante automatizado para vídeos largos.

Este script define un flujo completo para traducir y doblar automáticamente
con sincronía temporal por segmentos. Incluye stubs para integrar los motores
que prefieras (ASR, diarización, traducción, TTS y lip-sync).
"""

from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List


@dataclass
class Segment:
    speaker: str
    start: float
    end: float
    text: str


def load_segments_json(path: Path) -> List[Segment]:
    data = json.loads(path.read_text(encoding="utf-8"))
    out: List[Segment] = []
    for item in data:
        out.append(
            Segment(
                speaker=str(item["speaker"]),
                start=float(item["start"]),
                end=float(item["end"]),
                text=str(item["text"]),
            )
        )
    return out


def run_cmd(cmd: List[str]) -> None:
    subprocess.run(cmd, check=True)


def extract_audio(input_video: Path, out_wav: Path) -> None:
    run_cmd([
        "ffmpeg",
        "-y",
        "-i",
        str(input_video),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        str(out_wav),
    ])


def diarize_and_transcribe(audio_wav: Path, source_lang: str) -> List[Segment]:
    """Stub.

    Sustituye esta función por tu integración real, por ejemplo:
    - WhisperX (transcripción + alineación)
    - pyannote (diarización)

    Debe devolver segmentos con speaker, start, end, text.
    """
    _ = (audio_wav, source_lang)
    raise NotImplementedError("Integra aquí tu ASR+diarización real")


def translate_segments(segments: List[Segment], target_lang: str) -> List[Segment]:
    """Stub para traducción.

    Recomendación: usar traducción contextual y luego adaptar longitud
    para aproximar duración del segmento original.
    """
    _ = target_lang
    translated: List[Segment] = []
    for seg in segments:
        translated.append(
            Segment(
                speaker=seg.speaker,
                start=seg.start,
                end=seg.end,
                text=seg.text,
            )
        )
    return translated


def synthesize_segment_voice(segment: Segment, speaker_voice_map: Dict[str, str], out_wav: Path) -> None:
    """Stub TTS/clonación por speaker.

    speaker_voice_map: mapping speaker_id -> voice_profile_id
    """
    _ = (segment, speaker_voice_map)
    raise NotImplementedError(
        f"Integra aquí el TTS/clonación por speaker para generar: {out_wav}. "
        "Tip: usa ElevenLabs/XTTS y mapea speaker->voice_id en speaker_voice_map."
    )


def mix_segments_to_track(segments: List[Segment], seg_audio_files: List[Path], total_duration: float, output_wav: Path) -> None:
    """Monta una pista final respetando timing por segmento.

    Implementación base: usa FFmpeg adelay + amix.
    """
    tmp_dir = output_wav.parent / "mix_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    delayed_files: List[Path] = []
    for i, (seg, wav_path) in enumerate(zip(segments, seg_audio_files)):
        delay_ms = int(seg.start * 1000)
        delayed = tmp_dir / f"delayed_{i:05d}.wav"
        run_cmd([
            "ffmpeg",
            "-y",
            "-i",
            str(wav_path),
            "-af",
            f"adelay={delay_ms}|{delay_ms}",
            str(delayed),
        ])
        delayed_files.append(delayed)

    if not delayed_files:
        raise RuntimeError("No hay segmentos de audio para mezclar")

    ffmpeg_inputs: List[str] = []
    for f in delayed_files:
        ffmpeg_inputs.extend(["-i", str(f)])

    amix = f"amix=inputs={len(delayed_files)}:normalize=0"
    run_cmd([
        "ffmpeg",
        "-y",
        *ffmpeg_inputs,
        "-filter_complex",
        amix,
        "-t",
        str(total_duration),
        str(output_wav),
    ])


def run_lipsync(input_video: Path, dubbed_audio: Path, output_video: Path) -> None:
    """Stub para lip-sync.

    Puedes reemplazar con Wav2Lip o servicio comercial.
    Como fallback, mux directo audio+video (sin lip-sync real).
    """
    run_cmd([
        "ffmpeg",
        "-y",
        "-i",
        str(input_video),
        "-i",
        str(dubbed_audio),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-shortest",
        str(output_video),
    ])


def get_media_duration_seconds(input_video: Path) -> float:
    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(input_video),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(probe.stdout.strip())


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline de doblaje multi-hablante")
    parser.add_argument("--input-video", type=Path, required=True)
    parser.add_argument("--source-lang", type=str, default="en")
    parser.add_argument("--target-lang", type=str, default="es")
    parser.add_argument("--output-dir", type=Path, default=Path("out"))
    parser.add_argument(
        "--segments-json",
        type=Path,
        default=None,
        help="JSON opcional con segmentos ya traducidos para saltar ASR+diarización",
    )
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)

    audio_wav = args.output_dir / "source_audio.wav"
    segments_json = args.output_dir / "segments.json"
    dubbed_wav = args.output_dir / "dubbed_track.wav"
    final_video = args.output_dir / "final_dubbed.mp4"
    seg_dir = args.output_dir / "segments_audio"
    seg_dir.mkdir(parents=True, exist_ok=True)

    extract_audio(args.input_video, audio_wav)

    if args.segments_json is not None:
        translated = load_segments_json(args.segments_json)
    else:
        segments = diarize_and_transcribe(audio_wav, args.source_lang)
        translated = translate_segments(segments, args.target_lang)

    segments_json.write_text(
        json.dumps([asdict(s) for s in translated], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Debes rellenar este mapa con tus perfiles reales de voz.
    speaker_voice_map: Dict[str, str] = {}

    seg_audio_files: List[Path] = []
    for i, seg in enumerate(translated):
        wav_path = seg_dir / f"seg_{i:05d}.wav"
        synthesize_segment_voice(seg, speaker_voice_map, wav_path)
        seg_audio_files.append(wav_path)

    total_duration = get_media_duration_seconds(args.input_video)
    mix_segments_to_track(translated, seg_audio_files, total_duration, dubbed_wav)
    run_lipsync(args.input_video, dubbed_wav, final_video)

    print(f"OK: vídeo final generado en {final_video}")


if __name__ == "__main__":
    main()
