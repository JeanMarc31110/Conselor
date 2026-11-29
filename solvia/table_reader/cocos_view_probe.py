"""Bounded, read-only probe linking Cocos scenes to native table windows."""

import argparse
import json
import sys
import threading
from pathlib import Path

import frida


VIEW_JS = r"""
const mod = Process.getModuleByName('libcocos2d.dll');
const syms = new Map(mod.enumerateExports().map(e => [e.name, e.address]));
function fn(symbol, result, args) {
  const address = syms.get(symbol);
  if (!address) throw Error('missing export ' + symbol);
  return new NativeFunction(address, result, args, 'thiscall');
}
const runningName = '?getRunningScene@Director@cocos2d@@QBEPAVScene@2@XZ';
const currentWindow = fn('?getCurrentGLView@Director@cocos2d@@QBEPBUDirectorWindow@2@XZ', 'pointer', ['pointer']);
const currentView = fn('?getOpenGLView@Director@cocos2d@@QBEPAVGLView@2@XZ', 'pointer', ['pointer']);
const win32Window = fn('?getWin32Window@GLViewImpl@cocos2d@@UAEPAUHWND__@@XZ', 'pointer', ['pointer']);
const viewName = fn('?getViewName@GLView@cocos2d@@QBEABV?$basic_string@DU?$char_traits@D@std@@V?$allocator@D@2@@std@@XZ', 'pointer', ['pointer']);
const countViews = fn('?getNumGLViews@Director@cocos2d@@QBEIXZ', 'uint', ['pointer']);
const indexedWindow = fn('?getGLView@Director@cocos2d@@QBEPBUDirectorWindow@2@I@Z', 'pointer', ['pointer', 'uint']);
function stringValue(ref) {
  const length = ref.add(16).readU32(), capacity = ref.add(20).readU32();
  if (length > 160 || capacity < length) throw Error('invalid view name length');
  return length ? (capacity < 16 ? ref : ref.readPointer()).readUtf8String(length) : '';
}
let samples = 0, last = 0;
Interceptor.attach(syms.get(runningName), {onLeave(scene) {
  const now = Date.now();
  if (samples >= 4 || scene.isNull() || now - last < 500) return;
  last = now;
  samples++;
  try {
    const director = this.context.ecx;
    const view = currentView(director);
    const count = countViews(director);
    const out = {type: 'view', pid: Process.id, time: now, sample: samples,
      thread: Process.getCurrentThreadId(), scene: scene.toString(),
      director: director.toString(), currentWindow: currentWindow(director).toString(),
      currentView: view.toString(), viewCount: count,
      windows: []};
    if (!view.isNull()) {
      out.hwnd = win32Window(view).toString();
      out.viewName = stringValue(viewName(view));
    }
    for (let i = 0; i < Math.min(count, 4); i++)
      out.windows.push(indexedWindow(director, i).toString());
    send(out);
  } catch (e) { send({type: 'error', sample: samples, error: String(e)}); }
}});
"""

STATE_JS = VIEW_JS.replace(
    "    send(out);\n  } catch (e)",
    "    out.table = tableState(scene);\n    out.cocosTree = cocosNodeTree(scene);\n    send(out);\n  } catch (e)",
).replace(
    "let samples = 0, last = 0;",
    r"""
const nodeChildren = fn('?getChildren@Node@cocos2d@@UBEABV?$Vector@PAVNode@cocos2d@@@2@XZ', 'pointer', ['pointer']);
const nodeName = fn('?getName@Node@cocos2d@@UBEABV?$basic_string@DU?$char_traits@D@std@@V?$allocator@D@2@@std@@XZ', 'pointer', ['pointer']);
const nodeVisible = fn('?isVisible@Node@cocos2d@@UBE_NXZ', 'bool', ['pointer']);
const textValue = fn('?getString@Text@ui@cocos2d@@QBEABV?$basic_string@DU?$char_traits@D@std@@V?$allocator@D@2@@std@@XZ', 'pointer', ['pointer']);
function childrenOf(p) {
  const vector = nodeChildren(p), begin = vector.readPointer(), end = vector.add(4).readPointer();
  const count = end.sub(begin).toInt32() / Process.pointerSize;
  if (count < 0 || count > 200) throw Error('invalid node child count ' + count);
  const out = [];
  for (let i = 0; i < count; i++) out.push(begin.add(i * Process.pointerSize).readPointer());
  return out;
}
function label(p) { return stringValue(nodeName(p)); }
function find(parent, target) { return childrenOf(parent).filter(p => label(p) === target); }
function descend(root, parts) {
  let nodes = [root];
  for (const part of parts) nodes = nodes.flatMap(p => find(p, part));
  return nodes;
}
function cppType(p) {
  return p.readPointer().sub(4).readPointer().add(12).readPointer().add(8).readUtf8String();
}
function textOf(p) {
  if (cppType(p) !== '.?AVCocosText@@') return null;
  return stringValue(textValue(p));
}
const treeNodePosition = fn('?getPosition@Node@cocos2d@@UBEABVVec2@2@XZ', 'pointer', ['pointer']);
const treeNodeTag = fn('?getTag@Node@cocos2d@@UBEHXZ', 'int', ['pointer']);
function optionalNodeFn(symbol, result, args) {
  try { return fn(symbol, result, args); } catch (e) { return null; }
}
const treeNodeOpacity = optionalNodeFn('?getOpacity@Node@cocos2d@@UBEEXZ', 'uint8', ['pointer']);
const treeNodeLocalZOrder = optionalNodeFn('?getLocalZOrder@Node@cocos2d@@UBEHXZ', 'int', ['pointer']);
const treeNodeUserData = optionalNodeFn('?getUserData@Node@cocos2d@@UAEPAXXZ', 'pointer', ['pointer']);
const treeNodeUserObject = optionalNodeFn('?getUserObject@Node@cocos2d@@UAEPAVRef@2@XZ', 'pointer', ['pointer']);
const COCOS_TREE_MAX_NODES = 12000;
const COCOS_TREE_MAX_DEPTH = 64;
function safeNodeValue(read, errors, field) {
  try { return read(); }
  catch (e) {
    if (errors && field) errors[field] = String(e);
    return null;
  }
}
function cocosNodeTree(scene) {
  const tables = childrenOf(scene).flatMap(p => find(p, 'TableLayout'));
  return tables.map((table, tableIndex) => {
    const queue = [{node: table, parent: null, depth: 0, ancestorShown: !!nodeVisible(scene)}];
    const visited = new Set(), nodes = [];
    let depthLimited = false, nodeLimited = false, readErrorCount = 0;
    while (queue.length && nodes.length < COCOS_TREE_MAX_NODES) {
      const item = queue.shift(), pointer = item.node.toString();
      if (visited.has(pointer)) continue;
      visited.add(pointer);
      const fieldErrors = {};
      const name = safeNodeValue(() => label(item.node), fieldErrors, 'name');
      const type = safeNodeValue(() => cppType(item.node), fieldErrors, 'type');
      const visible = safeNodeValue(() => !!nodeVisible(item.node), fieldErrors, 'visible');
      const effectiveVisible = item.ancestorShown && visible === true;
      const position = safeNodeValue(() => {
        const value = treeNodePosition(item.node);
        return [value.readFloat(), value.add(4).readFloat()];
      }, fieldErrors, 'position');
      const tag = safeNodeValue(() => treeNodeTag(item.node), fieldErrors, 'tag');
      const opacity = treeNodeOpacity ? safeNodeValue(() => treeNodeOpacity(item.node), fieldErrors, 'opacity') : null;
      const localZOrder = treeNodeLocalZOrder ? safeNodeValue(() => treeNodeLocalZOrder(item.node), fieldErrors, 'localZOrder') : null;
      const userData = treeNodeUserData ? safeNodeValue(() => {
        const value = treeNodeUserData(item.node);
        return value.isNull() ? null : value.toString();
      }, fieldErrors, 'userData') : null;
      const userObject = treeNodeUserObject ? safeNodeValue(() => {
        const value = treeNodeUserObject(item.node);
        return value.isNull() ? null : {
          pointer: value.toString(),
          type: safeNodeValue(() => cppType(value), fieldErrors, 'userObjectType'),
        };
      }, fieldErrors, 'userObject') : null;
      const text = type === '.?AVCocosText@@'
        ? safeNodeValue(() => textOf(item.node), fieldErrors, 'text') : null;
      let children = null, childrenError = null;
      try { children = childrenOf(item.node); }
      catch (e) { childrenError = String(e); }
      if (childrenError) fieldErrors.children = childrenError;
      readErrorCount += Object.keys(fieldErrors).length;
      nodes.push({
        pointer, parent: item.parent, depth: item.depth, name, type, text,
        visible, effectiveVisible, opacity, tag, localZOrder, position,
        userData, userObject, fieldErrors,
        childCount: children ? children.length : null,
      });
      if (!children) continue;
      if (item.depth >= COCOS_TREE_MAX_DEPTH) {
        if (children.length) depthLimited = true;
        continue;
      }
      for (const child of children) {
        if (nodes.length + queue.length >= COCOS_TREE_MAX_NODES) {
          nodeLimited = true;
          break;
        }
        queue.push({node: child, parent: pointer, depth: item.depth + 1,
          ancestorShown: effectiveVisible});
      }
    }
    const matches = expression => nodes.filter(node => expression.test(
      [node.name, node.type, node.text, node.userObject && node.userObject.type]
        .filter(Boolean).join(' ')));
    return {
      tableIndex, root: table.toString(), nodes,
      scanned: nodes.length, queued: queue.length,
      truncated: queue.length > 0 || depthLimited || nodeLimited || readErrorCount > 0,
      complete: queue.length === 0 && !depthLimited && !nodeLimited && readErrorCount === 0,
      readErrorCount,
      depthLimited, nodeLimited, maxNodes: COCOS_TREE_MAX_NODES, maxDepth: COCOS_TREE_MAX_DEPTH,
      availableProperties: {
        opacity: !!treeNodeOpacity, localZOrder: !!treeNodeLocalZOrder,
        userData: !!treeNodeUserData, userObject: !!treeNodeUserObject,
      },
      handIdNodes: matches(/hand.?id/i),
      actionIndicatorNodes: matches(/action.?indicator|actionhistory|historyaction/i),
    };
  });
}
function tableState(scene) {
  const tables = childrenOf(scene).flatMap(p => find(p, 'TableLayout'));
  return tables.map(table => {
    const layouts = descend(table, ['Layouts']);
    const seats = [];
    for (let n = 1; n <= 10; n++) {
      const seatNodes = layouts.flatMap(p => find(p, 'Seat ' + n));
      for (const seat of seatNodes) {
        const names = descend(seat, ['PlayerInfo', 'seat', 'Name']);
        const cardHolders = descend(seat, ['Cards_Large_2']);
        seats.push({seat: n, name: names.map(textOf),
          cardHolders: cardHolders.map(p => ({visible: !!nodeVisible(p), children: childrenOf(p).length}))});
      }
    }
    const board = layouts.flatMap(p => find(p, 'Board'));
    const controls = descend(table, ['Controls']);
    const buttons = [];
    for (let n = 1; n <= 5; n++)
      for (const p of controls.flatMap(c => find(c, 'button_' + n)))
        buttons.push({button: n, visible: !!nodeVisible(p),
          effectiveVisible: !!nodeVisible(scene) && !!nodeVisible(table)
            && !!nodeVisible(controls[0]) && !!nodeVisible(p),
          children: childrenOf(p).length});
    return {seats, board: board.map(p => ({visible: !!nodeVisible(p), children: childrenOf(p).length})), buttons};
  });
}
let samples = 0, last = 0;""",
)

CARD_JS = STATE_JS.replace(
    "    out.table = tableState(scene);\n    out.cocosTree = cocosNodeTree(scene);\n    send(out);",
    "    out.table = tableState(scene);\n    out.cocosTree = cocosNodeTree(scene);\n    out.cards = cardState(scene, out.table);\n    out.resourceLookupHooked = frameLookupHooked;\n    out.textureCacheHooked = textureCacheHooked;\n    out.frameLookupCalls = frameLookupCalls;\n    out.frameLookupNameSamples = frameLookupNameSamples;\n    out.textureLookupCalls = textureLookupCalls;\n    out.textureLookupNameSamples = textureLookupNameSamples;\n    out.cardTextureCacheStatus = cardTextureCacheStatus;\n    out.frameNames = Array.from(frameNames.entries()).slice(-256);\n    out.textureNames = Array.from(textureNames.entries()).slice(-256);\n    send(out);",
).replace(
    "let samples = 0, last = 0;",
    r"""
const spriteFrame = fn('?getDisplayFrame@Sprite@cocos2d@@UBEPAVSpriteFrame@2@XZ', 'pointer', ['pointer']);
const frameTexture = fn('?getTexture@SpriteFrame@cocos2d@@QAEPAVTexture2D@2@XZ', 'pointer', ['pointer']);
const spriteTexture = fn('?getTexture@Sprite@cocos2d@@UBEPAVTexture2D@2@XZ', 'pointer', ['pointer']);
const frameRect = fn('?getRect@SpriteFrame@cocos2d@@QBEABVRect@2@XZ', 'pointer', ['pointer']);
const textureNameId = fn('?getName@Texture2D@cocos2d@@QBEIXZ', 'uint', ['pointer']);
const nodeTag = fn('?getTag@Node@cocos2d@@UBEHXZ', 'int', ['pointer']);
const gl = Process.getModuleByName('opengl32.dll');
const wglCurrent = new NativeFunction(gl.getExportByName('wglGetCurrentContext'), 'pointer', [], 'stdcall');
const glGetIntegerv = new NativeFunction(gl.getExportByName('glGetIntegerv'), 'void', ['uint', 'pointer'], 'stdcall');
const glBindTexture = new NativeFunction(gl.getExportByName('glBindTexture'), 'void', ['uint', 'uint'], 'stdcall');
const glGetTexLevelParameteriv = new NativeFunction(gl.getExportByName('glGetTexLevelParameteriv'), 'void', ['uint', 'int', 'uint', 'pointer'], 'stdcall');
const glGetTexImage = new NativeFunction(gl.getExportByName('glGetTexImage'), 'void', ['uint', 'int', 'uint', 'uint', 'pointer'], 'stdcall');
function readTexturePixels(textureId) {
  if (wglCurrent().isNull()) return null;
  const binding = Memory.alloc(4), widthOut = Memory.alloc(4), heightOut = Memory.alloc(4);
  glGetIntegerv(0x8069, binding);
  const previous = binding.readU32();
  try {
    glBindTexture(0x0de1, textureId);
    glGetTexLevelParameteriv(0x0de1, 0, 0x1000, widthOut);
    glGetTexLevelParameteriv(0x0de1, 0, 0x1001, heightOut);
    const width = widthOut.readS32(), height = heightOut.readS32();
    if (width < 1 || height < 1 || width > 512 || height > 512) return null;
    const pixels = Memory.alloc(width * height * 4);
    glGetTexImage(0x0de1, 0, 0x1908, 0x1401, pixels);
    return {width, height, pixels: pixels.readByteArray(width * height * 4)};
  } finally {
    glBindTexture(0x0de1, previous);
  }
}

const frameNames = new Map();
const textureNames = new Map();
let frameLookupCalls = 0;
const frameLookupNameSamples = [];
let textureLookupCalls = 0;
const textureLookupNameSamples = [];
let textureCacheHooked = false;
function isCardFrameName(name) {
  return /(?:^|\/)(?:rank_(?:10|[2-9]|a|j|q|k)|suit_(?:club|diamond|heart|spade)2?(?:_base)?|(?:10|[2-9tjqka])[shdcobefan])(?:\.png)?$/i.test(String(name || '').replace(/\\/g, '/'));
}
function rememberFrame(frame, name) {
  if (name && isCardFrameName(name) && frame && !frame.isNull())
    frameNames.set(frame.toString(), name);
}
function rememberTexture(texture, name) {
  if (name && texture && !texture.isNull() && isCardFrameName(name))
    textureNames.set(texture.toString(), String(name).replace(/\\/g, '/'));
}
const CARD_TEXTURE_CACHE_SEEDED = false;
const cardTextureCacheStatus = {attempted: 0, matched: 0, error: null, seeded: CARD_TEXTURE_CACHE_SEEDED, resolved: []};
function makeStdString(value) {
  const encoded = unescape(encodeURIComponent(value));
  const bytes = [];
  for (let i = 0; i < encoded.length; i++) bytes.push(encoded.charCodeAt(i));
  const object = Memory.alloc(24);
  if (bytes.length < 16) {
    object.writeByteArray(bytes.concat([0]));
    object.add(16).writeU32(bytes.length);
    object.add(20).writeU32(15);
  } else {
    const storage = Memory.alloc(bytes.length + 1);
    storage.writeByteArray(bytes.concat([0]));
    object.writePointer(storage);
    object.add(16).writeU32(bytes.length);
    object.add(20).writeU32(bytes.length);
  }
  return object;
}
function seedCardTextureCodes() {
  if (cardTextureCacheStatus.seeded) return;
  cardTextureCacheStatus.seeded = true;
  try {
    const getCacheAddress = syms.get('?getInstance@TextureCache@cocos2d@@SAPAV12@XZ');
    const getTextureAddress = syms.get('?getTextureForKey@TextureCache@cocos2d@@QBEPAVTexture2D@2@ABV?$basic_string@DU?$char_traits@D@std@@V?$allocator@D@2@@std@@@Z');
    if (!getCacheAddress || !getTextureAddress) throw Error('TextureCache lookup exports unavailable');
    const getCache = new NativeFunction(getCacheAddress, 'pointer', [], 'default');
    const getTexture = new NativeFunction(getTextureAddress, 'pointer', ['pointer', 'pointer'], 'thiscall');
    const cache = getCache();
    if (cache.isNull()) throw Error('TextureCache singleton unavailable');
    const modulePath = Process.getModuleByName('libcocos2d.dll').path;
    const installRoot = modulePath.substring(0, modulePath.lastIndexOf('\\'));
    const suits = [{asset: 'a', canonical: 's'}, {asset: 'n', canonical: 'h'},
      {asset: 'f', canonical: 'c'}, {asset: 'e', canonical: 'd'}];
    for (const rank of '23456789TJQKA') for (const {asset, canonical} of suits) {
      const filename = rank + asset + '.png';
      const paths = [
        installRoot + '\\Gx\\table-view\\cards\\simple\\1440\\cache\\' + filename,
        'Gx/table-view/cards/simple/1440/cache/' + filename,
        'table-view/cards/simple/1440/cache/' + filename,
        'cards/simple/1440/cache/' + filename,
        'simple/1440/cache/' + filename,
      ];
      for (const path of paths) {
        cardTextureCacheStatus.attempted++;
        const texture = getTexture(cache, makeStdString(path));
        if (texture.isNull()) continue;
        const resourceName = 'simple/1440/cache/' + filename;
        rememberTexture(texture, resourceName);
        textureNames.set(texture.toString(), resourceName);
        cardTextureCacheStatus.matched++;
        cardTextureCacheStatus.resolved.push({card: rank + canonical.toUpperCase(), pointer: texture.toString(), textureNameId: textureNameId(texture), key: path});
        break;
      }
    }
  } catch (e) {
    cardTextureCacheStatus.error = String(e);
  }
}
const addTextureSymbol = '?addImage@TextureCache@cocos2d@@QAEPAVTexture2D@2@ABV?$basic_string@DU?$char_traits@D@std@@V?$allocator@D@2@@std@@@Z';
if (syms.has(addTextureSymbol)) {
  Interceptor.attach(syms.get(addTextureSymbol), {
  onEnter(args) {
    try {
      this.textureName = stringValue(args[0]);
      textureLookupCalls++;
      if (textureLookupNameSamples.length < 16) textureLookupNameSamples.push(this.textureName);
    } catch (_) { this.textureName = null; }
  },
    onLeave(texture) { rememberTexture(texture, this.textureName); }
  });
  textureCacheHooked = true;
}
const textureForKeySymbol = '?getTextureForKey@TextureCache@cocos2d@@QBEPAVTexture2D@2@ABV?$basic_string@DU?$char_traits@D@std@@V?$allocator@D@2@@std@@@Z';
if (syms.has(textureForKeySymbol)) {
  Interceptor.attach(syms.get(textureForKeySymbol), {
  onEnter(args) {
    try {
      this.textureName = stringValue(args[0]);
      textureLookupCalls++;
      if (textureLookupNameSamples.length < 16) textureLookupNameSamples.push(this.textureName);
    } catch (_) { this.textureName = null; }
  },
    onLeave(texture) { rememberTexture(texture, this.textureName); }
  });
  textureCacheHooked = true;
}
const addFrameSymbol = '?addSpriteFrame@SpriteFrameCache@cocos2d@@QAEXPAVSpriteFrame@2@ABV?$basic_string@DU?$char_traits@D@std@@V?$allocator@D@2@@std@@@Z';
if (syms.has(addFrameSymbol)) Interceptor.attach(syms.get(addFrameSymbol), {
  onEnter(args) {
    try { this.frame = args[0]; this.frameName = stringValue(args[1]); }
    catch (_) { this.frame = ptr(0); this.frameName = null; }
  },
  onLeave() {
    rememberFrame(this.frame, this.frameName);
  }
});
// The simple PokerStars card CSBs assign rank/suit sprites by resource name.
// Capture both the cache lookup and the Sprite string setter so each live
// SpriteFrame can be associated with the exact resource passed by Cocos.
let frameLookupHooked = false;
const spriteFrameByNameSymbol = '?spriteFrameByName@SpriteFrameCache@cocos2d@@QAEPAVSpriteFrame@2@ABV?$basic_string@DU?$char_traits@D@std@@V?$allocator@D@2@@std@@@Z';
if (syms.has(spriteFrameByNameSymbol)) {
  Interceptor.attach(syms.get(spriteFrameByNameSymbol), {
    onEnter(args) {
      frameLookupCalls++;
      try {
        this.frameName = stringValue(args[0]);
        if (frameLookupNameSamples.length < 64) frameLookupNameSamples.push(this.frameName);
      } catch (_) { this.frameName = null; }
    },
    onLeave(frame) { rememberFrame(frame, this.frameName); }
  });
  frameLookupHooked = true;
}
const spriteSetFrameNameSymbol = '?setSpriteFrame@Sprite@cocos2d@@UAEXABV?$basic_string@DU?$char_traits@D@std@@V?$allocator@D@2@@std@@@Z';
if (syms.has(spriteSetFrameNameSymbol)) {
  Interceptor.attach(syms.get(spriteSetFrameNameSymbol), {
    onEnter(args) {
      this.sprite = this.context.ecx;
      try {
        this.frameName = stringValue(args[0]);
        if (frameLookupNameSamples.length < 64) frameLookupNameSamples.push(this.frameName);
      } catch (_) { this.frameName = null; }
    },
    onLeave() {
      if (!this.frameName || !this.sprite || this.sprite.isNull()) return;
      try { rememberFrame(spriteFrame(this.sprite), this.frameName); } catch (_) {}
    }
  });
  frameLookupHooked = true;
}
const createByFrameNameSymbol = '?createWithSpriteFrameName@Sprite@cocos2d@@SAPAV12@ABV?$basic_string@DU?$char_traits@D@std@@V?$allocator@D@2@@std@@@Z';
const frameFactory = syms.get(createByFrameNameSymbol);
if (frameFactory) {
  // The PokerStars client redirects this export's entry at runtime. The
  // original x86 thunk remains at +5; validate its argument setup and call,
  // and accept either a direct call or the observed entry jump at +0.
  const signature = [0xff, 0x74, 0x24, 0x04, 0x8b, 0xc8, 0xe8];
  const offsets = [5, 6, 7, 8, 9, 10, 11];
  const entryOpcode = frameFactory.readU8();
  if ((entryOpcode === 0xe8 || entryOpcode === 0xe9)
      && offsets.every((offset, i) => frameFactory.add(offset).readU8() === signature[i])) {
    const call = frameFactory.add(11);
    const lookupFrame = call.add(5).add(call.add(1).readS32());
    Interceptor.attach(lookupFrame, {
      onEnter(args) {
        frameLookupCalls++;
        try {
          this.frameName = stringValue(args[0]);
          if (frameLookupNameSamples.length < 16) frameLookupNameSamples.push(this.frameName);
        } catch (_) { this.frameName = null; }
      },
      onLeave(frame) { rememberFrame(frame, this.frameName); }
    });
    frameLookupHooked = true;
  }
}
if (syms.has(createByFrameNameSymbol)) Interceptor.attach(syms.get(createByFrameNameSymbol), {
  onEnter(args) { try { this.frameName = stringValue(args[0]); } catch (_) { this.frameName = null; } },
  onLeave(sprite) {
    if (!this.frameName || sprite.isNull()) return;
    try {
      const frame = spriteFrame(sprite);
      rememberFrame(frame, this.frameName);
    } catch (_) {}
  }
});
function cardSubtree(root, maxNodes, ancestorsShown) {
  const queue = [{node: root, depth: 0, shown: ancestorsShown, path: []}];
  const found = [], resources = [];
  let visited = 0;
  while (queue.length) {
    const item = queue.shift();
    if (++visited > maxNodes) return {visited, truncated: true, found, resources};
    const node = item.node, name = label(node), shown = item.shown && !!nodeVisible(node);
    const type = cppType(node), path = item.path.concat([name || ('<unnamed:' + item.depth + '>')]);
    if (type === '.?AVSprite@cocos2d@@') {
      const entry = {depth: item.depth, shown, name, path, tag: nodeTag(node)};
      let texture = ptr(0);
      try {
        const frame = spriteFrame(node);
        if (!frame.isNull()) {
          entry.resourceName = frameNames.get(frame.toString()) || null;
          entry.frame = frame.toString();
          texture = frameTexture(frame);
          const rect = frameRect(frame);
          if (!rect.isNull())
            entry.frameRect = [rect.readFloat(), rect.add(4).readFloat(), rect.add(8).readFloat(), rect.add(12).readFloat()];
        }
      } catch (_) {}
      try { if (texture.isNull()) texture = spriteTexture(node); } catch (_) {}
  if (!texture.isNull()) {
        entry.texture = texture.toString();
        entry.textureNameId = textureNameId(texture);
        entry.textureResourceName = textureNames.get(texture.toString()) || null;
        if (!entry.resourceName) entry.resourceName = entry.textureResourceName;
        if (name === 'card' && shown) {
          try {
            const image = readTexturePixels(entry.textureNameId);
            if (image) {
              entry.texturePixels = {width: image.width, height: image.height};
              send({type: 'texture_pixels', textureNameId: entry.textureNameId,
                frame: entry.frame, sample: samples, width: image.width, height: image.height,
                assetDir: Process.getModuleByName('libcocos2d.dll').path.substring(0,
                  Process.getModuleByName('libcocos2d.dll').path.lastIndexOf('\\')) +
                  '\\Gx\\table-view\\cards\\simple\\1440\\cache'}, image.pixels);
            }
          } catch (e) { entry.textureReadError = String(e); }
        }
      }
      resources.push(entry);
      if (name === 'card') found.push(entry);
    }
    if (item.depth < 10)
      for (const [index, child] of childrenOf(node).entries())
        queue.push({node: child, depth: item.depth + 1, shown, path: path.concat(['#' + index])});
  }
  return {visited, truncated: false, found, resources};
}
function cardState(scene, tableStateValue) {
  const tables = childrenOf(scene).flatMap(p => find(p, 'TableLayout'));
  return tables.map((table, i) => {
    const layouts = descend(table, ['Layouts']);
    const tableShown = !!nodeVisible(scene) && !!nodeVisible(table);
    const board = layouts.flatMap(p => find(p, 'Board')).map(p => cardSubtree(p, 800,
      tableShown && !!nodeVisible(layouts[0])));
    const seatScans = tableStateValue[i].seats.flatMap(seatInfo => layouts.flatMap(layout =>
      find(layout, 'Seat ' + seatInfo.seat).flatMap(p => {
        const named = descend(p, ['Cards_Large_2']);
        const roots = named.length ? named : [p];
        const ancestorsShown = tableShown && !!nodeVisible(layout) && !!nodeVisible(p);
        const playerName = (seatInfo.name || []).find(name => typeof name === 'string') || null;
        return roots.map(c => ({seat: seatInfo.seat, playerName,
          ...cardSubtree(c, named.length ? 400 : 180, ancestorsShown)}));
      })));
    const hero = seatScans.filter(s => s.playerName === 'Marco130862');
    const seats = seatScans.filter(s => s.playerName !== 'Marco130862');
    return {board, hero, seats};
  });
}
let samples = 0, last = 0;""",
).replace("samples >= 4", "samples >= 2")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("pid", type=int)
    parser.add_argument("--seconds", type=float, default=2)
    parser.add_argument("--mode", choices=("view", "state", "cards"), default="view")
    args = parser.parse_args()
    stop = threading.Event()
    session = frida.attach(args.pid)
    try:
        script = session.create_script({"view": VIEW_JS, "state": STATE_JS, "cards": CARD_JS}[args.mode])

        def on_message(message, data):
            if message.get("type") == "send" and message.get("payload", {}).get("type") == "texture_pixels" and data:
                payload = message["payload"]
                out = Path("temp") / f"cocos_texture_{payload['textureNameId']}.rgba"
                out.write_bytes(data)
                print(json.dumps({"texture_pixels_saved": str(out), **payload}, ensure_ascii=False), flush=True)
                return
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
