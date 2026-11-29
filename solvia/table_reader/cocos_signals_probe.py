"""Short, read-only Cocos probe for table signals; no game input."""

import argparse
import json
import sys
import threading

import frida

from cocos_view_probe import STATE_JS


EXTRA_JS = r"""
const nodePosition = fn('?getPosition@Node@cocos2d@@UBEABVVec2@2@XZ', 'pointer', ['pointer']);
function pos(p) {
  const v = nodePosition(p);
  return [v.readFloat(), v.add(4).readFloat()];
}
function summary(p) {
  return {name: label(p), type: cppType(p), shown: !!nodeVisible(p), pos: pos(p)};
}
function bounded(root, maxDepth, maxNodes, test) {
  const queue = [{p: root, depth: 0, shown: true}], out = [];
  let visited = 0;
  while (queue.length) {
    const item = queue.shift();
    if (++visited > maxNodes) throw Error('bounded subtree exceeded ' + maxNodes);
    const shown = item.shown && !!nodeVisible(item.p);
    if (test(item.p)) out.push({p: item.p, depth: item.depth, shown});
    if (item.depth < maxDepth)
      for (const child of childrenOf(item.p)) queue.push({p: child, depth: item.depth + 1, shown});
  }
  return out;
}
function signalState(scene) {
  const tables = childrenOf(scene).flatMap(p => find(p, 'TableLayout'));
  if (tables.length !== 1) throw Error('expected exactly one TableLayout');
  const table = tables[0], layouts = descend(table, ['Layouts']);
  if (layouts.length !== 1) throw Error('expected exactly one Layouts');
  const hero = [];
  const seats = [];
  for (let n = 1; n <= 10; n++) {
    const nodes = find(layouts[0], 'Seat ' + n);
    if (nodes.length !== 1) continue;
    const seat = nodes[0], names = descend(seat, ['PlayerInfo', 'seat', 'Name']);
    const nameNode = names.length === 1 ? names[0] : null;
    const nameShown = !!(nameNode && nodeVisible(nameNode));
    const name = nameNode ? textOf(nameNode) : null;
    if (name === 'Marco130862') hero.push(n);
    const chips = find(seat, 'Chips');
    const timers = bounded(seat, 5, 400, p => label(p) === 'Timer');
    seats.push({seat: n, name, nameShown, pos: pos(seat), shown: !!nodeVisible(seat),
      chips: chips.map(p => ({...summary(p), children: childrenOf(p).length})),
      timers: timers.map(x => ({depth: x.depth, ...summary(x.p), shown: x.shown}))});
  }
  const overlays = find(layouts[0], 'label_overlay');
  const bets = [];
  for (const overlay of overlays) {
    const chipLabels = childrenOf(overlay);
    for (let index = 0; index < chipLabels.length; index++) {
      const chipLabel = chipLabels[index];
      if (cppType(chipLabel) !== '.?AVCocosChipValueLabelImpl@@') continue;
      const found = bounded(chipLabel, 5, 45, p => label(p) === 'bet' && cppType(p) === '.?AVCocosText@@');
      bets.push({index, pos: pos(chipLabel), shown: !!nodeVisible(overlay) && !!nodeVisible(chipLabel),
        labels: found.map(x => ({text: textOf(x.p), shown: x.shown, pos: pos(x.p)}))});
    }
  }
  const getOpacity = (function(){ try { return fn('?getOpacity@Node@cocos2d@@UBEEXZ','uint8',['pointer']); } catch(e){ return null; } })();
  const isBright = (function(){ try { return fn('?isBright@Widget@ui@cocos2d@@QBE_NXZ','bool',['pointer']); } catch(e){ return null; } })();
  const isEnabled = (function(){ try { return fn('?isEnabled@Widget@ui@cocos2d@@QBE_NXZ','bool',['pointer']); } catch(e){ return null; } })();
  const controls = descend(table, ['Controls']);
  const buttons = [];
  for (const control of controls) for (let n = 1; n <= 5; n++) {
    for (const button of find(control, 'button_' + n)) {
      // Label visibility independent of button/Controls isVisible (parents often stay masked).
      const labels = [];
      const q = [{p: button, d: 0}];
      let visited = 0;
      while (q.length && visited < 60) {
        const it = q.shift(); visited++;
        if (cppType(it.p) === '.?AVCocosText@@') {
          const tx = textOf(it.p);
          labels.push({text: tx, shown: !!nodeVisible(it.p)});
        }
        if (it.d < 5) for (const c of childrenOf(it.p)) q.push({p: c, d: it.d + 1});
      }
      const btnVis = !!nodeVisible(button);
      const ctrlVis = !!nodeVisible(control);
      const opacity = getOpacity ? getOpacity(button) : 255;
      const bright = isBright ? !!isBright(button) : null;
      const enabled = isEnabled ? !!isEnabled(button) : null;
      const labelVis = labels.some(x => x.shown && x.text);
      // Labels may remain populated while a button is hidden/disabled. Require
      // the native widget state when that getter is available.
      const shown = enabled === false ? false :
        ((btnVis && ctrlVis) || bright === true || (labelVis && opacity > 0 && opacity >= 200));
      buttons.push({button: n, type: cppType(button), shown: !!shown,
        opacity, bright, enabled, btnVis, ctrlVis,
        texts: labels});
    }
  }
  const session = descend(table, ['widget_observer', 'sessionIDHolder', 'sessionID']);
  return {hero, seats, overlayCount: overlays.length, bets, buttons,
    enabledExports: Array.from(syms.keys()).filter(n => /isEnabled|isTouchEnabled|isBright/.test(n)).slice(0, 30),
    sessionID: session.map(p => ({text: textOf(p), shown: !!nodeVisible(p)}))};
}
"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("pid", type=int)
    parser.add_argument("--hwnd", required=True)
    parser.add_argument("--seconds", type=float, default=1.5)
    args = parser.parse_args()
    js = STATE_JS.replace(
        "let samples = 0, last = 0;", EXTRA_JS + "\nlet samples = 0, last = 0;"
    ).replace(
        "    out.table = tableState(scene);\n    send(out);",
        "    if (out.hwnd !== '__HWND__' || !out.viewName.includes('Delia V')) "
        "throw Error('table HWND or name changed');\n"
        "    out.signals = signalState(scene);\n    send(out);",
    ).replace("__HWND__", args.hwnd.lower()).replace("samples >= 4", "samples >= 3")
    stop = threading.Event()
    session = frida.attach(args.pid)
    try:
        script = session.create_script(js)

        def on_message(message, data):
            print(json.dumps(message, ensure_ascii=False), flush=True)
            if message.get("type") == "error" or message.get("payload", {}).get("type") == "error":
                stop.set()

        script.on("message", on_message)
        script.load()
        stop.wait(args.seconds)
        script.unload()
    finally:
        session.detach()


if __name__ == "__main__":
    main()

