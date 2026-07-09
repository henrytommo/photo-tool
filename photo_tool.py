import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".webp"}
HASH_GRID_SIZE = 8
THUMBNAIL_SIZE = 600
LABEL_HEIGHT = 32
PADDING = 10
MAX_COLUMNS = 4


def find_image_files(directory):
    return sorted(
        path
        for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def average_hash(path):
    image = Image.open(path).convert("L").resize((HASH_GRID_SIZE, HASH_GRID_SIZE))
    pixels = image.get_flattened_data()
    mean = sum(pixels) / len(pixels)
    bits = "".join("1" if pixel >= mean else "0" for pixel in pixels)
    return int(bits, 2)


def group_by_hash(files):
    with Pool() as pool:
        hashes = pool.map(average_hash, files)

    groups = {}
    for path, file_hash in zip(files, hashes):
        groups.setdefault(file_hash, []).append(path)
    return groups


def make_contact_sheet(files, output_path):
    columns = min(len(files), MAX_COLUMNS)
    rows = -(-len(files) // columns)
    cell_width = THUMBNAIL_SIZE + PADDING
    cell_height = THUMBNAIL_SIZE + LABEL_HEIGHT + PADDING

    sheet = Image.new("RGB", (columns * cell_width, rows * cell_height), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=24)

    for index, path in enumerate(files):
        thumbnail = Image.open(path).convert("RGB")
        thumbnail.thumbnail((THUMBNAIL_SIZE, THUMBNAIL_SIZE))

        col = index % columns
        row = index // columns
        x = col * cell_width
        y = row * cell_height
        draw.text((x, y), f"{index + 1}) {path.name}", fill="black", font=font)
        thumbnail_x = x + (THUMBNAIL_SIZE - thumbnail.width) // 2
        sheet.paste(thumbnail, (thumbnail_x, y + LABEL_HEIGHT))

    sheet.save(output_path)


def close_window(name):
    result = subprocess.run(
        ["osascript", "-e", 'tell application "Preview" to get name of front window'],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0 and result.stdout.strip() == name:
        subprocess.run(
            ["osascript", "-e", 'tell application "Preview" to close front window'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def review_group(files):
    print(f"\nDuplicate group ({len(files)} photos):")
    for index, path in enumerate(files, start=1):
        print(f"  {index}) {path.name}")

    sheet_fd, sheet_path_str = tempfile.mkstemp(suffix=".png")
    os.close(sheet_fd)
    sheet_path = Path(sheet_path_str)
    make_contact_sheet(files, sheet_path)

    subprocess.run(["open", "-g", str(sheet_path)])

    while True:
        answer = input("Keep which? (comma-separated indices, 'a' for all, '0' for none): ").strip()
        if answer.lower() == "a":
            keep_indices = set(range(1, len(files) + 1))
            break
        if answer == "0":
            keep_indices = set()
            break

        indices = [chunk.strip() for chunk in answer.split(",") if chunk.strip()]
        if indices and all(chunk.isdigit() and 1 <= int(chunk) <= len(files) for chunk in indices):
            keep_indices = {int(chunk) for chunk in indices}
            break
        print(f"Invalid input. Enter numbers between 1 and {len(files)}, comma-separated.")

    close_window(sheet_path.name)
    sheet_path.unlink()

    return {
        path.name: (index in keep_indices)
        for index, path in enumerate(files, start=1)
    }


def write_decisions(decisions, output_path):
    with open(output_path, "w") as f:
        f.write("decisions = {\n")
        for name, keep in decisions.items():
            f.write(f"    {name!r}: {keep},\n")
        f.write("}\n")


def main():
    if len(sys.argv) != 2:
        print("Usage: python photo_tool.py <photo directory>")
        sys.exit(1)

    photo_dir = Path(sys.argv[1])
    files = find_image_files(photo_dir)
    groups = group_by_hash(files)

    review_needed = [group_files for group_files in groups.values() if len(group_files) > 1]
    total = len(review_needed)

    decisions = {}
    for index, group_files in enumerate(review_needed, start=1):
        print(f"\nComparison {index}/{total}")
        decisions.update(review_group(group_files))

    for group_files in groups.values():
        if len(group_files) == 1:
            decisions[group_files[0].name] = True

    output_path = photo_dir.parent / f"{photo_dir.name}_decisions.py"
    write_decisions(decisions, output_path)
    print(f"\nWrote decisions for {len(decisions)} photos to {output_path}")


if __name__ == "__main__":
    main()
