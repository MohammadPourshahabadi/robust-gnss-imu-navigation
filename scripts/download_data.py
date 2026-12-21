"""Download the UrbanNav-HK-Medium-Urban-1 data used by this project.

    python scripts/download_data.py

Creates this layout, which is what the notebook expects:

    data/UrbanNavDataset/                         <- public UrbanNav repository (README, calibration files)
        UrbanNav-HK-Medium-Urban-1/
            extrinsic.yaml                        <- sensor lever arms / rotations
            xsens_imu_param.yaml                  <- IMU noise parameters
            xsense_imu_medium_urban1.csv          <- Xsens MTi-10 IMU, 400 Hz
            UrbanNav_TST_GT_raw.txt               <- NovAtel SPAN-CPT ground truth
            gnss_rinex.zip
            gnss_rinex/                           <- u-blox F9P / NovAtel RINEX observations
                BRDC00IGS_R_20211370000_01D_MN.rnx <- multi-GNSS broadcast ephemeris (2021, day 137)

Works on Windows, macOS and Linux (Python 3.8+, standard library only; uses git if available).
Files that already exist are skipped, so it is safe to run again.
"""
import gzip
import io
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "data", "UrbanNavDataset")
ROOT = os.path.abspath(ROOT)
SEQ = os.path.join(ROOT, "UrbanNav-HK-Medium-Urban-1")
GNSS = os.path.join(SEQ, "gnss_rinex")

URBANNAV_REPO = "https://github.com/IPNL-POLYU/UrbanNavDataset"

# Public download links from the UrbanNav README.
FILES = [
    ("xsense_imu_medium_urban1.csv", "https://www.dropbox.com/s/2rh1rs15ihpf63u/xsense_imu_medium_urban1.csv?dl=1"),
    ("UrbanNav_TST_GT_raw.txt", "https://www.dropbox.com/s/twsvwftucoytfpc/UrbanNav_TST_GT_raw.txt?dl=1"),
    ("gnss_rinex.zip", "https://www.dropbox.com/sh/2haoy68xekg95zl/AAAkcN4FwhFxkPY1lXsxbJrxa?dl=1"),
]

# Broadcast ephemeris for 17 May 2021 (day of year 137), gzip-compressed RINEX 3.
EPHEMERIS_NAME = "BRDC00IGS_R_20211370000_01D_MN.rnx"
EPHEMERIS_URLS = [
    "https://igs.bkg.bund.de/root_ftp/IGS/BRDC/2021/137/BRDC00IGS_R_20211370000_01D_MN.rnx.gz",
    "ftp://igs-ftp.bkg.bund.de/IGS/BRDC/2021/137/BRDC00IGS_R_20211370000_01D_MN.rnx.gz",
    "ftp://gssc.esa.int/gnss/data/daily/2021/brdc/BRDC00IGS_R_20211370000_01D_MN.rnx.gz",
    "ftp://igs.ign.fr/pub/igs/data/2021/137/BRDC00IGS_R_20211370000_01D_MN.rnx.gz",
]


def fetch(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def get_urbannav_repo():
    if os.path.exists(os.path.join(ROOT, "README.md")):
        print("UrbanNav repository: already present")
        return
    os.makedirs(os.path.dirname(ROOT), exist_ok=True)
    if shutil.which("git") and not os.path.exists(ROOT):
        print("Cloning the UrbanNav repository ...")
        subprocess.run(["git", "clone", "--depth", "1", URBANNAV_REPO, ROOT], check=True)
        return
    print("Downloading the UrbanNav repository as a zip ...")
    data = fetch(URBANNAV_REPO + "/archive/refs/heads/master.zip")
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        top = zf.namelist()[0].split("/")[0]
        for name in zf.namelist():
            rel = name[len(top) + 1:]
            if not rel or name.endswith("/"):
                continue
            dst = os.path.join(ROOT, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with zf.open(name) as src, open(dst, "wb") as out:
                shutil.copyfileobj(src, out)


def get_sequence_files():
    os.makedirs(SEQ, exist_ok=True)
    for name, url in FILES:
        path = os.path.join(SEQ, name)
        if os.path.exists(path) and os.path.getsize(path) > 1024:
            print(f"{name}: already present")
            continue
        print(f"Downloading {name} ...")
        data = fetch(url, timeout=600)
        with open(path, "wb") as f:
            f.write(data)
        print(f"   {len(data) / 1e6:.1f} MB")
    os.makedirs(GNSS, exist_ok=True)
    with zipfile.ZipFile(os.path.join(SEQ, "gnss_rinex.zip")) as zf:
        zf.extractall(GNSS)
    print("RINEX files:", ", ".join(sorted(os.listdir(GNSS))))


def get_ephemeris():
    path = os.path.join(GNSS, EPHEMERIS_NAME)
    if os.path.exists(path) and os.path.getsize(path) > 100_000:
        print(f"{EPHEMERIS_NAME}: already present")
        return
    for url in EPHEMERIS_URLS:
        try:
            print(f"Downloading ephemeris from {url.split('/')[2]} ...")
            raw = gzip.decompress(fetch(url))
            if len(raw) > 100_000:
                with open(path, "wb") as f:
                    f.write(raw)
                print(f"   {len(raw) / 1e6:.1f} MB")
                return
        except Exception as exc:  # try the next mirror
            print(f"   failed: {exc}")
    print("Could not download the ephemeris. The notebook (Block 4) will try again, "
          f"or place {EPHEMERIS_NAME} in {GNSS} yourself.")


if __name__ == "__main__":
    get_urbannav_repo()
    get_sequence_files()
    get_ephemeris()
    print(f"\nDone. Data is in {ROOT}")
    sys.exit(0)
