// Copyright 2026 Roadium Browser contributors. SPDX-License-Identifier: GPL-3.0-only
// Run the actual bundled script with calls emitted by the native rule audit.
// The minimal DOM drives media events deterministically without any network.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const [source, auditPath] = process.argv.slice(2);
const script = readFileSync(source + '/components/adblock/core/resources/snippets/dist/isolated-first-all.source.jst', 'utf8');
const audit = JSON.parse(readFileSync(auditPath, 'utf8'));
function calls(host, line) {
  const row = audit.rules.find(rule => rule.id === 'abp-filters-anti-cv.txt:' + line);
  assert.equal(row.native.live_advanced_off_empty, true);
  return row.native.actual_calls_by_document['https://' + host + '/watch?v=fixture'];
}

function page(host, filters) {
  const listeners = new Map();
  const videos = [];
  const document = {
    get cookie() { return ''; },
    location: {hostname: host},
    querySelectorAll: selector => videos.filter(video => video.matches(selector)),
    addEventListener(type, fn, capture) {
      if (type === 'readystatechange') return fn();
      assert.equal(capture, true);
      assert(!listeners.has(type), 'duplicate listener ' + type);
      listeners.set(type, fn);
    },
  };
  class MutationObserver {
    constructor(fn) { this.callback = fn; }
    observe(player, options) {
      assert(options.attributes && options.attributeFilter.includes('class'));
      assert(!player.changed);
      player.changed = () => this.callback([{type: 'attributes', target: player}]);
    }
  }
  function makePlayer(marker = '') {
    const player = {
      marker,
      matches(selector) { return selector.split(', ').includes(this.marker); },
      querySelectorAll: selector => document.querySelectorAll(selector).filter(video => video.player === player),
    };
    return player;
  }
  function makeVideo(player, src, duration, currentTime = 0) {
    const video = {
      player, localName: 'video', currentSrc: src, duration, currentTime,
      paused: false, muted: false, playbackRate: 1.25,
      matches: selector => selector.includes('video.html5-main-video'),
      closest: selector => selector.includes('.html5-video-player') ? player : null,
    };
    videos.push(video);
    return video;
  }
  const player = makePlayer('.ad-showing');
  const ad = makeVideo(player, 'pre', NaN);
  const other = makeVideo(makePlayer(), 'ordinary', 200, 35);
  const context = vm.createContext({
    document, MutationObserver, URL, URLSearchParams, EventTarget, setTimeout, clearTimeout,
    console: {error(error) { throw error; }},
    Node: class { get nodeType() { return 1; } },
    XPathExpression: class {}, XPathEvaluator: class {}, XPathResult: class {},
    Attr: class {}, CanvasRenderingContext2D: class {}, CSSStyleDeclaration: class {},
    Document: class {}, HTMLImageElement: class {}, MutationRecord: class {}, ShadowRoot: class {},
    HTMLScriptElement: class {}, HTMLCanvasElement: class {},
    MouseEvent: class {}, Element: class {}, HTMLElement: class {},
  });
  vm.runInContext(`
    globalThis.window = globalThis;
    Object.defineProperty(window, 'onerror', {get() {return null;}});
    globalThis.Response = class { async json() { return this.data; } };
    (${script})({}, ["use-eval"], ...${JSON.stringify(filters)});
  `, context);
  const send = (type, target) => listeners.get(type)({target});
  return {ad, other, player, makeVideo, makePlayer, send, context};
}

for (const host of ['m.youtube.com', 'www.youtube.com']) {
  const skips = [1657, 3550, 3551, 3552].flatMap(line => calls(host, line));
  assert(skips.length > 0);
  const {ad, other, player, makeVideo, makePlayer, send} = page(host, skips);
  assert.equal(ad.currentTime, 0);
  ad.duration = 12;
  send('loadedmetadata', ad);
  assert.equal(ad.currentTime, 11.9);
  assert.equal(ad.muted, false);
  assert.equal(ad.playbackRate, 1.25);
  assert.equal(other.currentTime, 35);
  assert.equal(other.muted, false);
  Object.assign(ad, {currentSrc: 'program', currentTime: 0, duration: 180});
  send('playing', ad);
  assert.equal(ad.currentTime, 0, 'marker lingered into program');
  player.marker = '';
  ad.currentTime = 60;
  player.changed();
  player.marker = '.ad-interrupting';
  player.changed();
  assert.equal(ad.currentTime, 60, 'marker preceded media swap');
  Object.assign(ad, {currentSrc: 'mid', duration: 15, currentTime: 0});
  send('durationchange', ad);
  assert.equal(ad.currentTime, 14.9);
  const fresh = makePlayer();
  const video = makeVideo(fresh, 'second', 30);
  send('loadedmetadata', video);
  fresh.marker = '.ad-showing';
  fresh.changed();
  assert.equal(video.currentTime, 29.9, 'class-only change');
  const late = makeVideo(makePlayer('.ad-showing'), 'late', Infinity);
  send('playing', late);
  assert.equal(late.currentTime, 0);
  Object.assign(late, {duration: 9, paused: true});
  send('durationchange', late);
  assert(late.paused && !late.muted && late.currentTime === 0);
  late.paused = false;
  send('playing', late);
  assert.equal(late.currentTime, 8.9);
  const ambiguous = makePlayer('.ad-interrupting');
  const first = makeVideo(ambiguous, 'one', 20);
  const second = makeVideo(ambiguous, 'two', 180);
  send('timeupdate', first);
  send('timeupdate', second);
  assert.equal(first.currentTime, 0);
  assert.equal(second.currentTime, 0);
  console.log(host, 'player tests passed');
}

const mobile = calls('m.youtube.com', 3561);
assert.equal(mobile[0][0], 'json-prune');
for (const host of ['m.youtube.com', 'www.youtube.com']) {
  const pruning = host === 'm.youtube.com' ? mobile :
      calls(host, 3555).filter(([name]) => name === 'json-prune');
  assert.deepEqual(pruning, mobile);
  const {context} = page(host, [
    ['json-prune', 'videoDetails', 'unrelated.needle'], ...pruning, ...calls(host, 3572),
  ]);
  const ads = {adPlacements: [1], playerAds: [2], adSlots: [3]};
  const program = {videoDetails: {videoId: 'abc'}, streamingData: {formats: [1]}};
  const response = {...ads, ...program};
  const reel = {command: {reelWatchEndpoint: {adClientParams: {isAd: true}}}};
  const keep = [{id: 1}, null, {command: null}, {id: 2}];
  for (const [input, expected] of [
    [response, program],
    [{playerResponse: response}, {playerResponse: program}],
    [[{playerResponse: response}, null, {}], [{playerResponse: program}, null, {}]],
    [{entries: [keep[0], reel, reel, ...keep.slice(1)]}, {entries: keep}],
    [{entries: {x: reel}}, {entries: {x: reel}}],
  ]) {
    const raw = JSON.stringify(input);
    const parsed = vm.runInContext('JSON.parse(' + JSON.stringify(raw) + ')', context);
    const fetched = await vm.runInContext('Object.assign(new Response(), {data:' + raw + '}).json()', context);
    for (const result of [parsed, fetched])
      assert.deepEqual(JSON.parse(JSON.stringify(result)), expected);
  }
  console.log(host, 'JSON.parse and Response.json tests passed');
}
