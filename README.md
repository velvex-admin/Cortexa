# Cortexa

A private, faithful copy of the space industry of 31 December 2026 on Earth, the Moon and Mars, and a proving ground for your own inventions.

This is Version 2, made for one Chromebook. It runs entirely on your computer. Nothing you make leaves it unless you save a copy to a drive yourself.

## Installing

1. In the Files app, drag `cortexa-2.7.0.tar.gz` from **Downloads** into **Linux files**.
2. Open the **Terminal** app, choose **Linux**, and paste this line:

   ```bash
   tar -xzf ~/cortexa-2.7.0.tar.gz -C /tmp && bash /tmp/cortexa-2.7.0/scripts/install.sh
   ```

A first installation takes about fifteen minutes on a good connection, downloads roughly 1.3 GB in all, and uses about 1.7 GB of the Linux disk. Maps you visit are kept up to a limit of 2 GB, which you can change under Settings, Storage and copies.

To update, close Cortexa and do the same with the newer file. From 1.1.0 almost nothing is downloaded; from 1.0.0 about 520 MB of materials. Your world is kept, a safety copy is made first, and the previous version comes back by itself if the new one fails its checks.

## Starting and stopping

- Start: the **Cortexa** icon among the Linux apps in the launcher, or `cortexa` in the Terminal.
- Stop: close the window. The part that runs behind it saves a safety copy and ends by itself after fifteen minutes; `cortexa stop` ends it at once.
- Check everything: `cortexa selftest`.
- Remove the program but keep your world: `bash ~/Cortexa/scripts/uninstall.sh`.

## Where things are

| Folder | Holds |
|---|---|
| `~/Cortexa` | The program. Replaced by updates. |
| `~/CortexaData` | Everything you make, and the maps. Never replaced. |

If your home folder is itself under Git, both folders are ignored by it automatically.

## Using a portable drive

ChromeOS does not let programs run directly from a USB drive, so the program is installed once on each computer and your **world** travels on the drive.

1. Plug in the drive. In the Files app, right-click it and choose **Share with Linux**.
2. In Cortexa: Settings, **Portable drive**, **Save my world here**.
3. On the other computer, install Cortexa, plug in the drive, share it in the same way, and choose **Open this world**.

Cortexa never overwrites a world that is further along without asking, and always sets the old one aside.

## Documents

- `docs/PROJECT_STATE.md`: what is finished, what is not, and what is known to be wrong.
- `docs/DECISIONS.md`: every technical decision and its reason.
- `docs/PLAN_CORTEXA_2.md`: the plan of Version 2. Where it differs, the decisions are newer.
