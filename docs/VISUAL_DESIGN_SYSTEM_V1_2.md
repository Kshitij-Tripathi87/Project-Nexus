# Nexus Visual Design System v1.2
**Status:** frontend design tokens / implementation spec · **Inspiration:** clean light enterprise operations console.

## Design character
Premium through restraint: intentional geometry, balanced whitespace, precise typography, calm neutrals, high-quality iconography, confident contrast and purposeful visualization. Avoid gradients/glassmorphism, random floating blobs, fake charts, bento-card sprawl, emoji in navigation, stock “AI brain” graphics, neon borders, unnecessary animation or 3D that competes with safety information.

## Color tokens (proposed)
```css
:root {
  --nx-canvas: #F7F8FA;
  --nx-surface: #FFFFFF;
  --nx-surface-muted: #F2F4F7;
  --nx-border: #E4E7EC;
  --nx-border-strong: #C9CED8;
  --nx-text: #171C25;
  --nx-text-secondary: #596273;
  --nx-text-muted: #80899A;
  --nx-primary: #345DD8;
  --nx-primary-hover: #2549B5;
  --nx-primary-soft: #EDF2FF;
  --nx-success: #18794E;
  --nx-success-bg: #EBF8F0;
  --nx-warning: #986500;
  --nx-warning-bg: #FFF6DF;
  --nx-danger: #B42338;
  --nx-danger-bg: #FFF0F1;
  --nx-focus: #436DE6;
  --nx-radius-xs: 4px;
  --nx-radius-sm: 7px;
  --nx-radius-md: 10px;
  --nx-radius-lg: 14px;
  --nx-shadow-card: 0 1px 3px rgba(18,31,53,.045);
  --nx-space-1: 4px;
  --nx-space-2: 8px;
  --nx-space-3: 12px;
  --nx-space-4: 16px;
  --nx-space-5: 20px;
  --nx-space-6: 24px;
  --nx-space-8: 32px;
}
```
Tokens are design proposals, not extracted from the reference screenshot. Verify WCAG contrast for all text/icon combinations; never rely solely on these hex choices for compliant contrast.

## Typography and sizing
Use a reliable neutral sans (system stack or licensed variable sans; do not redistribute fonts). H1 28/34 semibold; H2 20/28; section title 15/22 semibold; body 13–14/20; metadata 12/18; dense table 12.5–13/18; mono 11.5–12.5 for SHAs, IDs, JSON and digests. Keep consistent letterspacing and align numerical columns using tabular figures.

## Grid
Sidebar 228–244px on desktop; topbar 56px; content max-width 1440 with 28–36px paddings. Cards: white canvas, 1px neutral border, subtle radius, minimal shadow. Space sections with 20–28px rhythm. High-density tables use 44–52px rows, 12–16px cell padding, sticky header for long lists, restrained zebra or hover treatment only. Avoid all-white undifferentiated blocks: use heading rhythm, dividers and short section labels.

## Visual tokens for truth states
| State | Icon / color | Text | Do not imply |
|---|---|---|---|
| Verified | check / green | `Verified` | everything successful |
| Approved | check / blue | `Approved` | applied to DB |
| Applied | check / green | `Applied · readback verified` | safe rollback |
| Running | subtle spinner / blue | `Running` | progress guarantee |
| Stale | clock or alert / amber | `Stale · re-review required` | mutation happened |
| Not applied | hollow circle / gray | `Not applied` | denied |
| Rejected | x / red | `Rejected` | application error |
| Invalid evidence | warning / red | `Signature invalid` | pass |
| Unknown effect | alert / amber | `Needs reconciliation` | safely failed |
| Simulated | dashed outline / neutral | `Simulated data` | verified production |

## Component construction rules
Buttons: primary solid blue for one highest-priority safe action only; secondary outline for navigation, tertiary text for low emphasis; destructive confirmation requires reason/context. Icon buttons minimum 40×40 target where possible. Focus ring 2px clearly visible. Avoid primary blue buttons in every card.

Cards: equal heading and metadata positions, clear link/action hierarchy. Badge labels follow canonical state vocabulary; icons supplement text. Tables always define sort order and units, align numbers right, use accessible name/description on controls.

Diff: render old and new as paired neutral/green values; preserve record key and exact version. Dangerous or stale difference uses warning strip and disables action; never make a green glow imply authorization. Digests truncate in display but copy entire value; expandable inspectors reveal full hash with monospace.

Evidence visualization: a stepped linear sequence from source → build → deploy → preview → approve → readback. Each node indicates `Verified / Incomplete / Invalid / Not Applicable`; node lines never visually connect invalid proof as verified. Graph should have keyboard list equivalent.

## Iconography
Use one coherent thin-line icon family, 1.75px stroke at 16–18px sizes. Use exact icons for mission/ticket, code, shield-check, deploy/package, list-check, history, warning, search, filter, download and key. Do not mix outline icons with unrelated 3D illustration styles.

## Motion
Fast and purposeful: 130ms hover/focus, 180ms panel transitions, 220ms modal entry, all ease-out, reduce to instant under reduced-motion preference. No scroll hijacking, no unnecessary parallax, no bouncing CTA or simulated live heartbeats.

## Review and quality checklist
- Real data labels and simulation badges correct.
- Useful density and optical alignment at 1440px, 1280px, 1024px, 768px, 390px.
- Every approval CTA requires inspectable digest, deployment proof and role.
- No badge conflates approval, execution, QA and trust.
- Safe disabled states include explanatory tooltip or inline reason.
- Accessible keyboard flow, focus restoration, contrast, name/role/value.
- No fake chart or arbitrary decorative “technical” lines.
- Screenshot diff and browser E2E approved for light and dark OS preferences; product may remain light-only initially.
