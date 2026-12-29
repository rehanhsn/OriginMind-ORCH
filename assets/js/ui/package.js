// Preserve links to examples from the original guide.
function openExample() {
  const lesson = document.getElementById(location.hash.slice(1));
  if (lesson?.matches('details.lesson')) lesson.open = true;
}
window.addEventListener('hashchange', openExample);
openExample();

// Keep every command selectable even on browsers without clipboard access.
if (navigator.clipboard?.writeText) {
  document.querySelectorAll('.command').forEach(line => {
    const code = line.querySelector('code');
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = 'Copy';
    button.setAttribute('aria-label', 'Copy ' + code.textContent);
    button.setAttribute('aria-live', 'polite');
    let timer;
    button.onclick = async () => {
      try {
        await navigator.clipboard.writeText(code.textContent);
        button.textContent = 'Copied';
      } catch {
        const range = document.createRange();
        range.selectNodeContents(code);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        button.textContent = 'Selected';
      }
      clearTimeout(timer);
      timer = setTimeout(() => { button.textContent = 'Copy'; }, 1800);
    };
    line.append(button);
  });
}
