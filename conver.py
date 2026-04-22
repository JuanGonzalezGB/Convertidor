import subprocess
import sys
import os
import re

# -------------------------
# DETECTAR ENCODERS DISPONIBLES
# -------------------------
def get_available_encoders():
    result = subprocess.run(
        ["ffmpeg", "-encoders"],
        capture_output=True,
        text=True
    )
    return result.stdout.lower()


def detect_best_video_encoder():
    encoders = get_available_encoders()

    if "h264_nvenc" in encoders:
        return "h264_nvenc", "NVIDIA"
    elif "h264_qsv" in encoders:
        return "h264_qsv", "INTEL"
    elif "h264_amf" in encoders:
        return "h264_amf", "AMD"
    else:
        return "libx264", "CPU"


# -------------------------
# CODECS POR FORMATO
# -------------------------
def choose_codecs(output_file, video_encoder):
    ext = os.path.splitext(output_file)[1].lower()

    if ext in [".mp4", ".mov"]:
        return video_encoder, "aac"

    elif ext in [".mkv"]:
        return video_encoder, "aac"

    elif ext in [".webm"]:
        return "libvpx-vp9", "libopus"

    elif ext in [".mpg", ".mpeg"]:
        return "mpeg2video", "mp2"

    elif ext in [".avi"]:
        return "mpeg4", "mp3"

    elif ext in [".mp3"]:
        return None, "libmp3lame"

    else:
        # default razonable
        return video_encoder, "aac"


# -------------------------
# DURACIÓN
# -------------------------
def get_duration(input_file):
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        input_file
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(result.stdout.strip())
    except:
        return None


# -------------------------
# PROGRESO REAL
# -------------------------
def parse_time_to_seconds(t):
    h, m, s = t.split(":")
    return float(h)*3600 + float(m)*60 + float(s)


def show_progress(process, duration):
    for line in process.stderr:
        match = re.search(r"time=(\d+:\d+:\d+\.\d+)", line)
        if match and duration:
            current = parse_time_to_seconds(match.group(1))
            pct = (current / duration) * 100
            print(f"\rProgreso: {pct:.1f}%", end="")


# -------------------------
# CONVERSIÓN
# -------------------------
def convert(input_file, output_file):
    if not os.path.exists(input_file):
        print("Archivo no existe")
        return

    encoder, hw = detect_best_video_encoder()
    v_codec, a_codec = choose_codecs(output_file, encoder)
    duration = get_duration(input_file)

    print(f"Encoder seleccionado: {encoder} ({hw})")

    command = ["ffmpeg", "-y", "-i", input_file]

    if v_codec:
        command += ["-c:v", v_codec]

    if a_codec:
        command += ["-c:a", a_codec]

    command.append(output_file)

    process = subprocess.Popen(
        command,
        stderr=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        text=True
    )

    show_progress(process, duration)
    process.wait()

    if process.returncode == 0:
        print("\n✔ Conversión completa")
    else:
        print("\n✖ Error")


# -------------------------
# MAIN
# -------------------------
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python convert.py input output")
    else:
        convert(sys.argv[1], sys.argv[2])
