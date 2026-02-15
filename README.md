# TIK-TUBE: Doblaje automático multi-hablante (estilo BlipCut)

Este repositorio incluye una base **automatizable** para traducir vídeos largos (40+ min) sin edición manual constante.

## ¿Qué hago ahora con estos dos archivos?

1. **Edita `auto_dub_pipeline.py` y conecta tus proveedores reales** en 3 funciones:
   - `diarize_and_transcribe(...)`
   - `translate_segments(...)`
   - `synthesize_segment_voice(...)`
2. **Prueba el pipeline con segmentos ya generados** para no bloquearte por ASR/diarización desde el día 1:

```bash
python auto_dub_pipeline.py \
  --input-video input.mp4 \
  --source-lang en \
  --target-lang es \
  --segments-json segments_translated.json \
  --output-dir out
```

3. Cuando eso funcione, quitas `--segments-json` y dejas todo 100% automático con tus integraciones.

---

## Flujo automático objetivo

1. Extraer audio del vídeo.
2. Diarizar + alinear palabras (quién habla y cuándo).
3. Traducir EN→ES por segmento.
4. Generar voz por hablante (incluida clonación si aplica).
5. Ajustar duración al timing original.
6. Renderizar pista doblada final.
7. Ejecutar lip-sync y exportar vídeo final.

## Requisitos (mínimos)

- `ffmpeg`
- Python 3.10+
- Dependencias de ASR/diarización (según motor elegido)
- Un proveedor TTS/voice-cloning con API

## Uso rápido

```bash
python auto_dub_pipeline.py \
  --input-video input.mp4 \
  --source-lang en \
  --target-lang es \
  --output-dir out
```

## Formato de `--segments-json`

Si ya tienes segmentos (por ejemplo, de WhisperX+pyannote+traducción externa), usa este formato:

```json
[
  {
    "speaker": "SPEAKER_00",
    "start": 0.50,
    "end": 2.30,
    "text": "Hola, bienvenidos al canal"
  }
]
```

## Nota legal y ética

Si usas clonación de voz, hazlo solo con autorización explícita de las personas involucradas y cumpliendo normativa aplicable.
