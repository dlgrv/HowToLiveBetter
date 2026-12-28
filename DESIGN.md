# HowToLiveBetter reader

## 1. Identity

The chapter is a continuous book page inspired by the reading view in Apple Books, not a library storefront. The title spread, a quiet running head and a small folio give the reader their bearings. Search remains on the interactive language page. Keep the index and legacy router independent of chapter styling.

## 2. Color

Start with the v2 reset and local font stacks. Original uses white paper, #1d1d1f ink and #626266 secondary type. Paper uses #f5ecd9, #352b21 and #71604a. Night uses #19191b, #e3e1dc and #aaa9a7. Automatic follows the OS. Underlined links and selected controls use a deep burnt orange (#ad430c, #98400d on paper, #ffae70 at night). Use ink at 7%, 12% and 16% for hover, separators and press. Preserve the underlying hue when the page changes.

## 3. Typography

Local New York via ui-serif, Georgia and v2 fallbacks, with local Arabic and CJK fonts. Use system UI for tools, 13–15px. Center the chapter number (15px) and balanced title (30–44px, line height 1.15). Use 20px prose at default (19px on phones), 1.57 leading, 1.7 for Arabic and Chinese. Allow 80–150% in 10% steps. Advice headings use 1.24em with 1.3 leading. Use small, strong inline field names, not a form grid. Keep letter spacing natural for connected scripts.

On the interactive index, use local Iowan Old Style with Georgia and the existing serif fallbacks for advice cards. Set summaries, fields, notes and expanded sources at 19px with 1.48 leading, and card headings at 21px bold with 1.35 leading. Keep Arabic and Chinese on the original v2 stack at 17.5px with 1.7 leading. The article measure, introductions and metadata retain their original typography.

## 4. Layout

Use the [sticky header](https://github.com/changeroa/StyleGallery/blob/main/patterns/viewport-shell/sticky-header.md) pattern. The document alone scrolls except inside an open menu. One centered measure up to 42rem (36rem for Chinese), 20–48px edges, 4px rhythm. Keep the reading surface full bleed. At 700px and below omit the running title, retain all actions. Use logical alignment for RTL. Keep anchors below the 64px toolbar and reserve space for the bottom folio.

## 5. Components

- Book mark: the right page of the open book lifts into a leaf. Keep the silhouette upright in every language, including Arabic. Use a 24px square in the index title, 8px from the text, in the title’s ink. Hide it from assistive technology next to the localized name. Center the same mark in the heading’s ink above the sign-in title, 96px square with a 16px gap. Use 64px on screens up to 640px tall. The transparent favicon uses #1d1d1f on light tabs and white on dark tabs. Keep the gaps open at 16px; no badge, stroke or accent color.
- Left tools: return to book, chapters, current outline. Right: appearance, search and language. Use 20–22px round strokes, 44px hit areas and a centered, quiet, single-line running title. Mirror directional controls for Arabic.
- Chapter opening: number, title, discreet outline button and count. No badges or rules. Separate paragraphs through rhythm; leave citations and all six advice fields expanded. Previous and next links retain the original chapter names.
- Native popovers for both contents lists and language at every width. Native language names, tabular indices, current check or highlight and full wrapping titles. Inset by 12px on phones; respect the available viewport height. The active row scrolls into view on open.
- Appearance popover: smaller and larger A flank a live size percentage. Four labeled paper samples, marked selection, disabled size limits. Hide the trigger when script is absent. A bottom folio shows real chapter progress, not invented page numbers.
- Index filters: split the 8px gap between advice fields into 4px above and below each option. Leave 4px after the group heading and 16px between groups. Make the whole row clickable and keep touch targets at least 44px tall.

## 6. Interaction

Use native popover open, light dismiss and Escape. Use a 140ms ease-out opacity/translate reveal and instant reduced-motion path. Keep paper changes instant in the chapter reader. On the interactive index, ease the page, text and toolbar colors together over 220ms when the theme button is pressed. Reverse from the current colors on repeat presses. Apply the initial theme and reduced-motion changes instantly. No sweeping overlays or animated scroll in the reader. Remember size and paper locally, respect the existing theme when there is no reader override. Do not lose the current passage on resizing text. Update progress and current advice on scroll.

## 7. Surfaces

The page has no frame or shadow. Translucent toolbar groups float against paper with a subtle inner rim, thin ink outline and short diffuse shadow. Only popovers have stronger elevation, 22px corners and paper-tinted glass. Controls use full rounding in the toolbar and 12px corners in menus. No image or font network requests.

## 8. Accessibility

Target WCAG 2.2 AA, keyboard navigation with a skip link and 2px visible focus, reflow at 320px, reduced motion, explicit document language and direction, and a single H1. Without scripts, use system colors, native fragment links and popover dismissal. Older browsers without popovers fall back to in-flow navigation. Reader preferences are local, not account-synced. No pagination: continuous scrolling supports existing deep links at every text size.

## 9. Interactive book index

Keep the original v2 article, advice cards, reading measure and spacing intact. Only the fixed toolbar and independently scrolling contents rail use system UI. Group the tools in a translucent capsule, with a separate round sidebar control and centered search. Follow the [Apple toolbar guidance](https://developer.apple.com/design/human-interface-guidelines/toolbars) for grouping and monochrome icons. Align the three 44px surfaces with at least 8px between them. Use neutral glass, a hairline rim, diffuse shadow and 20px stroke icons. Use the theme’s ink for text links and keyboard focus, and a neutral tint for selection. Underline text links and thicken the underline on hover or press instead of changing color.

Keep chapter links in the contents rail and language links in the toolbar, not in the introduction. A plain chapter click scrolls the continuous book; modified clicks use the chapter URL. Without JavaScript, show the rail below the introduction and keep the native language disclosure usable.

At 1100px and up, use a 64px toolbar and 12px outer insets. Keep the 328px sidebar allocation, 16px gap to the toggle and saved collapse preference. Below 1100px use a 56px toolbar, 8px outer insets and a dismissible overlay drawer. Give the sidebar 22px corners, 14px wrapping titles, a separate number column and tabular counts. The document owns reading scroll. Inside the rail use an [inset scroll body](https://github.com/changeroa/StyleGallery/blob/main/patterns/viewport-shell/scroll-body-shell.md) so the native scrollbar clears both rounded corners.

Keep search centered on the text throughout the 320ms sidebar slide, including reversals. Use an 80ms press to 96% on toolbar controls, a 260ms soft return and 160ms hover feedback. Reveal menus in 180ms and dismiss in 140ms. Make closing menus inert immediately and allow reopening mid-transition. With reduced motion, skip transitions, animations and smooth scrolling. Keep these rules out of the shared chapter reset.

On phones, open search on focus, including an empty first tap. Keep the sidebar button and toolbar geometry fixed. Let the field open in 300ms and close in 240ms with the toolbar easing. Fade the other tools out in 140ms and back in 180ms. Never stretch the text, caret or magnifying glass. Keep the query when leaving the field.

Keep the whole filter label clickable. On press, scale only the square. Draw its check in 180ms, retract it in 140ms and reuse the soft return. Move one neutral highlight behind the contents in 260ms, matching wrapped rows. Keyboard focus previews a destination without changing the reading position.

Update the count and accessibility state as soon as a filter takes effect. Fade and collapse visible rows in place, reversing the motion when they return. Use the toolbar easing over 300ms. Keep text at its natural scale and resume from the current frame on interruption. Never stagger rows or animate them on initial load or ordinary scrolling.

When switching between full and compact views, keep the current heading in place and the toolbar visible. Animate only the visible cards with the disclosure timing, folding the More control away as the text opens. Let the toolbar icon settle in 300ms, even above the first card.

Keep the disclosure label still as the card text or sources unfold in 300ms and fold in 240ms. Fade the text over 180ms and turn the chevron with the panel. Reverse from the current position on a second tap. Reuse the toolbar press for votes and give only the tapped thumb a 260ms spring back to its original size. Never animate a vote just because the page fetched its count. Avoid a second tap highlight on animated controls. Keep keyboard focus visible and retain native touch feedback with reduced motion.
