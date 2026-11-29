"""Bounded read-only snapshots on Qt's GUI thread before event dispatch.

Never stores QObject pointers beyond the callback that owns them.
"""
import json
import os
import sys
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
import frida
from qt_native_history import MODEL_SOURCE, EVENT_SOURCE

ROOT = Path(__file__).resolve().parent
SOURCE = r'''
const core=Process.getModuleByName("Qt6Core.dll"), h=Module.load(HELPER_PATH);
const fn=(name,ret,args)=>new NativeFunction(core.getExportByName(name),ret,args);
const instance=fn("?instance@QCoreApplication@@SAPEAV1@XZ","pointer",[]);
const thread=fn("?thread@QObject@@QEBAPEAVQThread@@XZ","pointer",["pointer"]);
const currentThread=fn("?currentThread@QThread@@SAPEAV1@XZ","pointer",[]);
const parent=fn("?parent@QObject@@QEBAPEAV1@XZ","pointer",["pointer"]);
const children=fn("?children@QObject@@QEBAAEBV?$QList@PEAVQObject@@@@XZ","pointer",["pointer"]);
const inheritsFn=fn("?inherits@QObject@@QEBA_NPEBD@Z","bool",["pointer","pointer"]);
const textProbe=new NativeFunction(h.getExportByName("pmu_qvariant_text"),"int",["pointer","pointer","pointer","uint64"]);
const probe=new NativeFunction(h.getExportByName("pmu_qvariant_probe"),"int",["pointer","pointer","pointer","pointer","pointer"]);
const names=new Map();
function name(s){if(!names.has(s))names.set(s,Memory.allocUtf8String(s));return names.get(s);}
const TEXT_BUF=Memory.alloc(1024),ZERO1K=new ArrayBuffer(1024),PA=Memory.alloc(8),PB=Memory.alloc(8),PT=Memory.alloc(4),TN_BUF=Memory.alloc(64),ZERO64=new ArrayBuffer(64),PX=Memory.alloc(8),PY=Memory.alloc(8),VIS_BUF=Memory.alloc(8192),WIN_BUF=Memory.alloc(512);TEXT_BUF.writeByteArray(ZERO1K);TN_BUF.writeByteArray(ZERO64);
function text(o,p){const out=TEXT_BUF;try{if(textProbe(o,name(p),out,1024)!==0)throw Error("property read failed");return out.readUtf8String();}finally{out.writeByteArray(ZERO1K);}}
function pointer(o,p){const a=PA,b=PB,t=PT;a.writePointer(NULL);b.writePointer(NULL);t.writeS32(0);if(probe(o,name(p),a,b,t)!==0||t.readS32()===0)return null;const value=a.readPointer();return value.isNull()?null:value;}
function is(o,c){return inheritsFn(o,name(c));}
function list(o){const q=children(o),n=q.add(16).readS64().toNumber(),data=q.add(8).readPointer();if(n<0||n>10000)throw Error("invalid QObject children length");const out=[];for(let i=0;i<n;i++)out.push(data.add(i*Process.pointerSize).readPointer());return out;}
const quick=Process.getModuleByName("Qt6Quick.dll");
const vh=Module.load(VISUAL_HELPER_PATH);
const visualChildren=new NativeFunction(vh.getExportByName("pmu_visual_children"),"int",["pointer","pointer","int"]);
const allWindows=new NativeFunction(vh.getExportByName("pmu_all_windows"),"int",["pointer","int"]);
const pointProperty=new NativeFunction(vh.getExportByName("pmu_qpoint_property"),"int",["pointer","pointer","pointer","pointer"]);
const typeProperty=new NativeFunction(vh.getExportByName("pmu_qproperty_type_name"),"int",["pointer","pointer","pointer","int"]);
function typename(o,p){const out=TN_BUF;try{return typeProperty(o,name(p),out,64)===0?out.readCString():null;}finally{out.writeByteArray(ZERO64);}}
function point(o,p){const x=PX,y=PY;return pointProperty(o,name(p),x,y)===0?{x:x.readDouble(),y:y.readDouble()}:null;}
function visualList(o){const out=VIS_BUF,n=visualChildren(o,out,1024);if(n<0)throw Error("visual children incomplete: "+n);const values=[];for(let i=0;i<n;i++)values.push(out.add(i*Process.pointerSize).readPointer());return values;}
function windowList(){const out=WIN_BUF,n=allWindows(out,64);if(n<0)throw Error("window list incomplete: "+n);const values=[];for(let i=0;i<n;i++)values.push(out.add(i*Process.pointerSize).readPointer());return values;}
const contentItem=new NativeFunction(quick.getExportByName("?contentItem@QQuickWindow@@QEBAPEAVQQuickItem@@XZ"),"pointer",["pointer"]);
const parentItem=new NativeFunction(quick.getExportByName("?parentItem@QQuickItem@@QEBAPEAV1@XZ"),"pointer",["pointer"]);
function visual(o){const chain=[];let p=o;for(let i=0;i<32&&!p.isNull();i++){const seat=pointer(p,"seatData");chain.push({object:p.toString(),name:text(p,"objectName"),visible:text(p,"visible"),seat:seat?{seat:text(seat,"iSeatIndex"),hero:text(seat,"bIsItMe"),replayer:text(seat,"bHHReplayerFlag"),avatar:pointer(seat,"avatarElementData")?.toString()}:null});p=parentItem(p);}return chain;}
function shown(o){let p=o;for(let i=0;i<32&&!p.isNull();i++){if(text(p,"visible")!=="true")return false;p=parentItem(p);}return true;}
function number(o,p){try{const value=Number(text(o,p));return Number.isFinite(value)?value:null;}catch(e){return null;}}
function itemRect(o){const chain=[];let p=o;for(let i=0;i<32&&!p.isNull();i++){const x=number(p,"x"),y=number(p,"y"),scale=number(p,"scale"),rotation=number(p,"rotation");if(x===null||y===null||scale===null||rotation===null||rotation!==0)return null;chain.push({x,y,scale});p=parentItem(p);}if(!p.isNull())return null;chain.reverse();let x=0,y=0,s=1;for(const item of chain){x+=item.x*s;y+=item.y*s;s*=item.scale;}let width=number(o,"width"),height=number(o,"height");if(width===null||width<=0)width=number(o,"implicitWidth");if(height===null||height<=0)height=number(o,"implicitHeight");return width===null||height===null?null:{x,y,width:width*s,height:height*s};}
function descendantOf(o,ancestor){let p=o;for(let i=0;i<32&&!p.isNull();i++){if(p.equals(ancestor))return true;p=parentItem(p);}return false;}
function snapshot(root,title){const uiThread=currentThread(),started=Date.now(),stack=[contentItem(root)],seen=new Set(),models=new Set(),records=[],textNodes=[];let complete=true;while(stack.length){if(seen.size>=5000||Date.now()-started>100){complete=false;break;}const o=stack.pop();if(o.isNull())continue;const oid=o.toString();if(seen.has(oid))continue;seen.add(oid);if(!thread(o).equals(uiThread)){complete=false;continue;}
  for(const c of visualList(o))stack.push(c);
  const r={object:oid};
  for(const [prop,cls] of [["seatData","CSeatData"],["completePotData","CCompletePotData"]]){const data=pointer(o,prop);if(!data||models.has(data.toString()))continue;models.add(data.toString());if(!is(data,cls))throw Error("unexpected property type: "+prop);const fields=cls==="CSeatData"?["iSeatIndex","bIsItMe","bHHReplayerFlag","iLayoutMaxPlayers"]:["sAmountInBB","sCompletePotAmount","bShowAmountInBB","bSwitchBBDisplay"];const values={};for(const f of fields)values[f]=text(data,f);const avatar=cls==="CSeatData"?pointer(data,"avatarElementData"):null;records.push({object:data.toString(),type:cls,values,avatar:avatar?.toString(),position:cls==="CSeatData"?point(data,"posCoordinates"):null,position_type:cls==="CSeatData"?typename(data,"posCoordinates"):null});if(avatar){const v={};for(const f of ["sPlayerNickname","sPlayerMoneyInBB","sPlayerAction","bIsFolded","bIsSitOut"])v[f]=text(avatar,f);records.push({object:avatar.toString(),type:"CAvatarElementData",values:v});}}
  const actionData=pointer(o,"actionButtonData");if(actionData){const values={};for(const f of ["iActionId","sTextId","sAmountInBB","sActionAmountTxt","bShowAmountInBB","bSwitchBBDisplay","bEnabled","bVisible"])values[f]=text(actionData,f);records.push({object:actionData.toString(),type:"actionButtonData",values,rect:itemRect(o),visible:text(o,"visible"),shown:shown(o),enabled:text(o,"enabled")});}
  const psobData=pointer(o,"psobButtonData");if(psobData){const values={};for(const f of ["iActionId","sTextId","sAmountInBB","sAmountTxt","bShowAmountInBB","bSwitchBBDisplay","bVisible"])values[f]=text(psobData,f);records.push({object:psobData.toString(),type:"psobButtonData",values,rect:itemRect(o),shown:shown(o)});}
  const objectName=text(o,"objectName"),chipsSeat=/^chipsElementLoader([1-9]|10)$/.exec(objectName);
  if(objectName==="tableLayout"){records.push({...r,type:"scene_size",width:number(o,"width"),height:number(o,"height")});}
  if(chipsSeat){const data=pointer(o,"chipsData");if(data){const values={};for(const f of ["bActive","sAmountInBB","sChipsAmount","bShowAmountInBB","bSwitchBBDisplay"])values[f]=text(data,f);records.push({object:data.toString(),type:"seat_chips",seat:chipsSeat[1],values});}}
  if(objectName==="dealerChipArea"){const data=pointer(o,"dealerChipData");if(data){records.push({object:data.toString(),type:"dealer_chip",values:{active:text(data,"bActive"),seat_index:text(data,"iSeatIndex")},shown:shown(o),position:point(data,"posCoordinates"),position_type:typename(data,"posCoordinates")});}}
  if(is(o,"QQuickListView")){const chain=visual(o);if(chain.some(node=>node.name==="commonCardsArea"))records.push({...r,type:"board_view",count:text(o,"count"),shown:shown(o),chain});
    if(typename(o,"model")==="QObject*"){const view=pointer(o,"model");let p=o;for(let i=0;i<32&&!p.isNull();i++){const seat=pointer(p,"seatData");if(seat){const cards=pointer(seat,"cardsElementData"),model=cards?pointer(cards,"cardsModel"):null;if(view&&model&&view.equals(model)){records.push({...r,type:"seat_cards_view",seat:text(seat,"iSeatIndex"),count:text(o,"count"),shown:shown(o)});break;}}p=parentItem(p);}}
  }
  if(is(o,"QQuickText")){const label=text(o,"text");if(label)textNodes.push({object:o,label});if(/^ID:\s*\d+/.test(label)){records.push({...r,type:"header",label,chain:visual(o)});} }
  if(is(o,"QQuickImageBase")){const asset=text(o,"source");if(/^qrc:\/Images\/4c_/.test(asset))records.push({...r,type:"card",asset,chain:visual(o)});}
}
const heroSeats=records.filter(r=>r.type==="CSeatData"&&r.values?.bIsItMe==="true").map(r=>({seat:r.values.iSeatIndex,avatar:r.avatar}));
for(const node of textNodes){if(node.label!=="Itemisaest")continue;const chain=visual(node.object);const seatEntry=chain.find(x=>x.seat?.hero==="true");if(!seatEntry)continue;const hero=heroSeats.find(x=>x.seat===seatEntry.seat.seat&&x.avatar===seatEntry.seat.avatar);if(!hero)continue;const seatObject=ptr(seatEntry.object);for(const related of textNodes){if(!descendantOf(related.object,seatObject)||!shown(related.object))continue;const rect=itemRect(related.object);if(rect)records.push({type:"hero_text_bounds",object:related.object.toString(),label:related.label,seat:hero.seat,rect});}}
const tournamentLabel=/(?:\bantes?\b|\blevel\b|\bniveau\b|players?\s+remaining|joueurs?\s+restants?|places?\s+paid|places?\s+pay(?:e|é)es?|prize\s+pool|dotation|\bbounty\b|\bprime\b|\btournament\b|\btournoi\b)/i;
const viewportWidth=number(root,"width"),viewportHeight=number(root,"height");
let tournamentTextCount=0;
for(const node of textNodes){if(tournamentTextCount>=80)break;if(node.label.length>160||!tournamentLabel.test(node.label)||!shown(node.object))continue;const chain=visual(node.object);const owner=chain.find(x=>x.seat);if(owner&&owner.seat.hero==="true")continue;const rect=itemRect(node.object);if(!rect||rect.width<=0||rect.height<=0)continue;if(viewportWidth!==null&&viewportHeight!==null&&(rect.x+rect.width<=0||rect.y+rect.height<=0||rect.x>=viewportWidth||rect.y>=viewportHeight))continue;records.push({type:"table_text",object:node.object.toString(),label:node.label,shown:true,rect});tournamentTextCount++;}
return {type:"snapshot",complete,table:title,root:root.toString(),window_size:{width:number(root,"width"),height:number(root,"height")},timestamp:started,duration_ms:Date.now()-started,nodes:seen.size,records};}
let busy=false,failed=false,lastAttempt=0;const lastTable=new Map();
Interceptor.attach(core.getExportByName("?notifyInternal2@QCoreApplication@@CA_NPEAVQObject@@PEAVQEvent@@@Z"),{onEnter(args){if(busy||failed||Date.now()-lastAttempt<100)return;const app=instance();if(app.isNull()||!thread(app).equals(currentThread()))return;busy=true;try{lastAttempt=Date.now();const openWindows=[];for(const listed of windowList()){if(listed.isNull()||!is(listed,"QQuickWindow"))continue;let listedTitle="";try{listedTitle=text(listed,"title");}catch(e){continue;}if(listedTitle.startsWith("Replayer"))continue;if(!/^.+?\s+\d+\s*\|/.test(listedTitle)||text(listed,"visible")!=="true")continue;openWindows.push({root:listed.toString(),table:listedTitle});}for(const root of windowList()){if(root.isNull()||!is(root,"QQuickWindow"))continue;const title=text(root,"title");if(!/^.+?\s+\d+\s*\|/.test(title)||text(root,"visible")!=="true")continue;if(Date.now()-(lastTable.get(root.toString())||0)<500)continue;lastTable.set(root.toString(),Date.now());send(snapshot(root,title));}send({type:"windows",open:openWindows});}catch(e){failed=true;send({type:"failure",error:String(e)});}finally{busy=false;}}});
send({type:"ready",pid:Process.id});
'''

# History roles/ownership were read from real Qt models and the client's QML.
SOURCE = SOURCE.replace('function snapshot(root,title)', MODEL_SOURCE+'\nfunction snapshot(root,title)')
SOURCE = SOURCE.replace('if(avatar){const v={};',
    'if(avatar&&text(data,"iSeatIndex")!=="0"){const history=seatHistory(avatar,text(data,"iSeatIndex"),root,title);if(history)records.push(history);}\nif(avatar){const v={};')
SOURCE += EVENT_SOURCE
SOURCE = SOURCE.replace('send(snapshot(root,title));', 'const scene=snapshot(root,title);send(scene);observeHistorySnapshot(root,scene);')


# Scheduling hint only: this never creates an action or marks history confirmed.
# All QObject access remains inside the GUI callback; only strings/booleans survive.
HERO_PRIORITY_SOURCE = r'''
function heroResponseVisible(root,deadline){
  const stack=[contentItem(root)],seen=new Set();
  while(stack.length&&seen.size<1000&&Date.now()<deadline){
    const o=stack.pop();if(o.isNull()||seen.has(o.toString()))continue;
    seen.add(o.toString());if(!thread(o).equals(currentThread()))continue;
    const data=pointer(o,"actionButtonData");
    if(data&&["3","4"].includes(text(data,"iActionId"))&&
       text(data,"bVisible")==="true"&&text(data,"bEnabled")==="true"&&
       text(o,"enabled")==="true"&&shown(o))return true;
    for(const child of visualList(o))stack.push(child);
  }
  return false;
}
function heroPriorityRoots(roots,lastTable,now){
  const started=Date.now(),deadline=started+30,priority=new Set();
  for(const root of roots){
    if(Date.now()>=deadline)break;
    if(root.isNull()||!is(root,"QQuickWindow"))continue;
    const title=text(root,"title");
    if(!/^.+?\s+\d+\s*\|/.test(title)||title.startsWith("Replayer")||text(root,"visible")!=="true")continue;
    if(heroResponseVisible(root,Math.min(deadline,Date.now()+10)))priority.add(root.toString());
  }
  roots.sort((a,b)=>{
    const ageA=now-(lastTable.get(a.toString())||0),ageB=now-(lastTable.get(b.toString())||0);
    // Preserve a bounded turn for background tables even under constant action.
    const overdueA=ageA>=2000,overdueB=ageB>=2000;
    if(overdueA!==overdueB)return overdueA?-1:1;
    if(overdueA)return ageB-ageA;
    const readyA=priority.has(a.toString()),readyB=priority.has(b.toString());
    return readyA!==readyB?(readyA?-1:1):ageB-ageA;
  });
  return {roots,priority,started,duration_ms:Date.now()-started};
}
'''


def build_source(env=os.environ):
    """Build the Frida source with optional, bounded snapshot controls."""
    source = SOURCE
    options_enabled = False
    budget = 100
    raw_budget = env.get("POKERLIVE_SNAPSHOT_BUDGET_MS")
    if raw_budget is not None:
        try:
            if isinstance(raw_budget, bool) or not isinstance(raw_budget, (int, str)):
                raise ValueError
            if isinstance(raw_budget, str) and not raw_budget.strip().isdecimal():
                raise ValueError
            budget = int(raw_budget)
            if not 100 <= budget <= 300:
                raise ValueError
            options_enabled = True
        except (TypeError, ValueError):
            warnings.warn(
                "POKERLIVE_SNAPSHOT_BUDGET_MS must be an integer from 100 to 300; using 100",
                UserWarning,
                stacklevel=2,
            )
            budget = 100
        source = source.replace(
            "Date.now()-started>100", f"Date.now()-started>{budget}", 1
        )

    if env.get("POKERLIVE_SNAPSHOT_ONE_TABLE_PER_TICK") == "1":
        options_enabled = True
        source = source.replace(
            "for(const root of windowList()){",
            "const roots=windowList();roots.sort((a,b)=>(lastTable.get(a.toString())||0)-(lastTable.get(b.toString())||0));for(const root of roots){",
            1,
        )
        source = source.replace(
            "const scene=snapshot(root,title);send(scene);observeHistorySnapshot(root,scene);",
            "const scene=snapshot(root,title);send(scene);observeHistorySnapshot(root,scene);break;",
            1,
        )

    if env.get("POKERLIVE_SKIP_REPLAYER_WINDOWS") == "1":
        options_enabled = True
        source = source.replace(
            'const title=text(root,"title");if(!/^.+?\\s+\\d+\\s*\\|/.test(title)',
            'const title=text(root,"title");if(title.startsWith("Replayer"))continue;if(!/^.+?\\s+\\d+\\s*\\|/.test(title)',
            1,
        )
    if env.get("POKERLIVE_SNAPSHOT_HERO_PRIORITY") == "1":
        options_enabled = True
        source = source.replace("let busy=false,failed=false,lastAttempt=0;", HERO_PRIORITY_SOURCE + "\nlet busy=false,failed=false,lastAttempt=0;", 1)
        round_robin = "const roots=windowList();roots.sort((a,b)=>(lastTable.get(a.toString())||0)-(lastTable.get(b.toString())||0));for(const root of roots){"
        prioritized = "const ranked=heroPriorityRoots(windowList(),lastTable,Date.now());for(const root of ranked.roots){"
        if round_robin in source:
            source = source.replace(round_robin, prioritized, 1)
        else:
            source = source.replace("for(const root of windowList()){", prioritized, 1)
        source = source.replace('if(Date.now()-(lastTable.get(root.toString())||0)<500)continue;',
                                'if(Date.now()-(lastTable.get(root.toString())||0)<(ranked.priority.has(root.toString())?300:1000))continue;', 1)
        source = source.replace('const scene=snapshot(root,title);send(scene);',
                                'const scene=snapshot(root,title);scene.scheduling_hint={hero_response_before_snapshot:ranked.priority.has(root.toString()),scan_started_ms:ranked.started,scan_duration_ms:ranked.duration_ms};send(scene);', 1)
    if options_enabled:
        source = source.replace(
            "const heroSeats=records.filter(",
            f"if(seen.size>=5000||Date.now()-started>={budget})complete=false;const heroSeats=records.filter(",
            1,
        )
    return source


if __name__ == "__main__":
    device = frida.get_local_device()
    target = next(p for p in device.enumerate_processes() if p.name.lower() == "pokerclient.exe")
    events = []
    session = device.attach(target.pid)
    source = build_source().replace("VISUAL_HELPER_PATH", json.dumps(str(ROOT / "temp/qt_visual_children_points3.dll")))
    source = source.replace("HELPER_PATH", json.dumps(str(ROOT / "temp/qt_qvariant_probe_bounded.dll")))
    script = session.create_script(source)
    script.on("message", lambda message, data: events.append({"received_utc": datetime.now(timezone.utc).isoformat(), "message": message}))
    try:
        script.load()
        seconds = min(max(int(sys.argv[1]), 1), 120) if len(sys.argv) > 1 else 30
        for _ in range(seconds * 2):
            if any(e["message"].get("type") == "error" or e["message"].get("payload", {}).get("type") == "failure" for e in events):
                break
            time.sleep(0.5)
    finally:
        session.detach()
        report = {"pid": target.pid, "alive_after": any(p.pid == target.pid for p in device.enumerate_processes()), "events": events}
        path = ROOT / "logs" / ("tree-snapshot-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".json")
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(path)
        print(json.dumps({"alive_after": report["alive_after"], "events": len(events), "types": sorted({e["message"].get("payload", {}).get("type", "error") for e in events})}))
