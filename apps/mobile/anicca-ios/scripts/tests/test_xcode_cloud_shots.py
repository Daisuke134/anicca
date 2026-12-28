import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import xcode_cloud_shots  # noqa: E402

UUID = "00000000-0000-0000-0000-000000000000"


class PicturesTests(unittest.TestCase):
    def test_each_picture_gets_its_own_name(self):
        def attachment(name, key):
            return f"K8:filename[S6:StringK2:_vV57:{name}_0_{UUID}.png]K10:payloadRef[K2:id[S6:StringK2:_vV90:{key}]]"

        with tempfile.TemporaryDirectory() as place:
            path = Path(place) / "r.zip"
            with zipfile.ZipFile(path, "w") as bundle:
                bundle.writestr("a.xcresult/Data/data.0~one==", b"\x89PNG1")
                bundle.writestr("a.xcresult/Data/data.0~two==", b"\x89PNG2")
                bundle.writestr("a.xcresult/Data/data.0~rec==", attachment("05-home", "0~one==") + attachment("60-guest", "0~two=="))
            self.assertEqual(xcode_cloud_shots.pictures(path), {"05-home": b"\x89PNG1", "60-guest": b"\x89PNG2"})


if __name__ == "__main__":
    unittest.main()
