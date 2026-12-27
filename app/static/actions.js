/* Bastionary hosted pages: event wiring without inline handlers, so pages run under a
   Content-Security-Policy with no 'unsafe-inline'.

   An element names a registered function in data-click, data-submit, data-input or data-change.
   data-args  : optional JSON array of arguments (build it with escH(JSON.stringify([...]))).
   data-with  : optional "event", "el" or "event,el": these are passed first, in that order.
   data-stop  : a click stops here and does not reach outer elements.
   Handlers run innermost first, like native bubbling; event.stopPropagation() in a handler
   stops outer ones. Only functions a page passes to Actions.register() can run. */
(function () {
  'use strict';
  var TYPES = ['click', 'submit', 'input', 'change'];
  var registry = Object.create(null);

  function register(fns) {
    Object.keys(fns).forEach(function (name) {
      if (typeof fns[name] !== 'function') {
        throw new TypeError('Actions.register: ' + name + ' is not a function');
      }
      registry[name] = fns[name];
    });
  }

  function run(el, type, event) {
    var name = el.getAttribute('data-' + type);
    var fn = registry[name];
    if (!fn) {
      console.error('Actions: nothing registered as "' + name + '"');
      return;
    }
    var lead = [];
    (el.getAttribute('data-with') || '').split(',').forEach(function (w) {
      w = w.trim();
      if (w === 'event') lead.push(event);
      else if (w === 'el') lead.push(el);
    });
    var raw = el.getAttribute('data-args');
    var args = raw ? JSON.parse(raw) : [];
    if (!Array.isArray(args)) args = [args];
    fn.apply(el, lead.concat(args));
  }

  function dispatch(event) {
    var el = event.target;
    if (el && el.nodeType !== 1) el = el.parentElement;
    for (; el && el !== document.documentElement.parentNode; el = el.parentElement) {
      if (el.hasAttribute('data-' + event.type)) {
        run(el, event.type, event);
        if (event.cancelBubble) return;
      }
      if (event.type === 'click' && el.hasAttribute('data-stop')) return;
    }
  }

  TYPES.forEach(function (t) { document.addEventListener(t, dispatch); });
  window.Actions = { register: register };
})();
