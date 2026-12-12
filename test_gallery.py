import unittest,re
from pathlib import Path
class Gallery(unittest.TestCase):
 def test_assets(self):
  js=Path('public/app.js').read_text().split('const galleryItems=')[1].split(';')[0]
  files=re.findall(r"\['([^']+)'",js)
  self.assertEqual(len(files),12)
  for file in files:self.assertTrue((Path('public/assets')/file).is_file(),file)
 def test_markup(self):
  html=Path('public/index.html').read_text()
  for ident in ['gallery','galleryGrid','photoDialog','photoCaption','largePhoto','closePhoto','galleryCount','request']:
   self.assertEqual(html.count('id="'+ident+'"'),1)
  self.assertIn('tel:+13012571084',html)
