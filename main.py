from pathlib import Path
import re
import struct
import wave

fmt_map = {1: "B", 2: "h", 4: "i"}
var_map = {1: "uint8_t", 2: "int16_t", 4: "int32_t"}

current_dir = Path.cwd()
sound_files: list[Path] = []
sound_names: set[str] = set()
total_bytes = 0

if __name__ == "__main__":
    for item in current_dir.iterdir():
        if item.is_file():
            if ".wav" in item.name[-4:].lower():
                sound_files.append(item)

    print(f"Wave files found: {len(sound_files)}")

    with open("sounds.h", "w") as header:
        header.write("#pragma once\n\n#include <Arduino.h>\n\n")

        for file in sound_files:
            sound_name = re.sub(
                r"[^a-zA-Z0-9_]", "_", file.stem
            )
            if sound_name[0].isdigit():
                sound_name = "sound_" + sound_name
            if sound_name in sound_names:
                print(f"{file} translates to existing sound name {sound_name}")
                continue
            sound_names.add(sound_name)
            print(f"Converting {sound_name}...")
            with wave.open(str(file)) as wav:
                wav: wave.Wave_read
                channels = wav.getnchannels()
                framerate = wav.getframerate()
                frames = wav.getnframes()
                sample_width = wav.getsampwidth()
                header.write(
                    f"const size_t {sound_name}_samples = {frames};\n"
                )
                header.write(
                    f"const size_t {sound_name}_rate = {framerate};\n"
                )
                header.write(
                    f"const size_t {sound_name}_width = {sample_width};\n"
                )
                data = wav.readframes(frames)
                total_bytes += len(data)
                total_samples = frames * channels
                assert sample_width != 3, "24-bit audio not supported"
                assert channels in [1, 2], "Only supports mono or stereo"
                fmt = f"<{total_samples}{fmt_map[sample_width]}"
                samples = struct.unpack(fmt, data)
                if channels == 2:
                    left_channel = samples[0::2]
                    header.write(
                        f"const {var_map[sample_width]} {sound_name}_left[] "
                        + "PROGMEM = {\n"
                    )
                    for i in range(0, len(left_channel), 12):
                        line = ", ".join(
                            str(s) for s in left_channel[i : i + 12]
                        )
                        header.write(f"    {line},\n")
                    header.write("};\n\n")
                    right_channel = samples[1::2]
                    header.write(
                        f"const {var_map[sample_width]} {sound_name}_right[] "
                        + "PROGMEM = {\n"
                    )
                    for i in range(0, len(right_channel), 12):
                        line = ", ".join(
                            str(s) for s in right_channel[i : i + 12]
                        )
                        header.write(f"    {line},\n")
                    header.write("};\n\n")
                else:
                    header.write(
                        f"const {var_map[sample_width]} {sound_name}[] "
                        + "PROGMEM = {\n"
                    )
                    for i in range(0, len(samples), 12):
                        line = ", ".join(str(s) for s in samples[i : i + 12])
                        header.write(f"    {line},\n")
                    header.write("};\n\n")
    print("Done!")
    print(f"Total audio: {total_bytes / 1024:.2f} KiB")
