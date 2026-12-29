// Pure helpers shared by the browser and dependency-free Node tests.
export const key = value => value.normalize('NFKC').toLowerCase().trim();
export const MAX_BYTES = 2_000_000;
export const BACKUP_LIMIT = 30_000_000;
export const FORMAT = 'knowledge-base/v1';
export const wiki = /\[\[([^\[\]\n|]+?)(?:#L(\d+))?(?:\|([^\[\]\n]+))?\]\]/gu;

export function checkTitle(title) {
  if (typeof title !== 'string' || !title.trim() || title.length > 180 ||
      /[\[\]|\r\n\0]|#L\d+$/iu.test(title)) {
    throw Error('Choose a title of up to 180 characters without brackets, a vertical bar or a trailing line number such as #L2.');
  }
}

export function validate(source) {
  if (!source || typeof source !== 'object') throw Error('Invalid note.');
  checkTitle(source.title);
  if (typeof source.body !== 'string' || !source.body.trim() || source.body.includes('\0') ||
      new TextEncoder().encode(source.body).length > MAX_BYTES) {
    throw Error('Each source must contain text and be under 2 MB.');
  }
  if (typeof source.byline !== 'string' || source.byline.length > 600 ||
      !['File','Note'].includes(source.kind) || !Array.isArray(source.aliases) ||
      ![source.created,source.updated].every(n => Number.isSafeInteger(n) && n > 0 && n <= 8640000000000000)) {
    throw Error('Invalid source metadata.');
  }
  source.aliases.forEach(checkTitle);
  return {
    title:source.title.trim(), byline:source.byline.trim(), body:source.body.replace(/\r\n?/g,'\n'),
    kind:source.kind, aliases:source.aliases.map(a => a.trim()), created:source.created, updated:source.updated
  };
}

export function lookup(notes) {
  const names = new Map();
  for (const source of notes) {
    for (const label of [source.title,...source.aliases]) {
      const prior = names.get(key(label));
      if (prior && prior !== source) throw Error('“' + label + '” is already a title or an older name. Choose a different title.');
      names.set(key(label),source);
    }
  }
  return names;
}

export function unpack(text) {
  let data;
  try { data = JSON.parse(text); } catch { throw Error('Could not read this JSON backup.'); }
  if (data?.format !== FORMAT || !Array.isArray(data.notes)) {
    throw Error('JSON imports must be backups exported by Knowledge Base.');
  }
  return data.notes.map(validate);
}

// Merge only when references stay unambiguous. No partial imports or overwrites.
export function merge(notes, incoming) {
  const names = lookup(notes);
  const additions = [];
  for (const source of incoming) {
    const prior = names.get(key(source.title));
    if (prior && prior.body === source.body && prior.byline === source.byline &&
        source.aliases.every(alias => names.get(key(alias)) === prior)) continue;
    for (const label of [source.title,...source.aliases]) {
      if (names.has(key(label))) throw Error('“' + label + '” already exists. Rename the incoming source or export your work and restore in another browser profile.');
      names.set(key(label),source);
    }
    additions.push(source);
  }
  return additions;
}

export function lines(body) {
  return body.split('\n').map((text,i) => ({text,number:i+1})).filter(row => row.text.trim());
}

export function backlinks(notes, target) {
  const names = lookup(notes);
  return notes.filter(note => note !== target &&
    Array.from(note.body.matchAll(wiki)).some(m => names.get(key(m[1])) === target));
}

const common = new Set('a all an and any are as at be by can could did do does for from had has have how i in is it me my of on or our please say says should some that the their these they this to was were what when where which who why will with would you your'.split(' '));
const tokens = text => key(text).match(/[\p{L}\p{N}\p{M}]+/gu) || [];
const stem = word => word.length > 4 ? word.replace(/(?:es|s)$/,'') : word;

// Rank verbatim passages, never generate text from unmatched queries. Document
// frequency downweights common terms. Limit each source to two results.
export function findPassages(notes, query) {
  const terms = new Set(tokens(query).filter(w => !common.has(w)).map(stem));
  if (!terms.size) return [];
  const matches = [], frequency = new Map();
  let total = 0;
  for (const source of notes) {
    const label = new Set(tokens(source.title + ' ' + source.byline).map(stem));
    for (const {text,number} of lines(source.body)) {
      // Preserve physical line numbers even when a transcript has no line breaks.
      for (let offset=0; offset < text.length; ) {
        const limit = offset + 590;
        let end = Math.min(text.length,limit);
        if (end < text.length) {
          const boundary = Math.max(text.lastIndexOf('. ',limit), text.lastIndexOf(' ',limit));
          if (boundary > offset + 330) end = boundary + 1;
        }
        const part = text.slice(offset,end).trim();
        const words = tokens(part);
        const hits = new Map();
        for (const word of words) {
          const term = stem(word);
          if (terms.has(term)) hits.set(term,(hits.get(term)||0)+1);
        }
        for (const term of hits.keys()) frequency.set(term,(frequency.get(term)||0)+1);
        if (hits.size) matches.push({source,number,part,hits,label,length:words.length});
        total++;
        offset = end;
      }
    }
  }
  for (const hit of matches) {
    let score = 0;
    for (const [term,n] of hit.hits) {
      const weight = Math.log(1+(total + .5)/(frequency.get(term)+.5));
      score += weight * n / (n + .5 + hit.length / 80);
    }
    const byline = [...terms].filter(term => hit.label.has(term)).length;
    hit.score = score * Math.sqrt(hit.hits.size) + byline * .24 + (key(hit.part).includes(key(query)) ? 2 : 0);
  }
  const seen = new Map();
  return matches.sort((a,b) => b.score-a.score).filter(hit => {
    const n = seen.get(hit.source) || 0;
    seen.set(hit.source,n+1);
    return n < 2;
  }).slice(0,6);
}
