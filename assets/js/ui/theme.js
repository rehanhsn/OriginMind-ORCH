// Dark mode: every visit opens light; the button switches it for this visit.
(() => {
  const root=document.documentElement;
  let button;
  function apply(){
    const dark=root.classList.contains('dark');
    document.querySelector('meta[name="theme-color"]').content=dark?'#12100d':'#fef7eb';
    document.dispatchEvent(new Event('themechange'));
    if(button)button.textContent=root.classList.contains('dark')?'Light':'Dark';
  }
  document.addEventListener('DOMContentLoaded',()=>{
    button=document.createElement('button');
    button.type='button';button.id='theme';
    button.onclick=()=>{root.classList.toggle('dark');apply();};
    document.querySelector('.links').append(button);
    apply();
  });
})();
