import {test} from 'node:test';
import assert from 'node:assert/strict';
import {backlinks,findPassages,merge,unpack,validate,wiki} from '../web/library.js';
import {backup} from '../web/storage.js';

const source = (title,body) => validate({title,body,byline:'',kind:'Note',aliases:[],created:1,updated:2});

test('Links survive renaming and preserve line numbers and display text',() => {
  const original = source('First','Raw transcript');
  const other = source('Reading list','[[First#L42|Evidence]]');
  const renamed = {...original,title:'Final',aliases:['First']};
  assert.deepEqual(backlinks([renamed,other],renamed),[other]);
  assert.deepEqual([...other.body.matchAll(wiki)][0].slice(1),['First','42','Evidence']);
});

test('Search returns only source passages and uses physical line numbers',() => {
  const text = 'Title\r\n\r\nThe inbox contains transcripts.';
  const note = source('Title',text);
  const hits = findPassages([note],'Where are the transcripts?');
  assert.equal(hits[0].number,3);
  assert.equal(hits[0].part,'The inbox contains transcripts.');
  assert.deepEqual(findPassages([note],'unknown'),[]);
  assert.equal(findPassages([source('हिन्दी','मेरा स्रोत')],'स्रोत').length,1);
});

test('A phrase near the end of a long transcript keeps its source',() => {
  const note = source('Long transcript','A short line. '.repeat(600)+'The final sentence contains the keyword.');
  const hits = findPassages([note],'keyword');
  assert.equal(hits.length,1);
  assert.equal(hits[0].source,note);
  assert.equal(hits[0].number,1);
  assert.ok(note.body.includes(hits[0].part));
});

test('Round-trip backups, reject invalid JSON and never overwrite existing text',() => {
  const a = source('Title','A');
  assert.deepEqual(unpack(backup([a])),[a]);
  assert.deepEqual(merge([a],[a]),[]);
  assert.throws(() => merge([a],[source('TITLE','B')]));
  assert.throws(() => unpack('{}'));
  assert.throws(() => unpack(backup([{...a,aliases:[{}]}])));
  assert.equal(a.body,'A');
});
