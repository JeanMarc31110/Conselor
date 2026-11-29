"""Lecture live Qt/QML du client PMU.

Les cartes restent inconnues tant que les assets visibles ne sont pas décodés.
"""
from __future__ import annotations

import json
import queue
import threading
import time
import re
from pathlib import Path

import frida


HELPER = Path(__file__).parent / "temp" / "qt_qvariant_probe_bounded.dll"


_SCRIPT = r'''
const helper = Module.load(HELPER_PATH);
const probe = new NativeFunction(helper.findExportByName("pmu_qvariant_probe"), "int", ["pointer", "pointer", "pointer", "pointer", "pointer"]);
const textProbe = new NativeFunction(helper.findExportByName("pmu_qvariant_text"), "int", ["pointer", "pointer", "pointer", "uint64"]);
const core = Process.findModuleByName("Qt6Core.dll");
const activate = core.findExportByName("?activate@QMetaObject@@SAXPEAVQObject@@PEBU1@HPEAPEAX@Z");
const classNameFn = new NativeFunction(core.findExportByName("?className@QMetaObject@@QEBAPEBDXZ"), "pointer", ["pointer"]);
const parentFn = new NativeFunction(core.findExportByName("?parent@QObject@@QEBAPEAV1@XZ"), "pointer", ["pointer"]);
const state = new Map();
const avatarTables = new Map();
const pendingPlayers = new Map();
const lastAction = new Map();
const lastAsset = new Map();
let reading = false;
let failed = false;
function text(obj, prop) {
  const n=Memory.allocUtf8String(prop), out=Memory.alloc(512);
  if (textProbe(obj,n,out,512)!==0) return "";
  return out.readUtf8String() || "";
}
function raw(obj, prop) {
  const n=Memory.allocUtf8String(prop), a=Memory.alloc(8), b=Memory.alloc(8), t=Memory.alloc(4);
  if (probe(obj,n,a,b,t)!==0 || t.readS32()===0) return null;
  return {type_id:t.readS32(), a:a.readU64().toString(), b:b.readU64().toString()};
}
function windowTitle(obj) {
  let cur=obj;
  for(let i=0;i<32&&!cur.isNull();i++) {
    try { const value=text(cur,"title"); if(value) return value; } catch(e) {}
    try { cur=parentFn(cur); } catch(e) { break; }
  }
  return "";
}
function emit(table, kind, value) {
  if (!table) return;
  let item=state.get(table);
  if(!item) { item={table:table, players:{}, seats:{}, pots:[], chips:[], actions:[], buttons:[], unknown:{card_assets:[]}}; state.set(table,item); }
  value.kind=kind; value.table=table; value.timestamp=Date.now();
  if(kind==="player") item.players[value.object]=value;
  else if(kind==="seat") item.seats[value.object]=value;
  else if(kind==="pot") item.pots=[...item.pots.filter(pot=>pot.object!==value.object),value];
  else if(kind==="chips") { item.chips.push(value); if(item.chips.length>100) item.chips.splice(0,item.chips.length-100); }
  else if(kind==="action") { item.actions.push(value); if(item.actions.length>100) item.actions.splice(0,item.actions.length-100); }
  else if(kind==="button") { item.buttons=[...item.buttons.filter(button=>button.object!==value.object),value]; }
  else if(kind==="unknown") { item.unknown.card_assets.push(value); if(item.unknown.card_assets.length>100) item.unknown.card_assets.shift(); }
  send({type:"update", data:item});
}
Interceptor.attach(activate,{onEnter(args){
  if(reading || failed) return;
  reading=true;
  try {
  let cls="?"; try{cls=classNameFn(args[1]).readCString();}catch(e){}
  if(!["CAvatarElementData","CSeatData","CCompletePotData","CPotsData","CChipsData","CTablePSOBButtonData","QQuickText","QQuickItem"].includes(cls)) return;
  const obj=args[0], table=windowTitle(obj); if(!table && cls!=="CAvatarElementData") return;
  if(cls==="CAvatarElementData") {
    const value={object:obj.toString(),avatar:parseInt(obj.toString(),16).toString(),name:text(obj,"sPlayerNickname"),stack:text(obj,"sPlayerMoneyInBB"),action:text(obj,"sPlayerAction"),folded:raw(obj,"bIsFolded")?.a==="1",confidence:{name:"confirmed",stack:"confirmed",action:"confirmed",folded:"confirmed"}};
    const mapped=avatarTables.get(value.avatar);
    if(mapped) emit(mapped,"player",value); else pendingPlayers.set(value.avatar,value);
  } else if(cls==="CSeatData") {
    const seat={object:obj.toString(),seat:raw(obj,"iSeatIndex")?.a,hero:raw(obj,"bIsItMe")?.a==="1",avatar:raw(obj,"avatarElementData")?.a,confidence:{seat:"confirmed",hero:"confirmed",avatar:"confirmed"}};
    emit(table,"seat",seat);
    if(seat.avatar) { avatarTables.set(seat.avatar,table); const player=pendingPlayers.get(seat.avatar); if(player) { pendingPlayers.delete(seat.avatar); emit(table,"player",player); } }
  } else if(cls==="CCompletePotData") {
    emit(table,"pot",{source_class:cls,object:obj.toString(),amount:text(obj,"sAmountInBB"),complete_amount:text(obj,"sCompletePotAmount"),show_bb:text(obj,"bShowAmountInBB"),switch_bb:text(obj,"bSwitchBBDisplay"),confidence:{amount:"confirmed",complete_amount:"confirmed"}});
  } else if(cls==="CPotsData") {
    emit(table,"pot",{source_class:cls,object:obj.toString(),amount:text(obj,"sAmountInBB"),chips:text(obj,"sChipsAmount"),confidence:{amount:"confirmed",chips:"confirmed"}});
  } else if(cls==="CChipsData") {
    emit(table,"chips",{object:obj.toString(),amount:text(obj,"sAmountInBB"),animation:text(obj,"sAnimationAmountInBB"),confidence:{amount:"confirmed",animation:"confirmed"}});
  } else if(cls==="CTablePSOBButtonData") {
    const action=raw(obj,"iActionId"), amount=raw(obj,"iAmount"), visible=raw(obj,"bVisible");
    emit(table,"button",{object:obj.toString(),action_id:action?.a,amount_raw:amount?.a,visible:visible?.a==="1",text_id:text(obj,"sTextId"),amount_bb:text(obj,"sAmountInBB"),confidence:{action_id:"confirmed",amount_raw:"confirmed",visible:"confirmed",text_id:"confirmed",amount_bb:"confirmed"}});
  } else if(cls==="QQuickText" || cls==="QQuickItem") {
    const value=text(obj,"text");
    if(value && /^(Payer|Call|Check|Check\/Fold|Fold|Bet|Raise)$/.test(value)) { const k=table+"|"+obj.toString(); if(lastAction.get(k)!==value){lastAction.set(k,value); emit(table,"action",{object:obj.toString(),text:value,confidence:{text:"confirmed"}});} }
    const source=text(obj,"source");
    if(source && /card|Cards|Board|board/i.test(source)) { const k=table+"|"+obj.toString(); if(lastAsset.get(k)!==source){lastAsset.set(k,source); emit(table,"unknown",{object:obj.toString(),asset:source,reason:"asset non décodé",confidence:"unknown"});} }
  }
  } catch(error) { failed=true; throw error; }
  finally { reading=false; }
}});
send({type:"ready"});
'''


class QtLiveReader:
    def __init__(self, helper: Path = HELPER):
        self.helper = Path(helper)
        self._queue: queue.Queue[dict] = queue.Queue(maxsize=64)
        self._latest: dict[str, dict] = {}
        self._lock = threading.Lock()
        self._session = None
        self._script = None
        self.error = None
        self._closed = False

    def start(self) -> None:
        if self._session is not None:
            return
        device = frida.get_local_device()
        target = next((p for p in device.enumerate_processes() if p.name.lower() == "pokerclient.exe"), None)
        if target is None:
            raise RuntimeError("client PMU absent")
        self.error = None
        self._closed = False
        self._session = device.attach(target.pid)
        self._session.on("detached", self._on_detached)
        source = _SCRIPT.replace("HELPER_PATH", json.dumps(str(self.helper)))
        self._script = self._session.create_script(source)
        self._script.on("message", self._on_message)
        self._script.load()

    def _on_message(self, message, _data) -> None:
        if isinstance(message, dict) and message.get("type") == "error":
            self._on_detached(message.get("description", "probe error"))
            return
        payload = message.get("payload") if isinstance(message, dict) else None
        if not isinstance(payload, dict) or payload.get("type") != "update":
            return
        data = payload.get("data")
        if not isinstance(data, dict):
            return
        with self._lock:
            if self.error is not None or self._closed:
                return
            if not isinstance(data.get("table"), str) or not data["table"]:
                return
            self._latest[data["table"]] = data
        try:
            self._queue.put_nowait(data)
        except queue.Full:
            try:
                self._queue.get_nowait()
            except queue.Empty:
                pass
            try:
                self._queue.put_nowait(data)
            except queue.Full:
                pass

    def _on_detached(self, reason, *_args) -> None:
        with self._lock:
            self.error = str(reason)
            self._latest.clear()

    def poll(self) -> list[dict]:
        with self._lock:
            return json.loads(json.dumps(list(self._latest.values()), ensure_ascii=False))

    def reliable_tables(self, now_ms=None, max_age_ms=2000) -> list[dict]:
        """Conservative display view; expiry is not evidence of table closure.

        Titles without the observed table identifier are quarantined. No data
        from them is joined to another table by player name or matching stakes.
        """
        now_ms = time.time() * 1000 if now_ms is None else now_ms
        candidates = []
        identities = {}
        for table in self.poll():
            match = re.match(r"^.+?\s+(\d+)\s*\|", table.get("table", ""))
            if not match:
                continue
            identity = match.group(1)
            identities[identity] = identities.get(identity, 0) + 1
            def fresh(value):
                stamp = value.get("timestamp") if isinstance(value, dict) else None
                return isinstance(stamp, (int, float)) and 0 <= now_ms - stamp <= max_age_ms
            for key in ("players", "seats"):
                table[key] = {k: v for k, v in table.get(key, {}).items() if fresh(v)}
            for key in ("pots", "chips", "buttons"):
                table[key] = [v for v in table.get(key, []) if fresh(v)]
            # Raw UI labels do not establish a played action or its owner.
            table["actions"] = []
            table["table_id"] = identity
            table["validation"] = "partial"
            if any(table.get(key) for key in ("players", "seats", "pots", "chips", "buttons")):
                candidates.append(table)
        return [t for t in candidates if identities[t["table_id"]] == 1]

    def close(self) -> None:
        with self._lock:
            self._closed = True
        try:
            if self._script is not None:
                self._script.unload()
        finally:
            try:
                if self._session is not None:
                    self._session.detach()
            finally:
                self._script = None
                self._session = None
                with self._lock:
                    self._latest.clear()


if __name__ == "__main__":
    reader = QtLiveReader()
    reader.start()
    try:
        while True:
            for item in iter(reader._queue.get, None):
                print(json.dumps(item, ensure_ascii=False), flush=True)
    except KeyboardInterrupt:
        reader.close()
