import {BACKUP_LIMIT, FORMAT} from './library.js';

export const backup = notes => JSON.stringify({format:FORMAT, notes}, null, 2);

export function openLibrary() {
  return new Promise((resolve,reject) => {
    const request = indexedDB.open('manan-knowledge-base-v1',1);
    request.onupgradeneeded = () => request.result.createObjectStore('vault');
    request.onerror = () => reject(request.error);
    request.onblocked = () => reject(Error('Close other tabs with this notebook, then reload.'));
    request.onsuccess = () => {
      const db = request.result;
      const read = db.transaction('vault').objectStore('vault').get('current');
      read.onerror = () => reject(read.error);
      read.onsuccess = () => {
        const {notes=[],version=0} = read.result || {};
        resolve({db, notes, version});
      };
    };
  });
}

// A single atomic snapshot makes failed imports harmless and catches stale tabs.
export function commit(vault,notes) {
  if (new Blob([backup(notes)]).size > BACKUP_LIMIT) {
    throw Error('The library exceeds 30 MB. Export a backup and free some space before continuing.');
  }
  return new Promise((resolve,reject) => {
    const tx = vault.db.transaction('vault','readwrite');
    const store = tx.objectStore('vault');
    const current = store.get('current');
    current.onsuccess = () => {
      if ((current.result?.version || 0) !== vault.version) {
        tx.abort();
        reject(Error('Your library changed in another tab. Copy any unsaved text, then reload this page.'));
        return;
      }
      store.put({version:vault.version+1, notes},'current');
    };
    tx.onabort = () => reject(Error('Could not save. Check available browser storage or export a backup before continuing.'));
    tx.oncomplete = () => {
      vault.notes = notes;
      vault.version++;
      resolve();
    };
  });
}
