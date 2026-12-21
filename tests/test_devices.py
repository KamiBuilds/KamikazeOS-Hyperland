from pathlib import Path
from unittest.mock import patch,Mock
import unittest,sys,tempfile,shutil,os,subprocess,importlib.util

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
import blue
spec=importlib.util.spec_from_file_location('files',ROOT/'bin/find-files.py')
files=importlib.util.module_from_spec(spec)
spec.loader.exec_module(files)

class Devices(unittest.TestCase):
    def setUp(self):
        self.objects={'a':{blue.ADAPTER:{'Powered':True}},
            'p':{blue.DEVICE:dict(Adapter='a',Address='01',Name='Pad',Paired=True)},
            'h':{blue.DEVICE:dict(Adapter='a',Address='02',Name='Headset',Connected=True,Paired=True),'org.bluez.Battery1':{'Percentage':86}},
            'n':{blue.DEVICE:dict(Adapter='a',Address='03',Alias='Nearby')},
            'b':{blue.DEVICE:dict(Adapter='a',Address='04',Blocked=True)}}
        self.drawer=object.__new__(blue.Drawer)
        d=self.drawer
        d.adapter,d.rows=blue.inventory(self.objects)
        d.agent_ready=True
        d.scanning=d.pending=None
        d.busy=d.code=d.prompt=d.target=''
        d.owner='bluez'
        d.call=Mock()
        d.refresh=Mock()
        d.publish=Mock()
        d.invoke=Mock()

    def test_inventory(self):
        rows=self.drawer.rows
        self.assertEqual([x['name'] for x in rows],['Headset','Pad','Nearby'])
        self.assertEqual(rows[0]['battery'],86)
        self.assertTrue(blue.permitted(rows[0],'disconnect'))
        self.assertTrue(blue.permitted(rows[1],'connect'))
        self.assertTrue(blue.permitted(rows[2],'pair'))
        self.assertFalse(blue.permitted(rows[2],'forget'))
        self.objects['a'][blue.ADAPTER]['Powered']=False
        self.assertEqual(blue.inventory(self.objects),(None,[]))

    def test_scan_connect(self):
        d=self.drawer
        d.handle({'op':'scan'})
        d.call.assert_called_once_with('a',blue.ADAPTER,'StartDiscovery')
        d.handle(dict(op='connect',path='p',address='99'))
        d.invoke.assert_not_called()
        d.handle(dict(op='connect',path='p',address='01'))
        d.call.assert_called_with('a',blue.ADAPTER,'StopDiscovery')
        d.invoke.assert_called_once_with('connect','p')

    def test_agent(self):
        d=self.drawer
        d.busy='pair'
        d.target='n'
        params,reply=Mock(),Mock()
        params.unpack.return_value=('n',43)
        d.agent(None,'other',None,None,'RequestConfirmation',params,reply)
        reply.return_dbus_error.assert_called_once()
        d.agent(None,'bluez',None,None,'RequestConfirmation',params,reply)
        self.assertEqual(d.code,'000043')
        reply.return_value.assert_not_called()
        d.answer('yes')
        reply.return_value.assert_called_once_with(None)

    def test_dolphin(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(files.target(tmp),['dolphin',tmp])
            file=Path(tmp)/'my lab.pkt'
            self.assertEqual(files.target(file),['dolphin','--select',str(file)])
            self.assertEqual(files.target(file,True),[str(ROOT/'bin/packettracer'),str(file)])

    def test_lab_launcher(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/'bin').mkdir()
            script=folder/'bin/packettracer'
            shutil.copy(ROOT/'bin/packettracer',script)
            fake=folder/'Cisco Packet Tracer'
            fake.write_text('#!/bin/sh\necho "$1"\n')
            fake.chmod(0o700)
            (folder/'packettracer.path').write_text(str(fake))
            self.assertEqual(subprocess.check_output([script,'--check'],text=True).strip(),str(fake))
            self.assertEqual(subprocess.check_output([script,'example lab.pkt'],text=True).strip(),'example lab.pkt')
