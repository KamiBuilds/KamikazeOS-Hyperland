import os,sys,json,shutil,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
import spotify,theme,pve

class Handoff(unittest.TestCase):
    def test_returning_user(self):
        with tempfile.TemporaryDirectory() as d,patch.object(spotify,'ROOT',Path(d)),patch.object(spotify,'CACHE',Path(d)/'session.json'),patch.object(spotify,'connect') as browser,patch.object(spotify,'fetch') as token:
            spotify.CACHE.write_text(json.dumps(dict(client='existing',expires=0,refresh='old',scope=spotify.SCOPES)))
            token.return_value=dict(access_token='new',refresh_token='rotated',expires_in=3600)
            for op in ('connect','status','connect','authorize-devices'):
                spotify.main([op])
            token.assert_called_once()
            self.assertEqual(json.loads(spotify.CACHE.read_text())['refresh'],'rotated')
            browser.assert_not_called()
            with patch.object(spotify,'access',side_effect=spotify.Expired()):
                self.assertRaises(spotify.Expired,spotify.main,['status'])
                browser.assert_not_called()
                spotify.main(['connect'])
                browser.assert_called_once_with('existing')

    def test_proxmox(self):
        old=dict(url='https://pve:8006',id='a@pve!api',ca='',secret='test')
        blank=dict(old,secret='')
        self.assertEqual(pve.with_saved_secret(old,blank),old)
        for key in ('id','url','ca'):
            self.assertFalse(pve.with_saved_secret(old,dict(blank,**{key:'changed'}))['secret'])

    def test_wallpaper(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,{},clear=True):
            a=Path(tmp)/'kamikazeos'
            b=Path(tmp)/'kamikaze-plasma'
            for folder in (a,b):shutil.copytree(ROOT/'config',folder)
            with patch.object(theme,'BASE',a):
                theme.apply('yoru',a/'wallpapers/2b.jpg')
            with patch.object(theme,'BASE',b):
                restored=theme.restore()
                self.assertEqual(restored['id'],'yoru')
                self.assertEqual(Path(restored['path']),b/'wallpapers/2b.jpg')
                custom=b/'wallpapers/custom-123.jpg'
                shutil.copy(b/'wallpapers/yoru.jpg',custom)
                theme.apply('kafka',custom)
            with patch.object(theme,'BASE',a):
                restored=theme.restore()
                self.assertEqual(restored['id'],'kafka')
                self.assertEqual(Path(restored['path']).read_bytes(),custom.read_bytes())
                self.assertTrue(theme.public_jpeg(custom).startswith(b'\xff\xd8'))
