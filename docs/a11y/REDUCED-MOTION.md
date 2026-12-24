# Respect reduced motion

Only add nonessential movement when it helps. Retain the same information
and controls without motion. For example:

```css
.notice--new {
  animation: notice-arrive 180ms ease-out;
}

@keyframes notice-arrive {
  from { transform: translateY(0.35rem); }
  to { transform: translateY(0); }
}

@media (prefers-reduced-motion: reduce) {
  .notice--new { animation: none; }
}
```

Test the same notice with both system settings. It must remain visible
and usable when motion is disabled. Do not use movement alone to convey
meaning, or override the user's preference without their explicit choice.
No deployed page is certified by this example.
