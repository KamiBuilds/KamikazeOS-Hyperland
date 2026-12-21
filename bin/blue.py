"""Private BlueZ client for the open Bluetooth drawer. No global pairing agent."""
import json
import sys
import time

BLUE = 'org.bluez'
DEVICE = BLUE + '.Device1'
ADAPTER = BLUE + '.Adapter1'
AGENT = '/org/kamikaze/Pairing'
XML = '''<node><interface name="org.bluez.Agent1">
<method name="Release"/>
<method name="Cancel"/>
<method name="RequestPinCode"><arg type="o"/><arg direction="out" type="s"/></method>
<method name="DisplayPinCode"><arg type="o"/><arg type="s"/></method>
<method name="RequestPasskey"><arg type="o"/><arg direction="out" type="u"/></method>
<method name="DisplayPasskey"><arg type="o"/><arg type="u"/><arg type="q"/></method>
<method name="RequestConfirmation"><arg type="o"/><arg type="u"/></method>
<method name="RequestAuthorization"><arg type="o"/></method>
<method name="AuthorizeService"><arg type="o"/><arg type="s"/></method>
</interface></node>'''


def inventory(objects):
    adapters = sorted(p for p, obj in objects.items() if obj.get(ADAPTER, {}).get('Powered'))
    if not adapters:
        return None, []
    adapter = adapters[0]
    rows = []
    for path, obj in objects.items():
        d = obj.get(DEVICE, {})
        if d.get('Adapter') != adapter or d.get('Blocked') or not d.get('Address'):
            continue
        name = d.get('Alias') or d.get('Name') or d['Address']
        rows.append(dict(path=path, address=d['Address'], name=name, paired=bool(d.get('Paired')),
                         connected=bool(d.get('Connected')), icon=d.get('Icon',''),
                         battery=obj.get(BLUE+'.Battery1',{}).get('Percentage',-1)))
    rows.sort(key=lambda d: (not d['connected'], not d['paired'], d['name'].casefold(), d['address']))
    return adapter, rows


def permitted(row, action):
    return {'pair':not row['paired'] and not row['connected'],
            'connect':row['paired'] and not row['connected'],
            'disconnect':row['connected'], 'forget':row['paired']}.get(action,False)


class Drawer:
    def __init__(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        self.loop = GLib.MainLoop()
        self.rows = []
        self.adapter = self.pending = self.scanning = None
        self.busy = self.target = self.prompt = self.code = self.notice = ''
        self.last = None
        self.agent_ready = False
        info = Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0]
        self.bus.register_object(AGENT, info, self.agent, None, None)
        try:
            self.call('/org/bluez',BLUE+'.AgentManager1','RegisterAgent',
                      GLib.Variant('(os)', (AGENT,'KeyboardDisplay')))
            self.owner=self.bus.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus',
                'org.freedesktop.DBus','GetNameOwner',GLib.Variant('(s)',(BLUE,)),None,
                Gio.DBusCallFlags.NONE,3500,None).unpack()[0]
            self.agent_ready = True
        except GLib.Error:
            pass

    def call(self,path,interface,method,args=None):
        return self.bus.call_sync(BLUE,path,interface,method,args,None,Gio.DBusCallFlags.NONE,3500,None)

    def publish(self):
        state = dict(rows=self.rows, busy=self.busy, scanning=bool(self.scanning),
                     notice=self.notice, prompt=self.prompt, code=self.code, target=self.target)
        if state != self.last:
            print(json.dumps(state),flush=True)
            self.last=state

    def refresh(self):
        try:
            objects = self.call('/','org.freedesktop.DBus.ObjectManager','GetManagedObjects').unpack()[0]
            self.adapter,self.rows = inventory(objects)
            if not self.adapter:
                self.notice='Turn Bluetooth on to see devices.'
        except GLib.Error:
            self.rows=[]
            self.notice='Cannot reach BlueZ. Check the Bluetooth service.'
        if self.scanning and time.monotonic() >= self.deadline:
            self.stop()
        self.publish()
        return True

    def stop(self):
        if self.scanning:
            try:self.call(self.scanning,ADAPTER,'StopDiscovery')
            except GLib.Error:pass
            self.scanning=None

    def clear_prompt(self):
        if self.pending:
            self.pending.return_dbus_error(BLUE+'.Error.Rejected','Cancelled')
        self.pending=None
        self.prompt=self.code=''

    def agent(self,bus,sender,path,iface,method,params,reply):
        if not self.agent_ready or sender!=self.owner:
            reply.return_dbus_error(BLUE+'.Error.Rejected','Unexpected caller')
            return
        args=params.unpack()
        if method in ('Cancel','Release'):
            self.clear_prompt()
            reply.return_value(None)
        elif self.busy!='pair' or args[0]!=self.target or self.pending:
            reply.return_dbus_error(BLUE+'.Error.Rejected','Unexpected device')
        elif method in ('DisplayPasskey','DisplayPinCode'):
            self.prompt='display'
            self.code=str(args[1]).zfill(6) if method=='DisplayPasskey' else args[1]
            reply.return_value(None)
        else:
            self.prompt={'RequestPasskey':'key','RequestPinCode':'pin'}.get(method,'confirm')
            self.code=str(args[1]).zfill(6) if method=='RequestConfirmation' else ''
            self.pending=reply
        self.publish()

    def answer(self,value):
        if not self.pending:return
        if self.prompt=='key':
            if not value.isascii() or not value.isdigit() or len(value)>6:return
            result=GLib.Variant('(u)',(int(value),))
        elif self.prompt=='pin':
            if not value.isascii() or not 1<=len(value)<=16:return
            result=GLib.Variant('(s)',(value,))
        elif value=='yes':result=None
        else:return
        self.pending.return_value(result)
        self.pending=None
        self.clear_prompt()

    def invoke(self,action,path):
        self.busy,self.target=action,path
        self.notice=''
        obj,iface,method,args=path,DEVICE,action.capitalize(),None
        if action=='forget':
            obj,iface,method,args=self.adapter,ADAPTER,'RemoveDevice',GLib.Variant('(o)',(path,))
        self.bus.call(BLUE,obj,iface,method,args,None,Gio.DBusCallFlags.NONE,
                      90000 if action=='pair' else 30000,None,self.finished)

    def finished(self,bus,result):
        action,path=self.busy,self.target
        self.clear_prompt()
        self.busy=self.target=''
        try:
            bus.call_finish(result)
            if action=='pair':
                self.refresh()
                row=next((x for x in self.rows if x['path']==path),None)
                if row and row['paired'] and not row['connected']:
                    self.invoke('connect',path)
        except GLib.Error as err:
            reason=(Gio.DBusError.get_remote_error(err) or 'Timeout').split('.')[-1]
            self.notice=action.title()+' · '+reason+' · Check the device and retry.'
        self.refresh()

    def handle(self,cmd):
        op=cmd.get('op')
        if op=='answer':
            self.answer(cmd.get('value',''))
        elif op=='cancel' and self.busy=='pair':
            self.clear_prompt()
            self.call(self.target,DEVICE,'CancelPairing')
        elif self.busy:return
        elif op=='stop':self.stop()
        elif op=='scan' and self.adapter and not self.scanning:
            self.notice=''
            self.call(self.adapter,ADAPTER,'StartDiscovery')
            self.scanning=self.adapter
            self.deadline=time.monotonic()+15
        else:
            self.refresh()
            row=next((d for d in self.rows if d['path']==cmd.get('path') and d['address']==cmd.get('address')),None)
            if not row or not permitted(row,op):
                self.notice='Device changed. Select it again.'
            elif op=='pair' and not self.agent_ready:
                self.notice='Pairing agent unavailable. Reopen Devices.'
            else:
                self.stop()
                self.invoke(op,row['path'])
        self.publish()

    def input(self,fd,condition):
        line=sys.stdin.readline()
        if not line:
            self.loop.quit()
            return False
        try:self.handle(json.loads(line))
        except (ValueError,GLib.Error):
            self.notice='Bluetooth request failed. Check your adapter.'
            self.publish()
        return True

    def run(self):
        self.refresh()
        GLib.io_add_watch(sys.stdin,GLib.IO_IN|GLib.IO_HUP,self.input)
        GLib.timeout_add(1000,self.refresh)
        self.loop.run()
        self.stop()


if __name__=='__main__':
    from gi.repository import GLib,Gio
    Drawer().run()
