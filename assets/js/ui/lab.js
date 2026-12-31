const el = id => document.getElementById(id);
const task = () => experiments[el('task').value];
const variants = ['valid', 'invalid'];

function update(check) {
  const row = task();
  const draft = el('draft').value;
  const length = characterCount(draft);
  const variant = variants.find(name => row[name].draft === draft);
  const recorded = row[variant];
  for (const name of variants) el(name).setAttribute('aria-pressed', name === variant);
  el('count').textContent = length + ' / ' + row.limit + ' characters';
  el('trace').replaceChildren();
  el('command').textContent = variant ? 'python -m originmind unseen --case ' + el('task').value + '-' + variant :
    'For custom text see app/wording.py. Select a preset to get its replay command.';
  el('mode').textContent = check && recorded ? 'Python replay  /  ' + recorded.steps + (recorded.steps === 1 ? ' step' : ' steps') : 'Local wording check';
  if (!check || !draft.trim()) {
    el('title').textContent = draft.trim() ? 'Ready to check' : 'Enter a hint';
    el('answer').textContent = '';
    el('reason').textContent = 'Select Check wording to compare the draft with the task.';
    return;
  }
  const match = recorded ? recorded.answer === draft : recognize(row, draft);
  el('title').textContent = match ? 'Keep the hint' : recorded ? 'Rewrite the hint' : 'Send for review';
  el('answer').textContent = recorded ? recorded.answer : draft;
  el('reason').textContent = match ? 'The key, action and length match a recognized pattern. The router skips review.' :
    length > row.limit ? 'The hint exceeds the character limit.' :
    variant === 'valid' ? 'An unnecessary rewrite. “Store” conveys the intended action, but the rules only recognize “save” here.' :
    'The wording falls outside the recognized patterns. A mismatch alone cannot tell us whether the draft is wrong.';
  if (recorded) {
    for (const step of recorded.trace) {
      const item = document.createElement('li');
      item.textContent = step;
      el('trace').append(item);
    }
  } else {
    el('reason').textContent += ' This custom check runs no critic or rewrite.';
  }
}

function selectDraft(name) {
  el('draft').value = task()[name].draft;
  el('goal').textContent = 'One press of ' + task().key + ' should ' + task().action + '.';
  update(true);
}

for (const [name, row] of Object.entries(experiments)) {
  el('task').add(new Option(row.key + ' · ' + row.action, name));
}
for (const name of variants) el(name).onclick = () => selectDraft(name);
el('task').onchange = () => selectDraft('valid');
el('draft').oninput = () => update(false);
el('run').onclick = () => {
  update(true);
  if (matchMedia('(max-width: 750px)').matches) el('mode').scrollIntoView({block: 'center'});
};
selectDraft('invalid');
