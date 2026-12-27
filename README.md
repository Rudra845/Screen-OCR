# Screen OCR Assistant

Screen OCR Assistant captures text from the screen or an image, runs local OCR
with the bundled Tesseract executable, and lets you edit, copy, type, and save
the recognized text.

## Requirements

- Windows with Python installed
- The bundled `Tesseract-OCR` folder, including `tesseract.exe` and `tessdata`

Install the Python packages from a PowerShell terminal:

```powershell
py -m pip install Pillow pyautogui pytesseract opencv-python numpy
```

Tkinter and SQLite are included with the standard Windows Python distribution.

## Run the application

### Run from source

Open PowerShell in the project root (the folder containing `main.py`), then run:

```powershell
py main.py
```

If PowerShell cannot find `main.py`, change to the project root and retry.

### Run the packaged Windows app

Run `dist\ScreenOCR\ScreenOCR.exe`. Keep the entire `dist\ScreenOCR` folder
together, including its `_internal` directory.

Use **Capture Full Screen**, **Select Screen Region**, or **Open Image** to
provide an image. OCR runs automatically and its result appears in the editable
text area.

## Save and view OCR data

1. Review or edit the recognized text.
2. Click **Save Text** and choose where to save the `.txt` file.
3. After the text file is saved, the app adds a record to SQLite.
4. Click **View Saved Data** to see saved records. The list shows each saved
   record and a text preview; selecting a record shows its full text and stored
   image.

Each save creates a new record in `ocr_records`. It stores the UTC save time,
source type and path (when available), text-file path, recognized text, and
the source image as a PNG blob (when an image is available). Manually entered
text can be saved without an image.

On Windows, the database is stored at:

```text
%LOCALAPPDATA%\ScreenOCR\ocr_history.sqlite3
```

If `LOCALAPPDATA` is not set, the app uses
`~/.local/share/ScreenOCR/ocr_history.sqlite3`.

## Tests

Run the SQLite storage tests from this folder:

```powershell
py -m unittest discover -s . -p test_database.py -v
```

## Build a Windows application

Install PyInstaller, then build from this folder:

```powershell
py -m pip install pyinstaller
py -m PyInstaller ScreenOCR.spec
```

The spec packages the Tesseract runtime, its license, and English OCR data;
developer tools, manuals, and other language data are left out.
