import os,pathlib,sys,socket,unittest
from unittest.mock import patch,Mock
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'bin'))
import gallery
class Proxy(unittest.TestCase):
 @patch.dict(os.environ,{'https_proxy':'http://proxy.example:8080'})
 @patch.object(socket,'getaddrinfo',side_effect=socket.gaierror())
 def test_allowlist(self,resolve):
    with patch.object(gallery.subprocess,'run') as command:
        for host in ['images.wallpapersden.com.evil.example','127.0.0.1','localhost','test@images.wallpapersden.com','images.wallpapersden.com:8080']:
            self.assertRaises(ValueError,gallery.download,'https://'+host+'/pic.jpg')
        command.assert_not_called()
 @patch.dict(os.environ,{'https_proxy':'http://proxy.example:8080'})
 @patch.object(socket,'getaddrinfo',side_effect=socket.gaierror())
 def test_reject_redirect_or_page(self,resolve):
    for reply in [b'302 image/jpeg',b'200 text/html']:
        with patch.object(gallery.subprocess,'run',return_value=Mock(stdout=reply)):
            self.assertRaises(ValueError,gallery.download,'https://images.wallpapersden.com/test.jpg')
 @patch.dict(os.environ,{'https_proxy':'http://proxy.example:8080'})
 @patch.object(socket,'getaddrinfo',side_effect=socket.gaierror())
 def test_proxy_image(self,resolve):
    def send(args,**kw):
        pathlib.Path(args[args.index('--output')+1]).write_bytes(b'test')
        self.assertNotIn('-L',args)
        return Mock(stdout=b'200 image/jpeg')
    with patch.object(gallery.subprocess,'run',side_effect=send):
        self.assertEqual(gallery.download('https://images.wallpapersden.com/test.jpg'),b'test')
