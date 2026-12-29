<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#fef7eb">
<title>OriginMind</title>
<meta name="description" content="OriginMind: experiments in multi-agent orchestration, independent review and automated verification.">
<meta property="og:title" content="OriginMind">
<meta property="og:description" content="Agreement is not proof. AI agents that check each other's work.">
<meta property="og:type" content="website">
<!-- Once the site is hosted: put its address in place of https://YOUR-ADDRESS, then remove these comment marks.
<meta property="og:url" content="https://YOUR-ADDRESS/">
<meta property="og:image" content="https://YOUR-ADDRESS/assets/images/share.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
-->
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ccircle cx='16' cy='16' r='13' fill='%23100f0d'/%3E%3C/svg%3E">
<style>
  @media (prefers-reduced-motion: no-preference) {
    html.ink-start::before {content:"";position:fixed;inset:0;z-index:11;background:#000}
  }
</style>
<script>
  // Cover the initial paint while the deferred animation scripts load.
  let seen = false;
  try { seen = !!sessionStorage.getItem('om-intro'); } catch {}
  if (!location.hash && !seen) {
    document.documentElement.classList.add('ink-start');
    document.addEventListener('DOMContentLoaded', () => document.documentElement.classList.remove('ink-start'), {once:true});
  }
</script>
<link rel="stylesheet" href="assets/css/atlas.css">
<script defer src="assets/js/ui/page.js"></script>
<script defer src="assets/js/intro/logo.js"></script>
<script defer src="assets/js/intro/opening.js"></script>
<script defer src="assets/js/ui/sound.js"></script>
<script defer src="assets/js/content/features.js"></script>
<script defer src="assets/js/globe/engraving.js"></script>
<script defer src="assets/js/globe/globe.js"></script>
<script defer src="assets/js/globe/readout.js"></script>
<script defer src="assets/js/globe/atlas.js"></script>
<script defer src="assets/js/ui/stats.js"></script>
<script src="assets/js/ui/theme.js"></script>
</head>
<body>
<div id="depth" aria-hidden="true"></div>
<h1>OriginMind</h1>
<noscript><p class="noscript">This page needs JavaScript. <a href="https://github.com/rehanhsn/OriginMind-ORCH">See OriginMind on GitHub</a>.</p></noscript>
<nav class="links ui" aria-label="Links"><a href="https://github.com/rehanhsn/OriginMind-ORCH" target="_blank" rel="noopener">GitHub</a><a href="#" id="contact">Contact</a></nav>
<main>
<section id="origin" aria-label="Origin">
  <canvas id="map" tabindex="0" aria-label="OriginMind feature globe. Drag or use arrow keys to rotate. Use plus and minus to zoom. Press Enter to select the nearest point."></canvas>
  <button type="button" id="tip" hidden aria-controls="panel">
    <small id="preview-id"></small>
    <strong id="preview-name"></strong>
    <span id="preview-copy"></span>
    <span class="more">View details ↗</span>
  </button>
  <div class="credits ui">
    <p>// Copyright © 2026</p>
    <p>OriginMind<br>by rehanhsn</p>
  </div>
  <div class="manifesto ui">
    <h2>Manifesto</h2>
    <p>Agreement is not proof.</p>
    <p>We want AI agents <br>to question each <br>other’s work, check <br>their answers and <br>tell us what they <br>couldn’t verify.</p>
  </div>
  <section class="field-note" aria-label="Feature in view">
    <div id="place-name"></div>
    <p id="place-copy"></p>
    <p id="place-topics"></p>
    <p id="place-count"></p>
  </section>
</section>
</main>
<div class="frame">
<button type="button" id="brand" aria-label="Show ORIGINMIND"></button>
<button id="advance" type="button" aria-label="Zoom in to discover features">
<span class="ui">Scroll down to discover ↓</span>
</button>
</div>
<nav id="views" aria-label="Sphere display">
  <button data-mode="points" aria-pressed="false">Points</button>
  <button data-mode="auto" aria-pressed="true">Auto</button>
  <button data-mode="network" aria-pressed="false">Network</button>
</nav>
<div id="tools">
    <button id="find" aria-controls="panel" aria-expanded="false"><svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="8" cy="8" r="5.7"/><path d="M12 12L18 18"/></svg>Find feature <kbd>/</kbd></button>
    <div id="controls"><button id="reset" aria-label="Reset view">Reset</button><button id="out" aria-label="Zoom out">−</button><output id="zoom">100%</output><button id="in" aria-label="Zoom in">+</button></div>
</div>
<aside id="panel" aria-label="Explore features" inert>
  <div class="bar"><button id="index">All features</button><button id="close" aria-label="Close panel">×</button></div>
  <section id="directory">
    <input type="search" id="query" placeholder="Find a feature…" aria-label="Search features and topics" autocomplete="off">
    <div id="results"></div>
  </section>
  <section id="detail" hidden>
    <small id="number"></small><h2 id="title" tabindex="-1"></h2>
    <p id="summary"></p>
    <h3>In the demo</h3><p id="example"></p>
    <h3>How it works</h3><div id="topics"></div>
    <h3>Explore the connections</h3><div id="related"></div>
    <div class="pager"><button id="previous">← Previous</button><button id="next">Next →</button></div>
  </section>
  <p class="repo"><a href="https://github.com/rehanhsn/OriginMind-ORCH" target="_blank" rel="noopener">GitHub ↗</a></p>
</aside>
</body>
</html>
