"""Test media for TestMu AI injection and uploadMedia.

Flow from the docs: upload the file with the media API -> get its lt://MEDIA id -> use the id in the test.
  https://www.testmuai.com/support/docs/upload-media/
"""
import json
from pathlib import Path

from framework import lt_api

MEDIA_DIR = Path(__file__).resolve().parent.parent / "media"

# key -> (file in media/, TestMu AI media type)
MEDIA_KIT = {
    "media": ("testmu_red.png", "image"),              # image injection (and uploadMedia)
    "media_video": ("testmu_green.mp4", "video"),      # video injection (and uploadMedia)
    "media_audio": ("testmu_tone_1khz.wav", "audio"),  # audio injection
    "media_doc_pdf": ("testmu_sample.pdf", "doc"),     # uploadMedia: documents go to Download
    "media_doc_txt": ("testmu_sample.txt", "doc"),
}


def upload_kit(save_to, log=print):
    """Upload every file in MEDIA_KIT and save {key: lt://MEDIA...} as JSON. Returns the dict."""
    ids = {}
    for key, (name, kind) in MEDIA_KIT.items():
        ids[key] = lt_api.upload_media(MEDIA_DIR / name, kind, custom_id=Path(name).stem)
        log("  uploaded {:<22} type={:<6} -> {}".format(name, kind, ids[key]))
        Path(save_to).write_text(json.dumps(ids, indent=2))
    return ids
