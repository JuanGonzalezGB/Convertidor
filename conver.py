import subprocess
import sys
import os
import re

# -------------------------
# DETECCIÓN GPU (NVIDIA)
# -------------------------
def has_nvidia_gpu():
    try:
        subprocess.run(["nvidia-smi"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except:
        return False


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
# PROGRESO
# -------------------------
def parse_time_to_seconds(time_str):
    h, m, s = time_str.split(":")
    return float(h)*3600 + float(m)*60 + float(s)

def show_progress(process, duration):
    for line in process.stderr:
        match = re.search(r"time=(\d+:\d+:\d+\.\d+)", line)
        if match and duration:
            t = parse_time_to_seconds(match.group(1))
            pct = (t / duration) * 100
            print(f"\r{pct:.1f}% ", end="")


# -------------------------
# CONVERSIÓN
# -------------------------
def convert(input_file, output_file):
    if not os.path.exists(input_file):
        print("Archivo no existe")
        return

    duration = get_duration(input_file)
    gpu = has_nvidia_gpu()

    # ⚡ INTENTO 1: COPY (rápido)
    print("Intentando copia directa (sin recodificar)...")
    copy_cmd = [
        "ffmpeg", "-y",
        "-i", input_file,
        "-c:v", "copy",
        "-c:a", "copy",
        output_file
    ]

    result = subprocess.run(copy_cmd, stderr=subprocess.DEVNULL)

    if result.returncode == 0:
        print("✔ Conversión instantánea (copy)")
        return

    print("No se pudo hacer copy, recodificando...")

    # ⚡ DECISIÓN GPU / CPU
    if gpu:
        print("Usando GPU NVIDIA (nvenc)")
        video_codec = "h264_nvenc"
    else:
        print("Usando CPU (libx264)")
        video_codec = "libx264"

    command = [
        "ffmpeg", "-y",
        "-i", input_file,
        "-c:v", video_codec,
        "-c:a", "aac",
        output_file
    ]

    process = subprocess.Popen(
        command,
        stderr=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        text=True
    )

    show_progress(process, duration)
    process.wait()

    if process.returncode == 0:
        print("\n✔ Convertido")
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
