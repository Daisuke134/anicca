import hashlib,json,tempfile,unittest
from pathlib import Path
from provenance import decode_manifest,encode_manifest,verify_snapshot
class ManifestTest(unittest.TestCase):
 def setUp(self):
  self.digest=hashlib.sha256(b'file bytes').hexdigest(); self.legacy={'base_files':{'tokenizer.json':self.digest}};self.v2={'base_files_schema':2,'base_files':encode_manifest(self.legacy['base_files'])}
 def test_legacy(self):self.assertEqual(decode_manifest(self.legacy),self.legacy['base_files'])
 def test_v2(self):self.assertEqual(decode_manifest(self.v2),self.legacy['base_files'])
 def test_duplicate(self):
  with self.assertRaises(ValueError):decode_manifest({'base_files_schema':2,'base_files':self.v2['base_files']*2})
 def test_bad_path(self):
  with self.assertRaises(ValueError):decode_manifest({'base_files':{'../tokenizer.json':self.digest}})
 def test_bad_digest(self):
  with self.assertRaises(ValueError):decode_manifest({'base_files':{'tokenizer.json':'0'*63}})
 def test_bad_version(self):
  with self.assertRaises(ValueError):decode_manifest({'base_files_schema':3,'base_files':[]})
 def test_bad_shape(self):
  with self.assertRaises(ValueError):decode_manifest({'base_files_schema':2,'base_files':[{'filename':'a','sha256':self.digest,'extra':1}]})
 def test_empty(self):
  with self.assertRaises(ValueError):decode_manifest({'base_files':{}})
 def test_snapshot(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'tokenizer.json';p.write_bytes(b'file bytes');self.assertEqual(verify_snapshot(self.v2,d),1)
   p.write_bytes(b'changed');
   with self.assertRaises(ValueError):verify_snapshot(self.v2,d)
   p.unlink()
   with self.assertRaises(ValueError):verify_snapshot(self.v2,d)
 def test_unknown_file(self):
  with tempfile.TemporaryDirectory() as d:
   (Path(d)/'tokenizer.json').write_bytes(b'file bytes');(Path(d)/'extra').touch()
   with self.assertRaises(ValueError):verify_snapshot(self.v2,d)
if __name__=='__main__':unittest.main()
