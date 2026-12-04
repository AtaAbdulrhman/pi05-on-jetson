# Step 3: Move the model by USB (no internet on the Jetson)

Robot computers are often **offline**. Then you download the model on a laptop and carry
it on a USB drive.

**The problem:** many USB drives use **FAT32**, and FAT32 can not store a file bigger than
4 GB. A π0.5 checkpoint is one file of about 8 to 15 GB (`model.safetensors`).
The copy fails, or worse, you get a broken file.

**The fix:** split the big file into parts under 4 GB, copy the parts, join them on the
Jetson, and check the result with SHA256.

## 3.1 On the laptop: download and split

```bash
hf download YOUR_USER/pi05_YOUR_TASK --local-dir ~/models/pi05_YOUR_TASK
hf download google/paligemma-3b-pt-224 --include "tokenizer*" --include "special_tokens_map.json" --include "*.model"

bash scripts/split_for_usb.sh ~/models/pi05_YOUR_TASK /Volumes/USB/pi05_YOUR_TASK   # Mac
# Linux: /media/$USER/USB/pi05_YOUR_TASK
```

The tokenizer is saved in `~/.cache/huggingface`. Copy that folder too
(only `hub/models--google--paligemma-3b-pt-224` is needed), or the server can not start offline.

**Test:** on the USB you see `model.safetensors.part_aa`, `part_ab`, ... and a `SHA256SUMS` file.
Eject the USB safely before you pull it out.

## 3.2 On the Jetson: join and check

```bash
bash scripts/join_from_usb.sh /media/$USER/USB/pi05_YOUR_TASK ~/models/pi05_YOUR_TASK
```

**Test:** the script prints `ALL FILES OK`. If it says `CHECKSUM ERROR`, copy that file again.

## Other ways

- Format the USB as **exFAT** (no 4 GB limit; Mac, Windows and Linux can all read it).
- Copy over the local network: `rsync -avP -c ~/models/pi05_YOUR_TASK user@jetson:~/models/`.

Next: [Step 4: Run the server](04_run_the_server.md)
