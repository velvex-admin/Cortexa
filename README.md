# Cortexa

A private, faithful copy of the space industry of 31 December 2026 on Earth, the Moon and Mars, and a proving ground for your own inventions.

This is Version 2. It runs entirely on your computer: on the Chromebook it was begun on, and with everything it has on a stronger one. Nothing you make leaves it unless you save a copy to a drive yourself.

## Installing

1. In the Files app, drag `cortexa-3.5.1.tar.gz` from **Downloads** into **Linux files**.
2. Open the **Terminal** app, choose **Linux**, and paste this line:

   ```bash
   tar -xzf ~/cortexa-3.5.1.tar.gz -C /tmp && bash /tmp/cortexa-3.5.1/scripts/install.sh
   ```

A first installation takes about fifteen minutes on a good connection, downloads roughly 1.3 GB in all, and uses about 1.7 GB of the Linux disk. Maps you visit are kept up to a limit of 2 GB, or more on a larger disk; you can change it under Settings, Storage and copies.

To update, close Cortexa and do the same with the newer file. From 1.1.0 almost nothing is downloaded; from 1.0.0 about 520 MB of materials. Your world is kept, a safety copy is made first, and the previous version comes back by itself if the new one fails its checks.

## Starting and stopping

- Start: the **Cortexa** icon among the Linux apps in the launcher, or `cortexa` in the Terminal.
- Stop: close the window. The part that runs behind it saves a safety copy and ends by itself after fifteen minutes; `cortexa stop` ends it at once.
- See everything of yours that is kept: Settings, **Your work**, or `cortexa work` in the Terminal.
- Check everything: `cortexa selftest`.
- Remove the program but keep your world: `bash ~/Cortexa/scripts/uninstall.sh`.

## A film of a flight

A graphics chip that is too weak for a smooth picture can still make a perfect film, because every picture may take as long as it needs.

1. Under **Test**, calculate a flight, or open one, and press **Watch it**.
2. Press **Film** at the top right of the bar, choose what is to be filmed, and press **Make the film**.
3. Leave the window open and the computer plugged in. The bar says how long one second of film takes. **Stop and keep it** ends it early.
4. The film plays by itself when it is done. **Save to Downloads** keeps it as a file.

## Talking with the second mind

It needs a language model, a file that runs on this computer alone. Nothing you say leaves the computer. Everything else in Cortexa works without it.

1. Under **Laboratory**, press **Talk to the second mind**.
2. Choose the small one (3.0 GB on the disk, 8 GB of memory) or the large one (7.0 GB, 16 GB), and press **Fetch it**. Cortexa says beforehand if there is not enough room. If the connection breaks, press it again; it goes on where it stopped.
3. Write what you want to know or invent. On a weak computer an answer takes minutes.
4. **Give its room back** deletes it again.

A small language model says wrong things. The figures come from Cortexa; the words around them do not.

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

## Moving to a stronger computer

The same program draws, calculates side by side and keeps as much as the computer carries. Settings, **This computer**, says what is held back, and offers the large surveys of the Moon and Mars to be fetched whole.

On a computer with Linux, install Cortexa as above. On Windows 10 or 11 it runs in the Linux part of Windows. This way has been written with care but has not been tested on a real Windows computer:

1. Open **PowerShell** as administrator, paste this line, and restart the computer when it asks for it:

   ```bash
   wsl --install -d Ubuntu
   ```

2. Open **Ubuntu** from the Start menu and choose a name and a password. Copy the file there; put your Windows name in the place of `NAME`:

   ```bash
   cp /mnt/c/Users/NAME/Downloads/cortexa-3.5.1.tar.gz ~/
   ```

3. Install it:

   ```bash
   tar -xzf ~/cortexa-3.5.1.tar.gz -C /tmp && bash /tmp/cortexa-3.5.1/scripts/install.sh
   ```

4. Start it. The window opens in the browser of Windows, which uses the graphics card:

   ```bash
   ~/.local/bin/cortexa
   ```

Your world comes along on a portable drive, as described above.

## Documents

- `docs/PROJECT_STATE.md`: what is finished, what is not, and what is known to be wrong.
- `docs/DECISIONS.md`: every technical decision and its reason.
- `docs/PLAN_CORTEXA_2.md`: the plan of Version 2. Where it differs, the decisions are newer.
