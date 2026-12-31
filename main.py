DEBUG_LINKS = {"vid": "https://youtu.be/pXSVNgRAodU?si=KKFK_pPgTcofn6hY",
               "playlist": "https://youtube.com/playlist?list=PLBRObSmbZluRbg6t8dOrwjpddpOxxrMyG&si=jQYH-1zFSR0qvnMo"}
is_DEBUG = False

import os
import sys
import yt_dlp
from yt_dlp.utils import DownloadError
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog
from math import floor
import threading
import re
import queue

root = tk.Tk()

result_queue = queue.Queue()
qualities = []
maxLabelLenght = 30
downloading = False

def DEBUG():
    playlistEntries.insert("", "end", values=("✓", format_duration(1234), "This is a test w/actual download link", "9999K", " ⋮ ", True, "pXSVNgRAodU"))
    playlistEntries.insert("", "end", values=("✕", format_duration(1234), "This is a disabled test w/actual download link", "9999K", " ⋮ ", False, "pXSVNgRAodU"), tags=("disabled",))
    playlistEntries.insert("", "end", values=("!", format_duration(1234), "This is a warn test w/actual download link", "9999K", " ⋮ ", False, "pXSVNgRAodU"), tags=("disabled",))

    debugmenu = tk.Menu(root, tearoff=0)
    debugmenu.add_command(label="Copy debug video link", command=lambda: root.clipboard_append(f"{DEBUG_LINKS['vid']}"))
    debugmenu.add_command(label="Copy debug playlist link", command=lambda: root.clipboard_append(f"{DEBUG_LINKS['playlist']}"))
    debugmenu.add_separator()
    debugmenu.add_command(label="Hide debug menu", command=lambda: root.config(menu=""))
    root.config(menu=debugmenu)

def download(link):
    def retry_download(link):
        try:
            with yt_dlp.YoutubeDL(settings) as ydl:
                ydl.download([link])
                playlistEntries.delete(item)
        except Exception as e:
            if messagebox.askretrycancel("Video download failed", f"An error appeared while downloading video '{playlistEntries.item(item, "values")[2]}'. You can retry downloading it again, or skip it.\n\n{e}"):
                retry_download(link)
            else:
                playlistEntries.set(item, "download", "False")
                playlistEntries.set(item, "status", "!")
                return
    try:
        global downloading
        downloading = True
        update_progress_label("\nStarting download..")
        qualityTranslation = {"Best quality avaiable": "bestvideo", "Up to 4K": "bestvideo[height<=2160]", "Up to 1440p": "bestvideo[height<=1440]", "Up to 1080p": "bestvideo[height<=1080]", "Up to 720p": "bestvideo[height<=720]", "Up to 480p": "bestvideo[height<=480]", "Up to 360p": "bestvideo[height<=360]", "Up to 240p": "bestvideo[height<=240]", "Up to 144p": "bestvideo[height<=144]"}
        block_UI(resetQualities=False)
        loadBtn.config(state="disabled", cursor="no")

        if settings.get('outtmpl') == None:
            messagebox.showerror("No directory", "Choose a directory (folder) to download the video!")
            return

        if isPlaylist:
            selectedQuality = qualitySelection.get()
            pattern = re.compile("|".join(map(re.escape, sorted(qualityTranslation.keys(), key=len, reverse=True))))
            selectedQuality = pattern.sub(lambda m: qualityTranslation[m.group(0)], selectedQuality)
            settings.update({'format': f"{selectedQuality}+bestaudio/best"})
        else:
            selectedQuality = qualitySelection.get()
            selectedQuality = selectedQuality.split(" - ")
            settings.update({'format': f"{selectedQuality[0]}+bestaudio/best"})

        maxEntries = len(playlistEntries.get_children())
        indexProgress.config(maximum=maxEntries)
        update_index_progress_label(0, maxEntries)
        for item in playlistEntries.get_children():
            num = playlistEntries.index(item)+1
            if playlistEntries.item(item, "values")[5] == "True":
                link = f"https://www.youtube.com/watch?v={playlistEntries.item(item, 'values')[6]}"

                with yt_dlp.YoutubeDL(settings) as ydl:
                    try:
                        ydl.download([link])
                        playlistEntries.delete(item) #NOTE: V budoucnu dám možnost na změnění co se stane s videem v treeview po stažení
                    except Exception as e:
                        if messagebox.askretrycancel("Video download failed", f"An error appeared while downloading video '{playlistEntries.item(item, "values")[2]}'. You can retry downloading it again, or skip it.\n\n{e}"):
                            retry_download(link)
                        else:
                            playlistEntries.set(item, "download", "False")
                            playlistEntries.set(item, "status", "!")
                            continue
            indexProgress.config(value=num)
            update_index_progress_label(num, maxEntries)
        update_progress_label("\nDownload successful!")
    except Exception as e:
        update_progress_label("\nDownloading failed!")
        messagebox.showerror("Download failed", f"An error happened while downloading the video.\n{e}")
    finally:
        downloading = False
        unblock_UI(False)
        loadBtn.config(state="active", cursor="hand2")
        update_progress(0)

def start_load_thread(link):
    global qualities
    if not link:
        messagebox.showerror("No link", "Enter a youtube link to load!")
        return
    elif "youtu.be" not in link and "youtube" not in link:
        if not messagebox.askyesno("Maybe invalid link", "The link you pasted may be invalid. If you are sure that it's valid, press 'yes' to continue. Otherwise click 'no'."):
            return
        
    update_progress_label("\nLoading..")
    loadBtn.config(state="disabled", cursor="no")
    playlistEntries.delete(*playlistEntries.get_children())
    qualities = []

    root.after(1, check_result_queue)
    threading.Thread(target=load, args=(link,), daemon=True).start()

def load(link):
    global qualities, isPlaylist
    try:
        with yt_dlp.YoutubeDL({"quiet": True, 'extract_flat': False}) as ydl:
            info = ydl.extract_info(link, download=False)

            isPlaylist = 'entries' in info
            if isPlaylist:
                result_queue.put(("start_loading", "playlist"))
                totalDur = 0
                for video in info['entries']:
                    result_queue.put(("playlist_status", f"{info['entries'].index(video)+1}/{len(info['entries'])}"))
                    title, lenght = video['title'] or "unknown", video['duration'] or 0
                    bestFormat = video['formats'][-1]
                    bestQuality = bestFormat['format'].split(" - ")[1] or "unknown"
                    videoId = video.get("id", None)
                    totalDur += lenght

                    result_queue.put(("insert_playlist_vid", ("✓", format_duration(lenght), title, bestQuality, " ⋮ ", True, videoId)))

                qualities = ["Best quality avaiable", "Up to 4K", "Up to 1440p", "Up to 1080p", "Up to 720p", "Up to 480p", "Up to 360p", "Up to 240p", "Up to 144p"]
                update_info(info['title'], info['uploader'], totalDur)
            else:
                result_queue.put(("start_loading", "video"))
                title, author, lenght = info["title"] or "unknown", info["uploader"] or "unknown", info["duration"] or 0
                update_info(title, author, lenght)

                for fmt in info["formats"]:
                    size = fmt.get("filesize_approx") or fmt.get("filesize")
                    if size is not None:
                        size = format_bytes(size)
                    else:
                        size = "unknown size"

                    txt = f"{fmt.get("format")} | {size}"
                    qualities.insert(0, txt)

                if len(qualities) == 0:
                    result_queue.put(("err", "No quality available for this video!"))
                else:
                    result_queue.put(("insert_playlist_vid", ("✓", format_duration(lenght), title, qualities[0], " ⋮ ", True, info.get("id", None))))

        result_queue.put(("exit", 0))
    except DownloadError as e:
        result_queue.put(("load_err", e))
    except Exception as e:
        result_queue.put(("err", e))
        print(e)

def check_result_queue():
    try:
        status, data = result_queue.get_nowait()
    except queue.Empty:
        root.after(100, check_result_queue)
        return

    if status == "exit":
        update_progress_label("\nLoad successful!")
        loadBtn.config(state="active", cursor="hand2")
        unblock_UI()
        return
    elif status == "err":
        update_progress_label("\nLoad failed!")
        messagebox.showerror("Load failed", f"An error happened while loading the video.\n\n{data}")
        loadBtn.config(state="active", cursor="hand2")
        return
    elif status == "load_err":
        if "Private video" in str(data):
            update_progress_label("\nLoad failed!")
            messagebox.showerror("Load failed", f"The video is private and cannot be downloaded.\n\n{data}")
        elif "Video unavailable" in str(data):
            update_progress_label("\nLoad failed!")
            messagebox.showerror("Load failed", f"The video is unavailable and cannot be downloaded.\n\n{data}")
        else:
            update_progress_label("\nLoad failed!")
            messagebox.showerror("Load failed", f"The video cannot be downloaded.\n\n{data}")
        loadBtn.config(state="active", cursor="hand2")
        return

    if status == "start_loading":
        if data == "playlist":
            update_progress_label("\nLoading playlist..")
        else:
            update_progress_label("\nLoading video..")
    elif status == "playlist_status":
        update_progress_label(f"\nLoading playlist.. ({data})")
    elif status == "insert_playlist_vid":
        playlistEntries.insert('', 'end', values=(data[0], data[1], data[2], data[3], data[4], data[5], data[6]))

    root.after(100, check_result_queue)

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
    try:
        b = int(b)
    except:
        return b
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

def update_index_progress_label(actual, total):
    indexLabel.config(text=f"{actual}/{total} Downloaded")

def unblock_UI(resetQualities = True):
    downloadBtn.config(state="active", cursor="hand2")
    qualitySelection.config(state="active", cursor="hand2", values=qualities)
    qualitySelection.update()
    qualitySelection.current(0) if resetQualities else None
    downloadBtn.update()

def block_UI(*args, resetQualities = True):
    global qualities
    qualities = [] if resetQualities else qualities

    downloadBtn.config(state="disabled", cursor="no")
    qualitySelection.config(state="disabled", cursor="no")
    qualitySelection.update()
    downloadBtn.update()

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

def create_Menu(event, rightClick=False):
    selected = playlistEntries.selection()
    item = playlistEntries.identify_row(event.y)
    print(selected, rightClick)

    if not item:
        return
    if playlistEntries.identify_column(event.x) != "#5" and not rightClick:
        return

    value = tk.BooleanVar(value=playlistEntries.set(item, "download") == "True")
    menu = tk.Menu(root, tearoff=0)

    def changeValue(val):
        playlistEntries.set(item, "download", str(val.get()))
        playlistEntries.set(item, "status", "✕" if playlistEntries.item(item, "values")[5] == "False" else "✓")
        playlistEntries.item(item, tags=("disabled",) if playlistEntries.item(item, "values")[5] == "False" else ())
        playlistEntries.selection_remove(item)

    def changeValueMulti(val):
        for i in selected:
            playlistEntries.set(i, "download", str(val.get()))
            playlistEntries.set(i, "status", "✕" if playlistEntries.item(i, "values")[5] == "False" else "✓")
            playlistEntries.item(i, tags=("disabled",) if playlistEntries.item(i, "values")[5] == "False" else ())

    maxLabelLenght = 25
    name = playlistEntries.item(item, "values")[2] if len(playlistEntries.item(item, "values")[2]) <= maxLabelLenght else playlistEntries.item(item, "values")[2][:maxLabelLenght - 3] + "..."
    if len(selected) == 1:
        playlistEntries.selection_set(item)
        menu.add_checkbutton(label=f"Download '{name}'" if playlistEntries.item(item, "values")[0] != "!" else f"Download '{name}' anyway", variable=value, command=lambda: changeValue(value))
        menu.add_separator()
        menu.add_command(label="Copy video link", command=lambda: root.clipboard_append(f"https://www.youtube.com/watch?v={playlistEntries.item(item, 'values')[6]}"))
        menu.add_command(label="Open video in browser", command=lambda: os.system(f"start https://www.youtube.com/watch?v={playlistEntries.item(item, 'values')[6]}"))
    elif len(selected) > 1:
        menu.add_command(label=f"Include all ({len(selected)}) selected videos in download", command=lambda: changeValueMulti(tk.BooleanVar(value=True)))
        menu.add_command(label=f"Exclude all ({len(selected)}) selected videos from download", command=lambda: changeValueMulti(tk.BooleanVar(value=False)))
        menu.add_separator()
        menu.add_command(label="Open all selected videos in browser", command=lambda: [os.system(f"start https://www.youtube.com/watch?v={playlistEntries.item(i, 'values')[6]}") for i in selected])
    else:
        pass

    menu.post(event.x_root, event.y_root)

def on_closing():
    if downloading:
        if not messagebox.askyesno("Download in progress", "A download is in progress. Are you sure you want to exit?"):
            return
    root.destroy()

#region UI
root.title("Youtube Download")
root.geometry("550x495")
root.resizable(False, False)
try:
    root.iconbitmap(resource_path("icon.ico"))
except:
    print("Icon not avaiable!")

settings = {
    'progress_hooks': [progress_hook],
    'format': None,
    'write_thumbnail': True,
    'outtmpl': None,
    "merge_output_format": "mp4",}
root.protocol("WM_DELETE_WINDOW", on_closing)

link_label = ttk.Label(root, text="Enter the link of\nthe video you want to download")
link_label.place(x=15, y=10)
link_var = tk.StringVar()
link_var.trace_add("write", block_UI)
link = ttk.Entry(root, width=28, textvariable=link_var)
link.place(x=15, y=45)

downloadFolder_label = ttk.Label(root, text=f"Download folder:\n{settings.get('outtmpl')}")
downloadFolder_label.place(x=15, y=80)
downloadFolder_btn = ttk.Button(root, text="Change folder", command=lambda: update_download_folder(filedialog.askdirectory()))
downloadFolder_btn.place(x=15, y=115)

loadBtn = ttk.Button(root, text="Load", command=lambda: start_load_thread(link.get()), cursor="hand2")
loadBtn.place(x=15, y=455)

downloadBtn = ttk.Button(root, text="Download!", command=lambda: threading.Thread(
    target=download, args=(link.get(),), daemon=True
).start(), cursor="no")
downloadBtn.place(x=105, y=455)

infoLabel = ttk.Label(root, text="Loaded information", font=("Arial", 10, "bold"))
infoLabel.place(x=225, y=10)
infoBoard = ttk.Label(root, text="", wraplength=300)
infoBoard.place(x=225, y=25)

qualityLabel = ttk.Label(root, text="Quality selection", font=("Arial", 10, "bold"))
qualityLabel.place(x=225, y=100)
qualitySelection = ttk.Combobox(root, width=48, values=qualities)
qualitySelection.place(x=225, y=120)

progressLabel = ttk.Label(root, text="", font=("Arial", 10))
progressLabel.place(x=15, y=380)
progress = ttk.Progressbar(root, length=250, maximum=100, mode="determinate")
progress.place(x=15, y=420)

indexLabel = ttk.Label(root, text="0/0 Downloaded")
indexLabel.place(x=285, y=400)
#style = ttk.Style(root)
#style.configure("Blue.Horizontal.TProgressbar", background="#4a90e2")
indexProgress = ttk.Progressbar(root, length=250, maximum=100, mode="determinate")
indexProgress.place(x=285, y=420)

playlistLabel = ttk.Label(root, text="Videos to download:")
playlistLabel.place(x=15, y=150)
playlistEntries = ttk.Treeview(
    root,
    columns=("status", "lenght", "title", "bestQuality", "more", "download", "id"),
    displaycolumns=("status", "lenght", "title", "bestQuality", "more"),
    show="headings",
)
playlistEntries.column("#0")
playlistEntries.column("lenght", width=60, minwidth=30, anchor="center")
playlistEntries.column("title", width=258, minwidth=129, anchor="w")
playlistEntries.column("bestQuality", width=120, minwidth=60, anchor="center")
playlistEntries.column("more", width=50, minwidth=50, anchor="center")
playlistEntries.column("status", width=30, minwidth=30, anchor="center")
playlistEntries.heading("lenght", text="Length")
playlistEntries.heading("title", text="Title")
playlistEntries.heading("bestQuality", text="Best Quality")
playlistEntries.heading("more", text="More")
playlistEntries.place(x=15, y=170)
playlistEntries.bind("<ButtonRelease-1>", lambda event: create_Menu(event))
playlistEntries.bind("<Button-3>", lambda event: create_Menu(event, True))
playlistEntries.bind("<Control-a>", lambda event: playlistEntries.selection_set(playlistEntries.get_children()))
playlistEntries.tag_configure("disabled", foreground="gray")

update_info("--", "--", "--")
update_progress_label("\nNone")
block_UI()

DEBUG() if is_DEBUG else None

root.mainloop()