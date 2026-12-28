import sys
import unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"bin"))
try:
    import wifi
except ModuleNotFoundError as e:
    if e.name != 'gi': raise
    raise unittest.SkipTest('Use system Python with PyGObject for NetworkManager tests')


class TestNetworks(unittest.TestCase):
    def setUp(self):
        self.row=dict(dev="/dev1",ap="/ap1",name="A:B",ssid=list(b"A:B"),active=False,
                      saved=False,profile="",sec="WPA2",strength=70)

    def test_scan(self):
        info=dict(State=100,AvailableConnections=[])
        def props(path,iface):
            if path=="/dev1":
                return dict(AccessPoints=["/ap1","/ap2","/ap3","/ap4"],ActiveAccessPoint="/ap2")
            return dict(Ssid=b"A:B" if path!="/ap4" else b"",Strength=80 if path=="/ap1" else 10,
                        WpaFlags=0,RsnFlags=0 if path=="/ap3" else 256,Flags=0)
        with patch.object(wifi,"devices",return_value=[("/dev1",info)]), patch.object(wifi,"props",props):
            rows,_=wifi.networks()
            self.assertEqual([r["sec"] for r in rows],["WPA2","Open"])
            self.assertTrue(rows[0]["active"])
            self.assertEqual(rows[0]["name"],"A:B")

    def test_connect(self):
        calls=[]
        def method(path,iface,method,sig=None,args=()):
            if sig: wifi.V(sig,args)
            calls.append(method)
            if method=="AddAndActivateConnection2": return "/profile","/active",{}
            if method=="ActivateConnection": return ("/active",)
        with patch.object(wifi,"call",method), patch.object(wifi,"props",return_value={"State":2}), patch.object(wifi.time,"sleep"):
            self.assertEqual(wifi.join(self.row,"test credential"),"Connected.")
            self.assertEqual(calls,["AddAndActivateConnection2","Save"])
            calls.clear()
            wifi.join(dict(self.row,saved=True,profile="/saved"),"")
            self.assertEqual(calls,["ActivateConnection"])
            calls.clear()
            wifi.join(dict(self.row,sec="Enterprise"),"")
            self.assertFalse(calls)

    def test_changed_security(self):
        with patch.object(wifi,"networks",return_value=([self.row],"")), patch.object(wifi,"join") as join:
            wifi.main(dict(op="join",row=dict(self.row,sec="Open")))
            join.assert_not_called()
