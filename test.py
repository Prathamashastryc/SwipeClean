import os
import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image
import imagehash
import matplotlib.pyplot as plt
from send2trash import send2trash
import cv2

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

SUPPORTED_FORMATS = (".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov")


class SwipeClean(ctk.CTk):

    def __init__(self):
        super().__init__()

        # ================= WINDOW =================
        self.title("SwipeClean Pro")
        self.geometry("950x650")
        self.eval('tk::PlaceWindow . center')
        self.minsize(900, 600)

        self.files = []
        self.index = 0
        self.space_saved = 0

        # ================= SIDEBAR =================
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")

        ctk.CTkLabel(
            self.sidebar,
            text="SwipeClean",
            font=("Arial", 22, "bold")
        ).pack(pady=30)

        ctk.CTkButton(self.sidebar, text="📸 Media Swipe", command=self.show_media).pack(pady=10, padx=15)
        ctk.CTkButton(self.sidebar, text="🔁 Duplicate Detector", command=self.show_duplicates).pack(pady=10, padx=15)
        ctk.CTkButton(self.sidebar, text="📊 Storage Graph", command=self.show_graph_section).pack(pady=10, padx=15)

        # ================= CONTENT =================
        self.content = ctk.CTkFrame(self)
        self.content.pack(side="right", expand=True, fill="both")

        self.init_media_section()
        self.init_duplicate_section()
        self.init_graph_section()

        self.show_media()

    # ==================================================
    # MEDIA SECTION
    # ==================================================
    def init_media_section(self):
        self.media_frame = ctk.CTkFrame(self.content)

        ctk.CTkLabel(
            self.media_frame,
            text="Media Swipe Cleaner",
            font=("Arial", 24, "bold")
        ).pack(pady=15)

        self.image_label = ctk.CTkLabel(self.media_frame, text="")
        self.image_label.pack(expand=True)

        self.info_label = ctk.CTkLabel(self.media_frame, text="")
        self.info_label.pack(pady=5)

        self.stats_label = ctk.CTkLabel(self.media_frame, text="Space Saved: 0 MB")
        self.stats_label.pack(pady=5)

        btn_frame = ctk.CTkFrame(self.media_frame)
        btn_frame.pack(pady=15)

        ctk.CTkButton(
            btn_frame,
            text="⬅ Delete",
            width=150,
            fg_color="#8B0000",
            hover_color="#A00000",
            command=self.delete_file
        ).grid(row=0, column=0, padx=20)

        ctk.CTkButton(
            btn_frame,
            text="Keep ➡",
            width=150,
            fg_color="#006400",
            hover_color="#008000",
            command=self.keep_file
        ).grid(row=0, column=1, padx=20)

        ctk.CTkButton(
            self.media_frame,
            text="Select Folder",
            command=self.load_media_folder
        ).pack(pady=10)

        self.bind("<Left>", self.delete_file)
        self.bind("<Right>", self.keep_file)

    def load_media_folder(self):
        folder = filedialog.askdirectory()
        if not folder:
            return

        self.files = []
        for root, _, files in os.walk(folder):
            for file in files:
                if file.lower().endswith(SUPPORTED_FORMATS):
                    self.files.append(os.path.join(root, file))

        self.index = 0
        self.space_saved = 0
        self.update_stats()
        self.show_media_file()

    def show_media_file(self):
        if not self.files:
            return

        if self.index >= len(self.files):
            messagebox.showinfo("Done", "Finished reviewing files.")
            return

        file_path = self.files[self.index]

        try:
            if file_path.lower().endswith((".mp4", ".mov")):
                cap = cv2.VideoCapture(file_path)
                success, frame = cap.read()
                cap.release()
                if success:
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(frame)
                else:
                    self.image_label.configure(text="Video Preview Unavailable", image=None)
                    return
            else:
                img = Image.open(file_path)

            img.thumbnail((750, 450))
            self.tk_img = ctk.CTkImage(light_image=img, size=img.size)
            self.image_label.configure(image=self.tk_img, text="")

            size_mb = os.path.getsize(file_path) / (1024 * 1024)
            self.info_label.configure(
                text=f"{os.path.basename(file_path)} | {size_mb:.2f} MB"
            )

        except Exception:
            self.index += 1
            self.show_media_file()

    def delete_file(self, event=None):
        if self.index >= len(self.files):
            return

        try:
            path = self.files[self.index]
            size = os.path.getsize(path)
            send2trash(path)
            self.space_saved += size
        except Exception:
            pass

        self.index += 1
        self.update_stats()
        self.show_media_file()

    def keep_file(self, event=None):
        self.index += 1
        self.show_media_file()

    def update_stats(self):
        self.stats_label.configure(
            text=f"Space Saved: {self.space_saved / (1024 * 1024):.2f} MB"
        )

    # ==================================================
    # DUPLICATE SECTION
    # ==================================================
    def init_duplicate_section(self):
        self.dup_frame = ctk.CTkFrame(self.content)

        ctk.CTkLabel(
            self.dup_frame,
            text="Duplicate Image Detector",
            font=("Arial", 24, "bold")
        ).pack(pady=20)

        self.dup_result = ctk.CTkTextbox(self.dup_frame, width=700, height=400)
        self.dup_result.pack(pady=20)

        ctk.CTkButton(
            self.dup_frame,
            text="Select Folder & Scan",
            command=self.scan_duplicates
        ).pack(pady=10)

    def scan_duplicates(self):
        folder = filedialog.askdirectory()
        if not folder:
            return

        self.dup_result.delete("1.0", "end")

        hashes = {}
        duplicates = []

        for root, _, files in os.walk(folder):
            for file in files:
                if file.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                    path = os.path.join(root, file)
                    try:
                        img = Image.open(path)
                        h = imagehash.phash(img)
                        if h in hashes:
                            duplicates.append(path)
                        else:
                            hashes[h] = path
                    except Exception:
                        pass

        if duplicates:
            for dup in duplicates:
                self.dup_result.insert("end", dup + "\n")
        else:
            self.dup_result.insert("end", "No duplicates found.")

    # ==================================================
    # STORAGE GRAPH SECTION (UPGRADED)
    # ==================================================
    def init_graph_section(self):
        self.graph_frame = ctk.CTkFrame(self.content)

        ctk.CTkLabel(
            self.graph_frame,
            text="Storage Usage Graph",
            font=("Arial", 24, "bold")
        ).pack(pady=20)

        ctk.CTkButton(
            self.graph_frame,
            text="Select Folder & Generate Graph",
            command=self.generate_graph
        ).pack(pady=20)

    def generate_graph(self):
        folder = filedialog.askdirectory()
        if not folder:
            return

        image_size = 0
        video_size = 0
        other_size = 0

        for root, _, files in os.walk(folder):
            for file in files:
                try:
                    path = os.path.join(root, file)
                    size = os.path.getsize(path)

                    if file.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                        image_size += size
                    elif file.lower().endswith((".mp4", ".mov")):
                        video_size += size
                    else:
                        other_size += size
                except Exception:
                    pass

        image_mb = image_size / (1024 * 1024)
        video_mb = video_size / (1024 * 1024)
        other_mb = other_size / (1024 * 1024)

        labels = ["Images", "Videos", "Other"]
        values = [image_mb, video_mb, other_mb]
        colors = ["#4CAF50", "#2196F3", "#9E9E9E"]

        plt.style.use("dark_background")
        fig, ax = plt.subplots(figsize=(8, 5))

        bars = ax.bar(labels, values, color=colors)

        ax.set_title("Storage Usage Breakdown (MB)", fontsize=14, pad=15)
        ax.set_ylabel("Size (MB)")
        ax.grid(True, linestyle="--", alpha=0.3)

        for bar in bars:
            height = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                height,
                f"{height:.1f} MB",
                ha="center",
                va="bottom",
                fontsize=10
            )

        plt.tight_layout()
        plt.show()

    # ==================================================
    # SECTION SWITCHING
    # ==================================================
    def show_media(self):
        self.dup_frame.pack_forget()
        self.graph_frame.pack_forget()
        self.media_frame.pack(expand=True, fill="both")

    def show_duplicates(self):
        self.media_frame.pack_forget()
        self.graph_frame.pack_forget()
        self.dup_frame.pack(expand=True, fill="both")

    def show_graph_section(self):
        self.media_frame.pack_forget()
        self.dup_frame.pack_forget()
        self.graph_frame.pack(expand=True, fill="both")


if __name__ == "__main__":
    app = SwipeClean()
    app.mainloop()