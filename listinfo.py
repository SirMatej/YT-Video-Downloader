import yt_dlp

link = "https://youtu.be/F9B9GB_ZP14"

with yt_dlp.YoutubeDL({"quiet": True, 'cookiesfrombrowser' : True}) as ydl:
    info = ydl.extract_info(link, download=False)
    print(info)

    for fmt in info["formats"]:
        print("-----------------------------------")
        size = fmt.get("filesize_approx") or fmt.get("filesize")

        if size is not None:
            size = f"{size / 1024 / 1024:.1f} MB"
        else:
            size = "unknown"

        print(f"{fmt.get("format")}, {fmt.get("ext")}, {fmt.get("protocol")}, {size}")