import os
import yt_dlp
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog
from math import floor
import threading

root = tk.Tk()

qualities = []
maxLabelLenght = 30

def download(link):
    update_progress_label("Downloading started")
    try:
        block_UI(resetQualities=False)
        loadBtn.config(state="disabled", cursor="no")

        if settings.get('outtmpl') == None:
            messagebox.showerror("No directory", "Choose a directory (folder) to download the video!")
            return

        selectedQuality = qualitySelection.get()
        selectedQuality = selectedQuality.split(" - ")
        print("ID:", selectedQuality[0])
        settings.update({'format': selectedQuality[0]})
        
        with yt_dlp.YoutubeDL(settings) as ydl:
            ydl.download([link])

        update_progress_label("Download successful!")
    except Exception as e:
        update_progress_label("Downloading failed!")
        messagebox.showerror("Download failed", f"An error happened while downloading the video.\n{e}")
    finally:
        unblock_UI()
        loadBtn.config(state="active", cursor="hand2")
        update_progress(0)

def load(link):
    update_progress_label("Loading video")
    if not link:
        messagebox.showerror("No link", "Enter a youtube link to load!")
        return
    elif "youtu.be" not in link:
        if not messagebox.askyesno("Maybe invalid link", "The link you pasted may be invalid. If you are sure that it's valid, press 'yes' to continue. Otherwise click 'no'."):
            return

    try:
        with yt_dlp.YoutubeDL({"quiet": True}) as ydl:
            info = ydl.extract_info(link, download=False)
            title, author, lenght = info["title"] or "unknown", info["uploader"] or "unknown", info["duration"] or "unknown"
            update_info(title, author, lenght)

            for fmt in info["formats"]:
                size = fmt.get("filesize_approx") or fmt.get("filesize")
                if size is not None:
                    size = f"{size / 1024 / 1024:.1f} MB"
                else:
                    size = "unknown size"

                txt = f"{fmt.get("format")} | {fmt.get("ext")} | {size}"
                qualities.insert(0, txt)

        update_progress_label("Load successful!")
        unblock_UI()
    except Exception as e:
        update_progress_label("Load failed!")
        messagebox.showerror("Load failed", f"An error happened while loading the video.\n{e}")

def progress_hook(d):
    if d['status'] == 'downloading':
        percent = d.get('downloaded_bytes', 0) / d.get('total_bytes', d.get('total_bytes_estimate', 1)) * 100

        root.after(0, lambda p=percent: update_progress(p))

def update_progress(percent):
    progress['value'] = percent
    update_progress_label(f"Downloading video ({percent}%)") if percent > 0 else None

def format_duration(time):
    try:
        time = int(time)
        minutes, seconds = floor(time / 60), time - floor(time/60) * 60
        return f"{minutes}:{seconds}"
    except:
        return time

def update_info(title, author, duration):
    global infoBoard
    duration = format_duration(duration)
    text = f"Title: {title}\nAuthor: {author}\nDuration: {duration}"
    infoBoard.config(text=text)

def update_download_folder(input):
    if input == "":
        return
    folder = os.path.join(input, '%(title)s.%(ext)s')
    settings.update({'outtmpl': folder})

    if len(input) > maxLabelLenght:
        input = input[:maxLabelLenght-3] + "..."
    downloadFolder_label.config(text=f"Download folder:\n{input}")
    downloadFolder_label.update()

def update_progress_label(txt):
    progressLabel.config(text=f"Status: {txt}")

def unblock_UI():
    downloadBtn.config(state="active", cursor="hand2")
    qualitySelection.config(state="active", cursor="hand2", values=qualities)
    qualitySelection.update()
    qualitySelection.current(0)
    downloadBtn.update()

def block_UI(*args, resetQualities = True):
    global qualities
    qualities = [] if resetQualities else qualities

    downloadBtn.config(state="disabled", cursor="no")
    qualitySelection.config(state="disabled", cursor="no")
    qualitySelection.update()
    downloadBtn.update()

root.title("Youtube Download")
root.geometry("550x250")
settings = {
    'progress_hooks': [progress_hook],
    'format': None,
    'write_thumbnail': True,
    'outtmpl': None,}

link_label = ttk.Label(root, text="Enter the link of\nthe video you want to download")
link_label.place(x=15, y=10)
link_var = tk.StringVar()
link_var.trace_add("write", block_UI)
link = ttk.Entry(root, width=28, textvariable=link_var)
link.place(x=15, y=45)

downloadFolder_label = ttk.Label(root, text=f"Download folder:\n{settings.get('outtmpl')}")
downloadFolder_label.place(x=15, y=95)
downloadFolder_btn = ttk.Button(root, text="Change folder", command=lambda: update_download_folder(filedialog.askdirectory()))
downloadFolder_btn.place(x=15, y=130)

loadBtn = ttk.Button(root, text="Load", command=lambda: threading.Thread(target=load, args=(link.get(),), daemon=True).start(), cursor="hand2")
loadBtn.place(x=15, y=210)

downloadBtn = ttk.Button(root, text="Download!", command=lambda: threading.Thread(
    target=download, args=(link.get(),), daemon=True
).start(), cursor="no")
downloadBtn.place(x=105, y=210)

infoLabel = ttk.Label(root, text="Loaded information", font=("Arial", 10, "bold"))
infoLabel.place(x=225, y=10)
infoBoard = ttk.Label(root, text="", wraplength=300)
infoBoard.place(x=225, y=25)

qualityLabel = ttk.Label(root, text="Quality selection", font=("Arial", 10, "bold"))
qualityLabel.place(x=225, y=100)
qualitySelection = ttk.Combobox(root, width=48, values=qualities)
qualitySelection.place(x=225, y=120)

progressLabel = ttk.Label(root, text="", font=("Arial", 10))
progressLabel.place(x=225, y=190)
progress = ttk.Progressbar(root, length=310, maximum=100, mode="determinate")
progress.place(x=225, y=210)

update_info("--", "--", "--")
update_progress_label("None")
block_UI()

root.mainloop()