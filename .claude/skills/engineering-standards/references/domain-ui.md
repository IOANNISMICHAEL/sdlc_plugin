# Domain: UI

Applies to components, layouts, styling, forms, interactions and design tokens (`.tsx`, `.jsx`, `.vue`, `.svelte`, `.astro`, `.html`, `.css`, `.scss`, `.less`, `.mdx`, and `components/`, `pages/`, `views/`, `ui/`, `hooks/`).

## Guardrails
- Reuse existing shared components; follow their API patterns. No "almost the same" duplicates.
- Colors, spacing, radii and typography come from theme tokens or CSS variables. No arbitrary values when the scale has one.
- Dark mode keeps working; no light-only hardcoded colors.
- Every data-driven view handles loading, error (with a recovery action), empty and populated states.
- Disabled and read-only states are visually distinct.
- Button variants match the action (primary, secondary, destructive). Forms validate with the same timing and error placement as existing forms. Toasts follow the existing pattern.
- Modals and overlays trap focus and close on Escape.

## Accessibility
- Every input has a label; meaningful images and icons have alt text or `aria-label`.
- Every interactive element is keyboard reachable with a visible focus ring.
- Color is never the only state indicator. ARIA is present where needed (dialogs, live regions).

## Done when
- The UI matches the plan or design; only in-scope UI changed.
- All required states are implemented and were checked: loading, error, empty, populated.
- Keyboard navigation tested on new interactive elements; a visual check done on touched views.

## Reviewer checks
- Duplicated components or patterns; one-off style values.
- Missing states; inconsistent form behavior or button variants.
- Accessibility basics: labels, focus, keyboard flow.

## Report
Components added or reused, tokens used (or why a one-off value was needed), states covered, accessibility applied.
