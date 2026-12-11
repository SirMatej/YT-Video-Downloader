DEBUG_LINKS = {"vid": "https://youtu.be/pXSVNgRAodU?si=KKFK_pPgTcofn6hY",
               "playlist": "https://youtube.com/playlist?list=PLBRObSmbZluRbg6t8dOrwjpddpOxxrMyG&si=jQYH-1zFSR0qvnMo"}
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
    update_progress_label("\nStarting download..")
    try:
        block_UI(resetQualities=False)
        loadBtn.config(state="disabled", cursor="no")

        if settings.get('outtmpl') == None:
            messagebox.showerror("No directory", "Choose a directory (folder) to download the video!")
            return

        selectedQuality = qualitySelection.get()
        selectedQuality = selectedQuality.split(" - ")
        print("ID:", selectedQuality[0])
        settings.update({'format': f"{selectedQuality[0]}+bestaudio/best"})
        
        with yt_dlp.YoutubeDL(settings) as ydl:
            ydl.download([link])

        update_progress_label("\nDownload successful!")
    except Exception as e:
        update_progress_label("\nDownloading failed!")
        messagebox.showerror("Download failed", f"An error happened while downloading the video.\n{e}")
    finally:
        unblock_UI()
        loadBtn.config(state="active", cursor="hand2")
        update_progress(0)

def load(link):
    if not link:
        messagebox.showerror("No link", "Enter a youtube link to load!")
        return
    elif "youtu.be" not in link and "youtube" not in link:
        if not messagebox.askyesno("Maybe invalid link", "The link you pasted may be invalid. If you are sure that it's valid, press 'yes' to continue. Otherwise click 'no'."):
            return

    update_progress_label("\nLoading video")
    try:
        loadBtn.config(state="disabled", cursor="no")   
        with yt_dlp.YoutubeDL({"quiet": True, 'extract_flat': True}) as ydl:
            info = ydl.extract_info(link, download=False)

            isPlaylist = 'entries' in info
            if isPlaylist:
                totalDur = 0
                for video in info['entries']:
                    title, lenght = video['title'] or "unknown", video['duration'] or 'unknown'
                    totalDur += lenght
                    playlistEntries.insert('', 'end', values=(format_duration(lenght), title))

                update_info(info['title'], info['uploader'], totalDur)
            else:
                title, author, lenght = info["title"] or "unknown", info["uploader"] or "unknown", info["duration"] or "unknown"
                update_info(title, author, lenght)

                for fmt in info["formats"]:
                    size = fmt.get("filesize_approx") or fmt.get("filesize")
                    if size is not None:
                        size = format_bytes(size)
                    else:
                        size = "unknown size"

                    txt = f"{fmt.get("format")} | {size}"
                    qualities.insert(0, txt)

        update_progress_label("\nLoad successful!")
        unblock_UI()
    except Exception as e:
        if not isPlaylist:
            update_progress_label("\nLoad failed!")
            messagebox.showerror("Load failed", f"An error happened while loading the video.\n{e}")
    finally:
        loadBtn.config(state="active", cursor="hand2")

def progress_hook(d):
    if d['status'] == 'downloading':
        percent = round(d.get('downloaded_bytes', 0) / d.get('total_bytes', d.get('total_bytes_estimate', 1)) * 100)
        downloaded, total, eta = format_bytes(d.get("downloaded_bytes", "N/A")), format_bytes(d.get("total_bytes") or d.get('total_bytes_estimate', 'N/A')), format_eta(d.get('eta', "N/A"))

        root.after(0, lambda p=percent, i=[downloaded, total, eta]: update_progress(p, i))

def update_progress(percent, info=None):
    progress['value'] = percent
    update_progress_label(f"Downloading video ({percent}%)\n{info[0]}/{info[1]} | ETA: {info[2]}") if percent > 0 else None

def format_eta(eta):
    try:
        int(eta)
        return f"{floor(eta/60)} minutes" if eta >= 60 else f"{floor(eta)}s"
    except:
        return eta

def format_duration(time):
    try:
        time = int(time)
        hours, minutes, seconds = f"{(time // 3600):02}:" if time >= 3600 else "", (time % 3600) // 60, time % 60
        return f"{hours}{minutes:02}:{seconds:02}"
    except:
        return time

def format_bytes(b):
    return f"{b / 1024 / 1024:.0f} MB" #je vtipné že v realitě je to MiB a ne MB :D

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
root.geometry("550x475")
root.resizable(False, False)
settings = {
    'progress_hooks': [progress_hook],
    'format': None,
    'write_thumbnail': True,
    'outtmpl': None,
    "merge_output_format": "mp4",}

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
progressLabel.place(x=225, y=170)
progress = ttk.Progressbar(root, length=310, maximum=100, mode="determinate")
progress.place(x=225, y=210)

playlistLabel = ttk.Label(root, text="Videos in playlist:")
playlistLabel.place(x=15, y=245)
playlistEntries = ttk.Treeview(root, columns=("lenght", "title"), show="headings")
playlistEntries.column("#0")
playlistEntries.column("lenght", width=60, anchor="center")
playlistEntries.column("title", width=458, anchor="w")
playlistEntries.heading("lenght", text="Lenght")
playlistEntries.heading("title", text="Title")
#playlistEntries.insert("", "end", iid="https thing", text="text", values=("12:34", "This is a name of the video"))
playlistEntries.place(x=15, y=265)

update_info("--", "--", "--")
update_progress_label("\nNone")
block_UI()

root.mainloop()