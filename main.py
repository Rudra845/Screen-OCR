import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from io import BytesIO
from PIL import Image, ImageTk
import pyautogui
import pytesseract
import cv2
import numpy as np
import threading
import time
from pathlib import Path

from database import get_database_path, list_records, load_record, save_record

# Tesseract executable path
pytesseract.pytesseract.tesseract_cmd = str(
    Path(__file__).resolve().parent / "Tesseract-OCR" / "tesseract.exe"
)


class ScreenOCR:

    def __init__(self, root):
        self.root = root
        self.root.title("Screen OCR Assistant")
        self.root.geometry("950x720")
        self.root.minsize(760, 560)

        self.preview_image = None
        self.busy = False
        self.current_image = None
        self.current_image_source_type = "manual"
        self.current_image_source_path = None

        self.build_ui()

    def build_ui(self):
        header = ttk.Frame(self.root, padding=(14, 12))
        header.pack(fill="x")

        ttk.Label(
            header,
            text="Screen OCR Assistant",
            font=("Segoe UI", 19, "bold")
        ).pack(anchor="w")

        ttk.Label(
            header,
            text="Capture screen text, recognize it, edit it, and copy the result.",
            font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(3, 0))

        controls = ttk.Frame(self.root, padding=(14, 5))
        controls.pack(fill="x")

        ttk.Button(
            controls,
            text="Capture Full Screen",
            command=self.capture_full_screen
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            controls,
            text="Select Screen Region",
            command=self.select_region
        ).pack(side="left", padx=8)

        ttk.Button(
            controls,
            text="Open Image",
            command=self.open_image
        ).pack(side="left", padx=8)

        ttk.Button(
            controls,
            text="Clear",
            command=self.clear_all
        ).pack(side="left", padx=8)

        body = ttk.PanedWindow(
            self.root,
            orient="vertical"
        )
        body.pack(
            fill="both",
            expand=True,
            padx=14,
            pady=10
        )

        image_frame = ttk.LabelFrame(
            body,
            text="Captured image",
            padding=8
        )

        text_frame = ttk.LabelFrame(
            body,
            text="Recognized text (editable)",
            padding=8
        )

        body.add(image_frame, weight=1)
        body.add(text_frame, weight=2)

        self.image_label = ttk.Label(
            image_frame,
            text="No image captured yet",
            anchor="center"
        )
        self.image_label.pack(
            fill="both",
            expand=True
        )

        text_toolbar = ttk.Frame(text_frame)
        text_toolbar.pack(
            fill="x",
            pady=(0, 6)
        )

        ttk.Button(
            text_toolbar,
            text="Copy Text",
            command=self.copy_text
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            text_toolbar,
            text="Type at Cursor",
            command=self.type_at_cursor
        ).pack(side="left", padx=8)

        ttk.Button(
            text_toolbar,
            text="Save Text",
            command=self.save_text
        ).pack(side="left", padx=8)

        ttk.Button(
            text_toolbar,
            text="View Saved Data",
            command=self.show_saved_records
        ).pack(side="left", padx=8)

        ttk.Button(
            text_toolbar,
            text="Select All",
            command=self.select_all
        ).pack(side="left", padx=8)

        text_container = ttk.Frame(text_frame)
        text_container.pack(
            fill="both",
            expand=True
        )

        self.text_area = tk.Text(
            text_container,
            wrap="word",
            font=("Consolas", 11),
            undo=True
        )

        scrollbar = ttk.Scrollbar(
            text_container,
            orient="vertical",
            command=self.text_area.yview
        )

        self.text_area.configure(
            yscrollcommand=scrollbar.set
        )

        self.text_area.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.status = tk.StringVar(value="Ready")

        ttk.Label(
            self.root,
            textvariable=self.status,
            relief="sunken",
            anchor="w",
            padding=(8, 4)
        ).pack(
            fill="x",
            side="bottom"
        )

    def set_status(self, message):
        self.status.set(message)
        self.root.update_idletasks()

    def show_image(self, image):

        self.current_image = image.copy()

        preview = image.copy()
        preview.thumbnail((850, 300))

        self.preview_image = ImageTk.PhotoImage(
            preview
        )

        self.image_label.configure(
            image=self.preview_image,
            text=""
        )

        self.set_status("Image captured. Starting OCR...")

        # Automatically start OCR
        self.root.after(200, self.run_ocr)

    def capture_full_screen(self):
        try:
            self.set_status("Capturing screen...")

            screenshot = pyautogui.screenshot()
            self.current_image = screenshot
            self.current_image_source_type = "screen_capture"
            self.current_image_source_path = None

            self.show_image(screenshot)

            self.set_status(
                f"Captured screen: {screenshot.width} × {screenshot.height}"
            )

        except Exception as exc:
            messagebox.showerror(
                "Capture Error",
                str(exc)
            )

            self.set_status("Capture failed")

    def select_region(self):
        try:
            screenshot = pyautogui.screenshot()

        except Exception as exc:
            messagebox.showerror(
                "Capture Error",
                str(exc)
            )
            return

        overlay = tk.Toplevel(self.root)
        overlay.attributes("-fullscreen", True)
        overlay.attributes("-topmost", True)
        overlay.attributes("-alpha", 0.30)
        overlay.configure(bg="black")

        canvas = tk.Canvas(
            overlay,
            cursor="crosshair",
            bg="black",
            highlightthickness=0
        )
        canvas.pack(
            fill="both",
            expand=True
        )

        start = {"x": 0, "y": 0}
        rectangle = {"id": None}

        label = tk.Label(
            overlay,
            text="Drag to select an area. Press Esc to cancel.",
            bg="white",
            fg="black",
            font=("Segoe UI", 12)
        )
        label.place(x=20, y=20)

        def mouse_down(event):
            start["x"] = event.x
            start["y"] = event.y

            if rectangle["id"] is not None:
                canvas.delete(rectangle["id"])

            rectangle["id"] = canvas.create_rectangle(
                event.x,
                event.y,
                event.x,
                event.y,
                outline="red",
                width=3
            )

        def mouse_move(event):
            if rectangle["id"] is not None:
                canvas.coords(
                    rectangle["id"],
                    start["x"],
                    start["y"],
                    event.x,
                    event.y
                )

        def mouse_up(event):
            x1 = start["x"]
            y1 = start["y"]
            x2 = event.x
            y2 = event.y

            left = min(x1, x2)
            top = min(y1, y2)
            width = abs(x2 - x1)
            height = abs(y2 - y1)

            overlay.destroy()

            if width < 5 or height < 5:
                self.set_status("Selection cancelled")
                return

            try:
                self.current_image = screenshot.crop(
                    (
                        left,
                        top,
                        left + width,
                        top + height
                    )
                )
                self.current_image_source_type = "screen_region"
                self.current_image_source_path = None

                self.show_image(self.current_image)

                self.set_status(
                    f"Selected region: {width} × {height}"
                )

            except Exception as exc:
                messagebox.showerror(
                    "Selection Error",
                    str(exc)
                )

        canvas.bind(
            "<ButtonPress-1>",
            mouse_down
        )

        canvas.bind(
            "<B1-Motion>",
            mouse_move
        )

        canvas.bind(
            "<ButtonRelease-1>",
            mouse_up
        )

        overlay.bind(
            "<Escape>",
            lambda event: overlay.destroy()
        )

        canvas.focus_set()

    def open_image(self):
        path = filedialog.askopenfilename(
            title="Choose an image",
            filetypes=[
                (
                    "Image files",
                    "*.png *.jpg *.jpeg *.bmp *.tif *.tiff"
                ),
                ("All files", "*.*")
            ]
        )

        if not path:
            return

        try:
            self.current_image = Image.open(
                path
            ).convert("RGB")
            self.current_image_source_type = "file"
            self.current_image_source_path = path

            self.show_image(self.current_image)

            self.set_status(
                f"Opened image: {path}"
            )

        except Exception as exc:
            messagebox.showerror(
                "Image Error",
                str(exc)
            )

    def preprocess_image(self, image):
        # Convert image to OpenCV format
        img = np.array(image.convert("RGB"))

        # Convert RGB to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

        # Enlarge image for better character recognition
        gray = cv2.resize(
            gray,
            None,
            fx=3,
            fy=3,
            interpolation=cv2.INTER_CUBIC
        )

        # Remove image noise
        gray = cv2.fastNlMeansDenoising(
            gray,
            None,
            10,
            7,
            21
        )

        # Improve contrast
        clahe = cv2.createCLAHE(
            clipLimit=2.0,
            tileGridSize=(8, 8)
        )

        enhanced = clahe.apply(gray)

        # Sharpen characters
        kernel = np.array([
            [0, -1, 0],
            [-1, 5, -1],
            [0, -1, 0]
        ])

        sharpened = cv2.filter2D(
            enhanced,
            -1,
            kernel
        )

        return sharpened
    def run_ocr(self):
        if self.current_image is None:
            messagebox.showinfo(
                "No Image",
                "Capture the screen, select a region, or open an image first."
            )
            return

        if self.busy:
            return

        self.busy = True
        self.set_status("Recognizing text...")

        image = self.current_image.copy()

        def worker():
            try:
                processed = self.preprocess_image(
                    image
                )

                config = (
                    "--oem 3 "
                    "--psm 6 "
                    "-c preserve_interword_spaces=1"
                )

                extracted = pytesseract.image_to_string(
                    processed,
                    lang="eng",
                    config=config
                )

                self.root.after(
                    0,
                    self.finish_ocr,
                    extracted,
                    None
                )

            except Exception as exc:
                self.root.after(
                    0,
                    self.finish_ocr,
                    "",
                    exc
                )

        threading.Thread(
            target=worker,
            daemon=True
        ).start()

    def finish_ocr(self, extracted, error):
        self.busy = False

        if error:
            messagebox.showerror(
                "OCR Error",
                f"Could not recognize the image.\n\n{error}"
            )

            self.set_status("OCR failed")
            return

        self.text_area.delete(
            "1.0",
            tk.END
        )

        self.text_area.insert(
            "1.0",
            extracted
        )

        self.set_status(
            f"OCR complete — {len(extracted)} characters recognized"
        )

    def copy_text(self):
        text = self.text_area.get(
            "1.0",
            "end-1c"
        )

        if not text.strip():
            messagebox.showinfo(
                "Nothing to Copy",
                "There is no text to copy."
            )
            return

        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()

        self.set_status(
            "Text copied to clipboard"
        )
    def type_at_cursor(self):
        text = self.text_area.get("1.0", "end-1c")

        if not text.strip():
            messagebox.showwarning(
                "Empty Text",
                "Please capture an image and run OCR first."
            )
            return

    

        self.set_status("Typing starts in 2 seconds...")

        def type_worker():
            try:
                for remaining in range(2, 0, -1):
                    self.root.after(
                        0,
                        lambda r=remaining: self.set_status(
                            f"Typing starts in {r} seconds..."
                        )
                    )
                    time.sleep(1)

                pyautogui.write(
                    text,
                    interval=0.009
                )

                self.root.after(
                    0,
                    lambda: self.set_status("Typing completed!")
                )

            except Exception as exc:
                self.root.after(
                    0,
                    lambda: self.set_status("Typing failed")
                )

                self.root.after(
                    0,
                    lambda e=exc: messagebox.showerror(
                        "Typing Error",
                        str(e)
                    )
                )

        threading.Thread(
            target=type_worker,
            daemon=True
        ).start()
    def save_text(self):
        text = self.text_area.get(
            "1.0",
            "end-1c"
        )

        if not text.strip():
            messagebox.showinfo(
                "Nothing to Save",
                "There is no text to save."
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[
                ("Text files", "*.txt"),
                ("All files", "*.*")
            ]
        )

        if not path:
            return

        try:
            with open(
                path,
                "w",
                encoding="utf-8"
            ) as file:
                file.write(text)

        except Exception as exc:
            messagebox.showerror(
                "Save Error",
                str(exc)
            )
            return

        try:
            database_path = save_record(
                text,
                self.current_image,
                self.current_image_source_type,
                self.current_image_source_path,
                path,
            )
        except Exception as exc:
            messagebox.showerror(
                "Database Error",
                f"Text was saved to {path}, but OCR data could not be saved "
                f"to SQLite.\n\n{exc}"
            )
            self.set_status("Text saved; SQLite storage failed")
            return

        self.set_status(
            f"Saved text and image data to {database_path}"
        )

    def show_saved_records(self):
        try:
            records = list_records()
        except Exception as exc:
            messagebox.showerror(
                "Database Error",
                str(exc)
            )
            return

        if not records:
            messagebox.showinfo(
                "Saved Data",
                f"No records saved yet.\n\nDatabase:\n{get_database_path()}"
            )
            return

        window = tk.Toplevel(self.root)
        window.title("Saved OCR Data")
        window.geometry("1000x650")
        window.minsize(760, 500)

        content = ttk.PanedWindow(window, orient="vertical")
        content.pack(fill="both", expand=True, padx=10, pady=10)

        records_frame = ttk.LabelFrame(
            content,
            text="Saved records",
            padding=6
        )
        details_frame = ttk.LabelFrame(
            content,
            text="Selected record",
            padding=6
        )
        content.add(records_frame, weight=1)
        content.add(details_frame, weight=2)

        columns = (
            "id",
            "created_at",
            "source_type",
            "source_file",
            "text_file",
            "text_preview",
        )
        tree = ttk.Treeview(
            records_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )
        for column, heading in (
            ("id", "ID"),
            ("created_at", "Saved at (UTC)"),
            ("source_type", "Source"),
            ("source_file", "Source file"),
            ("text_file", "Text file"),
            ("text_preview", "Saved text"),
        ):
            tree.heading(column, text=heading)
        tree.column("id", width=50, stretch=False)
        tree.column("created_at", width=175, stretch=False)
        tree.column("source_type", width=110, stretch=False)
        tree.column("source_file", width=175, stretch=False)
        tree.column("text_file", width=175, stretch=False)
        tree.column("text_preview", width=350)

        scrollbar = ttk.Scrollbar(
            records_frame,
            orient="vertical",
            command=tree.yview
        )
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        details_pane = ttk.PanedWindow(
            details_frame,
            orient="horizontal"
        )
        details_pane.pack(fill="both", expand=True)

        image_frame = ttk.LabelFrame(
            details_pane,
            text="Stored image",
            padding=6
        )
        text_frame = ttk.LabelFrame(
            details_pane,
            text="Stored text",
            padding=6
        )
        details_pane.add(image_frame, weight=1)
        details_pane.add(text_frame, weight=2)

        image_label = ttk.Label(
            image_frame,
            text="Select a record to view its image",
            anchor="center"
        )
        image_label.pack(fill="both", expand=True)

        metadata = tk.StringVar(value="Select a record to view its details.")
        ttk.Label(
            text_frame,
            textvariable=metadata,
            wraplength=570,
            justify="left"
        ).pack(fill="x", pady=(0, 6))

        text_container = ttk.Frame(text_frame)
        text_container.pack(fill="both", expand=True)
        stored_text = tk.Text(
            text_container,
            wrap="word",
            state="disabled"
        )
        text_scrollbar = ttk.Scrollbar(
            text_container,
            orient="vertical",
            command=stored_text.yview
        )
        stored_text.configure(yscrollcommand=text_scrollbar.set)
        stored_text.pack(side="left", fill="both", expand=True)
        text_scrollbar.pack(side="right", fill="y")

        def show_selected_record(event=None):
            tree_view = event.widget if event is not None else tree
            selection = tree_view.selection()
            if not selection:
                return

            try:
                record = load_record(int(selection[0]))
            except Exception as exc:
                messagebox.showerror("Database Error", str(exc), parent=window)
                return

            if record is None:
                messagebox.showerror(
                    "Database Error",
                    "The selected record no longer exists.",
                    parent=window
                )
                return

            source_path = record["source_path"] or "No source file"
            metadata.set(
                f"Record {record['id']} | {record['created_at']} UTC\n"
                f"Source: {record['source_type']} ({source_path})\n"
                f"Text file: {record['text_file_path']}"
            )
            stored_text.configure(state="normal")
            stored_text.delete("1.0", tk.END)
            stored_text.insert("1.0", record["recognized_text"])
            stored_text.configure(state="disabled")

            if record["source_image"]:
                try:
                    with Image.open(BytesIO(record["source_image"])) as image:
                        preview = image.copy()
                    preview.thumbnail((360, 300))
                    photo = ImageTk.PhotoImage(preview)
                except Exception as exc:
                    messagebox.showerror(
                        "Image Error",
                        str(exc),
                        parent=window
                    )
                    return
                image_label.configure(image=photo, text="")
                image_label.image = photo
            else:
                image_label.configure(
                    image="",
                    text="No image was stored for this record"
                )
                image_label.image = None

        tree.bind("<<TreeviewSelect>>", show_selected_record)

        for record in records:
            source_path = record["source_path"]
            text_preview = " ".join(record["recognized_text"].split())
            if len(text_preview) > 120:
                text_preview = text_preview[:117] + "..."
            tree.insert(
                "",
                "end",
                iid=str(record["id"]),
                values=(
                    record["id"],
                    record["created_at"],
                    record["source_type"],
                    Path(source_path).name if source_path else "No source file",
                    Path(record["text_file_path"]).name,
                    text_preview,
                ),
            )

        first_record = tree.get_children()[0]
        tree.selection_set(first_record)
        tree.focus(first_record)
        show_selected_record()

    def select_all(self):
        self.text_area.tag_add(
            "sel",
            "1.0",
            "end-1c"
        )

        self.text_area.mark_set(
            "insert",
            "1.0"
        )

        self.text_area.see("insert")
        self.text_area.focus_set()

    def clear_all(self):
        self.text_area.delete(
            "1.0",
            tk.END
        )

        self.image_label.configure(
            image="",
            text="No image captured yet"
        )

        self.preview_image = None
        self.current_image = None
        self.current_image_source_type = "manual"
        self.current_image_source_path = None

        self.set_status("Cleared")


if __name__ == "__main__":
    root = tk.Tk()
    app = ScreenOCR(root)
    root.mainloop()
