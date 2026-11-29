"""Native Qt history models and ordered insertions, evidenced on Qt 6.9.3.

Only read-only public meta-call dispatch is used. No guessed vtable slots,
XML, files from the poker client, or action-button inputs.
"""
MODEL_SOURCE = r'''
const historyMeta=core.getExportByName("?staticMetaObject@QAbstractItemModel@@2UQMetaObject@@B");
const historyMethodIndex=fn("?indexOfMethod@QMetaObject@@QEBAHPEBD@Z","int",["pointer","pointer"]);
const historyMetaCall=fn("?metacall@QMetaObject@@SAHPEAVQObject@@W4Call@1@HPEAPEAX@Z","int",["pointer","int","int","pointer"]);
const historyVNew=fn("??0QVariant@@QEAA@XZ","void",["pointer"]),historyVDestroy=fn("??1QVariant@@QEAA@XZ","void",["pointer"]);
const historyVType=fn("?typeName@QVariant@@QEBAPEBDXZ","pointer",["pointer"]),historyVData=fn("?constData@QVariant@@QEBAPEBXXZ","pointer",["pointer"]);
const historyVString=fn("?toString@QVariant@@QEBA?AVQString@@XZ","void",["pointer","pointer"]);
const historyUtf8=fn("?toUtf8@QString@@QEGBA?AVQByteArray@@XZ","void",["pointer","pointer"]);
const historySDestroy=fn("??1QString@@QEAA@XZ","void",["pointer"]),historyBDestroy=fn("??1QByteArray@@QEAA@XZ","void",["pointer"]);
const historyRowMethod=historyMethodIndex(historyMeta,name("rowCount()"));
const historyIndexMethod=historyMethodIndex(historyMeta,name("index(int,int)"));
const historyDataMethod=historyMethodIndex(historyMeta,name("data(QModelIndex,int)"));
if([historyRowMethod,historyIndexMethod,historyDataMethod].some(i=>i<0))throw Error("Qt history read methods absent");
function historyCall(model,method,values){const args=Memory.alloc(values.length*8);values.forEach((v,i)=>args.add(i*8).writePointer(v));historyMetaCall(model,0,method,args);}
function historyRows(model){
 if(!is(model,"QAbstractItemModel")||!thread(model).equals(currentThread()))throw Error("History model ownership/thread mismatch");
 const n=Memory.alloc(4);n.writeS32(-1);historyCall(model,historyRowMethod,[n]);const count=n.readS32();
 if(count<0||count>100)throw Error("History row bound exceeded");const rows=[];
 for(let row=0;row<count;row++){
  const idx=Memory.alloc(64),r=Memory.alloc(4),c=Memory.alloc(4);r.writeS32(row);c.writeS32(0);historyCall(model,historyIndexMethod,[idx,r,c]);
  if(idx.readS32()!==row||idx.add(4).readS32()!==0||!idx.add(16).readPointer().equals(model))throw Error("History index ABI/ownership mismatch");
  const v=Memory.alloc(32),role=Memory.alloc(4);role.writeS32(257);historyVNew(v);
  try{historyCall(model,historyDataMethod,[v,idx,role]);const t=historyVType(v),type=t.isNull()?null:t.readCString();
   if(type==="CHudActionHistoryItemData*"){
    const data=historyVData(v),item=data.isNull()?ptr(0):data.readPointer();if(item.isNull()||!is(item,"CHudActionHistoryItemData"))throw Error("Unexpected history item");
    const round=pointer(item,"pRoundActionsModel");if(!round)throw Error("Round history absent");
    rows.push({index:row,street:text(item,"sName"),model:round.toString(),actions:historyRows(round)});
   }else if(type==="QString"){
    const s=Memory.alloc(24),b=Memory.alloc(24);historyVString(v,s);try{historyUtf8(s,b);try{const n=b.add(16).readS64().toNumber();if(n<0||n>256)throw Error("History label bound exceeded");const item={index:row,label:n?b.add(8).readPointer().readUtf8String(n):""};
     // The action model exposes its native amount on role 258 when present.
     const amountRole=Memory.alloc(4);amountRole.writeS32(258);const amountValue=Memory.alloc(32);historyVNew(amountValue);
     try{historyCall(model,historyDataMethod,[amountValue,idx,amountRole]);const amountType=historyVType(amountValue);if(amountType&&!amountType.isNull()&&amountType.readCString()==="QString"){
      const amountString=Memory.alloc(24),amountBytes=Memory.alloc(24);historyVString(amountValue,amountString);try{historyUtf8(amountString,amountBytes);try{const amountLength=amountBytes.add(16).readS64().toNumber();if(amountLength<0||amountLength>256)throw Error("History amount bound exceeded");if(amountLength)item.amount=amountBytes.add(8).readPointer().readUtf8String(amountLength);}finally{historyBDestroy(amountBytes);}}finally{historySDestroy(amountString);}
     }}finally{historyVDestroy(amountValue);}rows.push(item);
    }finally{historyBDestroy(b);}}finally{historySDestroy(s);}
   }else throw Error("Unexpected history role type: "+type);
  }finally{historyVDestroy(v);}
 }return rows;
}
const historyOwners=new Map();
function seatHistory(avatar,seat,root,title){
 const hud=pointer(avatar,"pHudData"),model=hud?pointer(hud,"pActionHistoryModel"):null;
 if(!hud||!model)return null;const rows=historyRows(model),player=text(avatar,"sPlayerNickname");
 for(const round of rows)historyOwners.set(round.model,{root:root.toString(),table:title,seat,player,avatar:avatar.toString(),street:round.street});
 return {type:"native_history",object:model.toString(),seat,player,rows};
}
'''

EVENT_SOURCE = r'''
const historyCount=fn("?methodCount@QMetaObject@@QEBAHXZ","int",["pointer"]),historyOffset=fn("?methodOffset@QMetaObject@@QEBAHXZ","int",["pointer"]);
const historyMethod=fn("?method@QMetaObject@@QEBA?AVQMetaMethod@@H@Z","void",["pointer","pointer","int"]);
const historyMethodType=fn("?methodType@QMetaMethod@@QEBA?AW4MethodType@1@XZ","int",["pointer"]),historySignature=fn("?methodSignature@QMetaMethod@@QEBA?AVQByteArray@@XZ","void",["pointer","pointer"]);
const historyClass=fn("?className@QMetaObject@@QEBAPEBDXZ","pointer",["pointer"]);
const historySignals=new Map(),historyPending=new Map();let historyBusy=false,historyFailed=false,historySequence=0;
const historyPendingTimeoutMs=10000;
function historyHand(scene){const hands=[...new Set(scene.records.filter(r=>r.type==="header").map(r=>/^ID:\s*(\d+)/.exec(r.label)?.[1]).filter(Boolean))];return hands.length===1?hands[0]:null;}
function historyStreet(scene){const views=scene.records.filter(r=>r.type==="board_view"&&r.shown===true);if(views.length!==1)return null;return {"0":"table_pre_flop_txt","3":"table_flop_txt","4":"table_turn_txt","5":"table_river_txt"}[views[0].count]||null;}
function expireHistoryPending(root,scene){const rootKey=root.toString(),hand=historyHand(scene),street=historyStreet(scene),now=Date.now();for(const [key,value] of historyPending){if(value.root!==rootKey)continue;if(now-value.createdAt>historyPendingTimeoutMs||(hand&&hand!==value.hand)||(street&&street!==value.street))historyPending.delete(key);}}
function historyPendingMatches(pending,scene,chipObject){
 const hands=[...new Set(scene.records.filter(r=>r.type==="header").map(r=>/^ID:\s*(\d+)/.exec(r.label)?.[1]).filter(Boolean))];
 const histories=scene.records.filter(r=>r.type==="native_history"&&r.seat===pending.seat);
 const rounds=histories.length===1?histories[0].rows.filter(r=>r.street===pending.street):[];
 const views=scene.records.filter(r=>r.type==="board_view"&&r.shown===true);
 const boardCount={table_pre_flop_txt:"0",table_flop_txt:"3",table_turn_txt:"4",table_river_txt:"5"}[pending.street];
 const chips=scene.records.filter(r=>r.type==="seat_chips"&&r.seat===pending.seat&&r.object===chipObject);
 if(hands.length!==1||hands[0]!==pending.hand||rounds.length!==1||rounds[0].actions.length!==pending.index+1||rounds[0].actions[pending.index].label!==pending.label||views.length!==1||views[0].count!==boardCount||chips.length!==1)return null;
 const values=chips[0].values||{};if(values.bActive!=="true"||values.bShowAmountInBB!=="true"||values.bSwitchBBDisplay!=="true"||typeof values.sAmountInBB!=="string"||!values.sAmountInBB.length)return null;
 return chips[0];
}
function observeHistorySnapshot(root,scene){expireHistoryPending(root,scene);for(const [key,pending] of historyPending){if(pending.root!==root.toString())continue;const chips=scene.records.filter(r=>r.type==="seat_chips"&&r.seat===pending.seat);if(chips.length!==1||chips[0].object!==key)continue;const current=chips[0].values||{},initial=pending.initialValues||{};const changed=initial.bActive!=="true"&&current.bActive==="true"||initial.sAmountInBB!==current.sAmountInBB||pending.rowAmount&&pending.rowAmount===current.sAmountInBB;if(changed&&historyPendingMatches(pending,scene,key)){send({type:"native_action_amount",timestamp:Date.now(),sender:key,signature:"snapshot",...pending,values:current,scene});historyPending.delete(key);}}}
function nativeSignal(meta){const key=meta.toString();if(historySignals.has(key))return historySignals.get(key);const count=historyCount(meta),offset=historyOffset(meta),signals=[];if(count<offset||count>300)throw Error("History signal bound exceeded");for(let i=offset;i<count;i++){const m=Memory.alloc(64);historyMethod(meta,m,i);if(historyMethodType(m)!==1)continue;const b=Memory.alloc(24);historySignature(m,b);try{const n=b.add(16).readS64().toNumber();if(n<0||n>512)throw Error("History signature bound exceeded");signals.push(n?b.add(8).readPointer().readUtf8String(n):"");}finally{historyBDestroy(b);}}historySignals.set(key,signals);return signals;}
function historyScene(owner){const candidates=windowList().filter(root=>root.toString()===owner.root&&is(root,"QQuickWindow")&&text(root,"visible")==="true"&&text(root,"title")===owner.table);return candidates.length===1?snapshot(candidates[0],owner.table):null;}
Interceptor.attach(core.getExportByName("?activate@QMetaObject@@SAXPEAVQObject@@PEBU1@HPEAPEAX@Z"),{onEnter(args){
 if(historyBusy||historyFailed)return;historyBusy=true;
 try{const cls=historyClass(args[1]).readCString();if(!["QAbstractItemModel","CChipsData"].includes(cls)||!thread(args[0]).equals(currentThread()))return;
 const signature=nativeSignal(args[1])[args[2].toInt32()];if(!signature)throw Error("Unknown history signal index");
 if(cls==="QAbstractItemModel"&&signature==="rowsInserted(QModelIndex,int,int)"){
  const owner=historyOwners.get(args[0].toString());if(!owner)return;const argv=args[3],first=argv.add(16).readPointer().readS32(),last=argv.add(24).readPointer().readS32();
  const scene=historyScene(owner),sequence=++historySequence;
  const handLabels=scene?.records.filter(r=>r.type==="header").map(r=>/^ID:\s*(\d+)/.exec(r.label)?.[1])||[];
  const hands=[...new Set(handLabels.filter(Boolean))];
  const event={type:"native_action_insert",sequence,timestamp:Date.now(),owner,first,last,rows:historyRows(args[0]),scene};
  for(const [key,value] of historyPending)if(value.root===owner.root&&value.seat===owner.seat)historyPending.delete(key);
  if(scene?.complete&&hands.length===1&&first===last){const chips=scene.records.filter(r=>r.type==="seat_chips"&&r.seat===owner.seat);if(chips.length===1)historyPending.set(chips[0].object,{sequence,root:owner.root,table:owner.table,hand:hands[0],seat:owner.seat,street:owner.street,index:first,label:event.rows[first]?.label,createdAt:Date.now(),initialValues:chips[0].values,rowAmount:event.rows[first]?.amount});}
  send(event);
 }else if(cls==="CChipsData"&&(signature==="signalAmountInBBChanged()"||signature==="signalActiveChanged()")){
  const pending=historyPending.get(args[0].toString());if(!pending)return;
  const values={};for(const field of ["sAmountInBB","bActive","bShowAmountInBB","bSwitchBBDisplay"])values[field]=text(args[0],field);
  if(values.bActive!=="true"||values.bShowAmountInBB!=="true"||values.bSwitchBBDisplay!=="true")return;
  const scene=historyScene({root:pending.root,table:pending.table});if(!scene?.complete)return;
  const chip=historyPendingMatches(pending,scene,args[0].toString());if(!chip)return;
  if(values.sAmountInBB!==chip.values.sAmountInBB)return;
  send({type:"native_action_amount",timestamp:Date.now(),sender:args[0].toString(),signature,...pending,values,scene});historyPending.delete(args[0].toString());
 }
 }catch(e){historyFailed=true;send({type:"failure",error:"native history: "+String(e)});}finally{historyBusy=false;}
}});
// Pending tokens survive ordinary snapshots until a matching chips signal or
// scene confirms them, while hand/street changes and a bounded timeout expire them.
'''
