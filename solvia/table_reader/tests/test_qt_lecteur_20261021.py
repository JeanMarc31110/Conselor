"""Offline regressions: no PMU start, attach, injection or capture mutation."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import types

import pytest

sys.modules.setdefault('frida', types.ModuleType('frida'))
from qt_scene_reader import QtSceneReader, hero_to_act
from qt_action_history import NativeActionLedger

ROOT = Path(__file__).resolve().parent


@pytest.fixture
def audit(monkeypatch):
    monkeypatch.setitem(sys.modules, 'frida', types.ModuleType('frida'))
    from qt_scene_reader import QtSceneReader
    # The executable oracle deliberately disables start; restore it after this test.
    monkeypatch.setattr(QtSceneReader, 'start', QtSceneReader.start)
    spec = importlib.util.spec_from_file_location(
        'lecteur_20261021_oracle', ROOT / 'temp/lecteur_20261020b/verify_replays.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_xml_allin_support_is_off_by_default(audit, monkeypatch):
    monkeypatch.delenv('POKERLIVE_XML_ALLIN_TYPE7', raising=False)
    assert audit.xml_action('7', .5, '6', {'6': .5}, {'6': .5}, {'6': 1}) == ('UNSUPPORTED:7', None)


@pytest.mark.parametrize('committed,spent,stack,increment,expected', [
    ({'6': .5, '8': 1}, .5, 1, .5, ('CALL', 1)),
    ({'6': 1, '8': 10}, 3, 7, 4, ('CALL', 5)),
    ({'6': 1, '8': 3}, 1, 9, 8, ('RAISE', 9)),
    ({}, 6, 10, 4, ('BET', 4)),
])
def test_xml_allin_is_incremental_and_classified_by_prior_commitments(
        audit, monkeypatch, committed, spent, stack, increment, expected):
    monkeypatch.setenv('POKERLIVE_XML_ALLIN_TYPE7', '1')
    assert audit.xml_action('7', increment, '6', committed, {'6': spent}, {'6': stack}) == expected


@pytest.mark.parametrize('value,stacks', [(0, {'6': 1}), (-1, {'6': 1}), (.5, {}), (.6, {'6': 1})])
def test_xml_allin_refuses_missing_or_inconsistent_remaining_stack(audit, monkeypatch, value, stacks):
    monkeypatch.setenv('POKERLIVE_XML_ALLIN_TYPE7', '1')
    kind, total = audit.xml_action('7', value, '6', {'6': .5}, {'6': .5}, stacks)
    assert kind.startswith('UNSUPPORTED:7:') and total is None


def test_xml_known_short_allin_includes_prior_blind(audit, monkeypatch):
    monkeypatch.setenv('POKERLIVE_XML_ALLIN_TYPE7', '1')
    games, _, errors = audit.load_xml()
    assert not errors
    game = games['9133497488']
    assert not game['unsupported_types']
    call = next(p for p in game['prefixes'] if len(p['actions']) == 4)
    assert call['actions'][-1] == ['6', 'preflop', 'CALL', 1]
    assert call['spent']['6'] == 1


def test_all_previous_options_stay_enabled_in_both_audit_modes(audit):
    assert 'POKERLIVE_RECOVER_MISSING_ACTIONS' in audit.FLAGS
    assert 'POKERLIVE_HISTORY_POT_GUARD' in audit.FLAGS
    assert not set(audit.FLAGS) & set(audit.NEW_FLAGS)


BLIND_FLAG = 'POKERLIVE_RECOVER_BLIND_BASELINE'
BLIND_ROOT = ROOT


def blind_replay(monkeypatch, enabled, guard=True):
    for flag in ('RECONCILE_PENDING_AMOUNTS','RETAIN_FOLDED_PARTICIPANTS','RESOLVE_ALLIN_LABEL',
                 'RECOVER_MISSING_CHECKS','RECOVER_BB_PREFLOP_CHECK','RECOVER_MISSING_ACTIONS'):
        monkeypatch.setenv('POKERLIVE_'+flag, '1')
    monkeypatch.setenv(BLIND_FLAG,str(int(enabled)))
    monkeypatch.setenv('POKERLIVE_HISTORY_POT_GUARD',str(int(guard)))
    reader=QtSceneReader(); sequences={}
    def forbidden(*args,**kwargs):
        raise AssertionError('Frida/live operations forbidden')
    monkeypatch.setattr(QtSceneReader,'start',forbidden)
    for line in (BLIND_ROOT/'tests_fixtures/lecteur_20261021/hand_9134335127.jsonl').read_text(encoding='utf8').splitlines():
        record=json.loads(line); payload=record.get('payload',record)
        if payload.get('type') in ('native_action_insert','native_action_amount'):
            original=payload['sequence']
            if payload['type']=='native_action_insert': sequences.setdefault(original,len(sequences)+1)
            if original not in sequences: continue
            payload['sequence']=sequences[original]
        reader._on_message({'type':'send','payload':payload},None)
        table=reader._latest.get(payload.get('root'))
        if payload.get('type')=='snapshot' and table and table['timestamp']==payload['timestamp']:
            yield deepcopy(table),deepcopy(reader._native_actions.states.get(table['root']))


def test_blind_baseline_real_three_posts_after_native_fold(monkeypatch):
    off=list(blind_replay(monkeypatch,False)); on=list(blind_replay(monkeypatch,True))
    assert [t['timestamp'] for t,_ in off]==[t['timestamp'] for t,_ in on]
    assert not any(t['action_history_confirmed'] for t,_ in off)
    recovered=[(t,s) for t,s in on if s and s.get('blind_baseline_proof')]
    assert recovered
    assert any(hero_to_act(t) and t['action_history_confirmed'] for t,s in recovered)
    for table,state in recovered:
        assert state['blind_baseline_proof']['timestamp'] < table['timestamp']
        assert state['blinds']=={'10':.5,'6':1.,'1':1.}
        assert NativeActionLedger()._history_pot_problem(table,state) is None
        before=next(t for t,s in off if t['timestamp']==table['timestamp'])
        assert table['actions']==before['actions']


def test_blind_baseline_default_off_and_guard_mandatory(monkeypatch):
    monkeypatch.delenv(BLIND_FLAG,raising=False)
    assert NativeActionLedger().recover_blind_baseline is False
    assert not any(s and s.get('blind_baseline_proof') for t,s in blind_replay(monkeypatch,True,False))


def blind_candidate(monkeypatch):
    rows=list(blind_replay(monkeypatch,False))
    table,state=next((t,s) for t,s in rows if s and s.get('events') and t['confidence']['positions']=='confirmed' and t['hero_folded'] is False)
    monkeypatch.setenv(BLIND_FLAG,'1'); monkeypatch.setenv('POKERLIVE_HISTORY_POT_GUARD','1')
    return NativeActionLedger(),table,state


def test_blind_baseline_proof_snapshot_is_not_published(monkeypatch):
    ledger,table,state=blind_candidate(monkeypatch)
    ledger._recover_blind_baseline(table,state)
    assert not state['baseline'] and 'blind_baseline_candidate' in state
    ledger._recover_blind_baseline(table,state)
    assert not state['baseline']
    table['timestamp']+=1
    ledger._recover_blind_baseline(table,state)
    assert state['baseline'] and state['blind_baseline_proof']['timestamp']<table['timestamp']


@pytest.mark.parametrize('fault', ['guard','invalid','positions','missing_insert','new_token','wrong_order',
                                  'call','same_timestamp','unknown_pot','pot','chips','missing_stack','stack_change',
                                  'wrong_blind_role','blind_actor','future_board'])
def test_blind_baseline_refuses_ambiguous_evidence(monkeypatch,fault):
    ledger,table,state=blind_candidate(monkeypatch)
    ledger._recover_blind_baseline(table,state)
    assert 'blind_baseline_candidate' in state
    table['timestamp']+=1
    if fault=='guard': ledger.history_pot_guard=False
    if fault=='invalid': state['invalid']=True
    if fault=='positions': table['confidence']['positions']='unknown'
    if fault=='missing_insert': state['events']=[]
    if fault=='new_token': table['native_action_history']['5']['streets']['preflop'].append({'index':0,'label':'btn_fold_txt'})
    if fault=='wrong_order': state['events'][0]['seat']='5'
    if fault=='call': state['events'][0]['action']='CALL'
    if fault=='same_timestamp': state['events'][0]['timestamp']=table['timestamp']
    if fault=='unknown_pot': table['pots'][0]['show_bb']='false'
    if fault=='pot': table['pots'][0]['amount']='3 BB'
    if fault=='chips': table['seat_bets']['10']['active']=False
    if fault=='missing_stack': next(p for p in table['players'].values() if p.get('name'))['stack']=None
    if fault=='stack_change':
        seat=next(s for s in table['seats'].values() if s['seat']=='5')
        table['players'][seat['avatar']]['stack']='12 BB'
    if fault=='wrong_blind_role': table['positions']['10']='CO'
    if fault=='blind_actor': state['events'][0]['seat']='10'
    if fault=='future_board': table['boards']['normal']=['AS','KD','2C']
    ledger._recover_blind_baseline(table,state)
    assert not state['baseline']


@pytest.fixture
def priority_probe(monkeypatch):
    previous = sys.modules.pop('qt_scene_probe', None)
    monkeypatch.setitem(sys.modules, 'frida', types.ModuleType('frida'))
    import qt_scene_probe
    yield qt_scene_probe
    sys.modules.pop('qt_scene_probe', None)
    if previous is not None:
        sys.modules['qt_scene_probe'] = previous

def test_hero_priority_default_off(priority_probe):
    assert priority_probe.build_source({}) == priority_probe.SOURCE
    assert 'heroPriorityRoots(' not in priority_probe.build_source({'POKERLIVE_SNAPSHOT_HERO_PRIORITY':'0'})

@pytest.mark.parametrize('single', ['0', '1'])
def test_hero_priority_combines_with_probe_options(priority_probe, single, tmp_path):
    source = priority_probe.build_source({'POKERLIVE_SNAPSHOT_HERO_PRIORITY':'1',
        'POKERLIVE_SNAPSHOT_BUDGET_MS':'250','POKERLIVE_SNAPSHOT_ONE_TABLE_PER_TICK':single,
        'POKERLIVE_SKIP_REPLAYER_WINDOWS':'1'})
    assert source.count('const ranked=heroPriorityRoots(windowList(),lastTable,Date.now())') == 1
    assert 'ranked.priority.has(root.toString())?100:500' in source
    assert 'Date.now()-started>250' in source
    assert 'observeHistorySnapshot(root,scene);break;' in source if single=='1' else 'observeHistorySnapshot(root,scene);break;' not in source
    node=shutil.which('node')
    if not node:
        pytest.skip('node unavailable')
    path=tmp_path/'hero_priority.js';path.write_text(source,encoding='utf8')
    result=subprocess.run([node,'--check',str(path)],capture_output=True,text=True)
    assert result.returncode==0, result.stderr

def test_native_hero_priority_visible_signal_and_fairness(priority_probe, tmp_path):
    node=shutil.which('node')
    if not node:
        pytest.skip('node unavailable')
    harness=r'''
let now=10000;Date.now=()=>now;
const assert=(ok,msg)=>{if(!ok)throw Error(msg);};
function item(id,data=null){return {id,data,children:[],enabled:'true',visible:'true',shown:true,ownThread:true,isNull:()=>false,toString:()=>id};}
const text=(o,p)=>o[p]??'',pointer=(o,p)=>p==='actionButtonData'?o.data:null;
const thread=o=>({equals:()=>o.ownThread}),currentThread=()=>null;
const shown=o=>o.shown,visualList=o=>o.children,contentItem=o=>o.content;
const is=(o,c)=>o.window!==false;
function root(id,ready){const r=item(id);r.title='Table 123 | NL';r.content=item(id+'c',ready?{iActionId:'3',bVisible:'true',bEnabled:'true'}:null);return r;}
const a=root('a',false),b=root('b',true),c=root('c',false);
assert(heroResponseVisible(b,10001),'visible enabled response expected');
b.content.data.bVisible='false';assert(!heroResponseVisible(b,10001),'hidden model rejected');
b.content.data.bVisible='true';b.content.shown=false;assert(!heroResponseVisible(b,10001),'hidden ancestor rejected');
b.content.shown=true;b.content.enabled='false';assert(!heroResponseVisible(b,10001),'disabled item rejected');
b.content.enabled='true';b.content.ownThread=false;assert(!heroResponseVisible(b,10001),'foreign thread rejected');
b.content.ownThread=true;b.content.data.iActionId='25';assert(!heroResponseVisible(b,10001),'speed fold is not response');
b.content.data.iActionId='3';assert(!heroResponseVisible(b,10000),'deadline respected');
let result=heroPriorityRoots([a,b,c],new Map([['a',9000],['b',9500],['c',9100]]),now);
assert(result.roots[0]===b,'live signal precedes ordinary old table');
result=heroPriorityRoots([a,b,c],new Map([['a',7000],['b',9500],['c',9100]]),now);
assert(result.roots[0]===a,'overdue table cannot starve');
b.title='Replayer 123 | NL';result=heroPriorityRoots([a,b],new Map([['a',9000],['b',9500]]),now);
assert(!result.priority.has('b'),'replayer cannot supply priority');
b.title='Table 123 | NL';b.content.data=null;let current=b.content;
for(let i=0;i<1000;i++){const next=item('chain'+i);current.children=[next];current=next;}
current.data={iActionId:'4',bVisible:'true',bEnabled:'true'};
assert(!heroResponseVisible(b,10001),'node cap respected');
console.log('HERO_PRIORITY_OFFLINE_OK');
'''
    path=tmp_path/'priority_harness.js';path.write_text(priority_probe.HERO_PRIORITY_SOURCE+harness,encoding='utf8')
    result=subprocess.run([node,str(path)],capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    assert result.stdout.strip()=='HERO_PRIORITY_OFFLINE_OK'
