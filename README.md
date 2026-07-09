simple tool to find duplicate photos in a folder of photos. written entirely with claude code.

currently macos only

## setup

```
pip install -r requirements.txt
```

## usage

```
python photo_tool.py <photo directory>
```

- scans the given directory (not subdirectories) for images
- groups visually similar photos together
- for each group of duplicates, opens a contact sheet in Preview and asks which ones to keep
- writes the decisions to `<photo directory>_decisions.py`, next to the folder
