// Count Unicode code points like Python's len(), including in rejected drafts.
function characterCount(draft) {
  return Array.from(draft).length;
}

// Match the fixed tasks in app/wording.py. Never interpolate visitor text into a pattern.
function recognize(task, draft) {
  if (characterCount(draft) > task.limit || /[^ -~]/.test(draft)) return false;
  const {key, action} = task;
  const parts = draft.split(key);
  if (parts.length !== 2) return false;
  const phrase = parts.map(s => s.toLowerCase()).join('@').replace(/[.!]$/, '');
  const [verb, ...rest] = action.split(' ');
  if (task.statement && ['', 'the '].some(article =>
    phrase === '@ ' + verb + 's ' + article + rest.join(' '))) return true;
  if ([action + ' (@)', '@ will ' + action].includes(phrase)) return true;
  if (['with', 'using', 'by pressing'].some(link => phrase === action + ' ' + link + ' @')) return true;
  return ['press', 'tap', 'hit', 'use'].some(word => ['', ' once'].some(count => {
    const press = word + ' @' + count;
    return phrase === press + ' to ' + action || phrase === 'to ' + action + ', ' + press;
  }));
}

if (typeof module !== "undefined") module.exports = {recognize, characterCount};
