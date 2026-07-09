from pathlib import Path

PICS_DIR = Path("pics")
DECISIONS_FILE = Path("pics_decisions.py")


def delete_marked_files(pics_dir, decisions):
    deleted = 0
    for name, keep in decisions.items():
        if keep:
            continue
        (pics_dir / name).unlink()
        deleted += 1

    print(f"deleted: {deleted}")


if __name__ == "__main__":
    namespace = {}
    exec(DECISIONS_FILE.read_text(), namespace)
    delete_marked_files(PICS_DIR, namespace["decisions"])
