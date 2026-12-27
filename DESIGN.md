# HowToLiveBetter reader

## 1. Identity

The chapter is a continuous book page inspired by the reading view in Apple Books, not a library storefront. The title spread, a quiet running head and a small folio give the reader their bearings. Search remains on the interactive language page. Keep the index and legacy router independent of chapter styling.

## 2. Color

Start with the v2 reset and local font stacks. Original uses white paper, #1d1d1f ink and #626266 secondary type. Paper uses #f5ecd9, #352b21 and #71604a. Night uses #19191b, #e3e1dc and #aaa9a7. Automatic follows the OS. Underlined links and selected controls use a deep burnt orange (#ad430c, #98400d on paper, #ffae70 at night). Use ink at 7%, 12% and 16% for hover, separators and press. Preserve the underlying hue when the page changes.

## 3. Typography

Local New York via ui-serif, Georgia and v2 fallbacks, with local Arabic and CJK fonts. Use system UI for tools, 13–15px. Center the chapter number (15px) and balanced title (30–44px, line height 1.15). Use 20px prose at default (19px on phones), 1.57 leading, 1.7 for Arabic and Chinese. Allow 80–150% in 10% steps. Advice headings use 1.24em with 1.3 leading. Use small, strong inline field names, not a form grid. Keep letter spacing natural for connected scripts.

## 4. Layout

Use the [sticky header](https://github.com/changeroa/StyleGallery/blob/main/patterns/viewport-shell/sticky-header.md) pattern. The document alone scrolls except inside an open menu. One centered measure up to 42rem (36rem for Chinese), 20–48px edges, 4px rhythm. Keep the reading surface full bleed. At 700px and below omit the running title, retain all actions. Use logical alignment for RTL. Keep anchors below the 64px toolbar and reserve space for the bottom folio.

## 5. Components

- Left tools: return to book, chapters, current outline. Right: appearance, search and language. Use 20–22px round strokes, 44px hit areas and a centered, quiet, single-line running title. Mirror directional controls for Arabic.
- Chapter opening: number, title, discreet outline button and count. No badges or rules. Separate paragraphs through rhythm; leave citations and all six advice fields expanded. Previous and next links retain the original chapter names.
- Native popovers for both contents lists and language at every width. Native language names, tabular indices, current check or highlight and full wrapping titles. Inset by 12px on phones; respect the available viewport height. The active row scrolls into view on open.
- Appearance popover: smaller and larger A flank a live size percentage. Four labeled paper samples, marked selection, disabled size limits. Hide the trigger when script is absent. A bottom folio shows real chapter progress, not invented page numbers.

## 6. Interaction

Use native popover open, light dismiss and Escape. Use a 140ms ease-out opacity/translate reveal and instant reduced-motion path. Keep paper changes instant in the chapter reader. On the interactive index, ease the page, text and toolbar colors together over 220ms when the theme button is pressed. Reverse from the current colors on repeat presses. Apply the initial theme and reduced-motion changes instantly. No sweeping overlays or animated scroll in the reader. Remember size and paper locally, respect the existing theme when there is no reader override. Do not lose the current passage on resizing text. Update progress and current advice on scroll.

## 7. Surfaces

The page has no frame or shadow. Translucent toolbar groups float against paper with a subtle inner rim, thin ink outline and short diffuse shadow. Only popovers have stronger elevation, 22px corners and paper-tinted glass. Controls use full rounding in the toolbar and 12px corners in menus. No image or font network requests.

## 8. Accessibility

Target WCAG 2.2 AA, keyboard navigation with a skip link and 2px visible focus, reflow at 320px, reduced motion, explicit document language and direction, and a single H1. Without scripts, use system colors, native fragment links and popover dismissal. Older browsers without popovers fall back to in-flow navigation. Reader preferences are local, not account-synced. No pagination: continuous scrolling supports existing deep links at every text size.

## 9. Interactive book index

Keep the original v2 article, advice cards, colors, reading measure and spacing intact. Only the fixed toolbar and independently scrolling contents rail use system UI. Group the tools in a translucent capsule, with a separate round sidebar control and centered search. Follow the [Apple toolbar guidance](https://developer.apple.com/design/human-interface-guidelines/toolbars) for grouping and monochrome icons. Align the three 44px surfaces with at least 8px between them. Use neutral glass, a hairline rim, diffuse shadow and 20px stroke icons. Use ink for focus and a neutral tint for selection; reserve link blue for the article.

At 1100px and up, use a 64px toolbar and 12px outer insets. Keep the 328px sidebar allocation, 16px gap to the toggle and saved collapse preference. Below 1100px use a 56px toolbar, 8px outer insets and a dismissible overlay drawer. Give the sidebar 22px corners, 14px wrapping titles, a separate number column and tabular counts. The document owns reading scroll. Inside the rail use an [inset scroll body](https://github.com/changeroa/StyleGallery/blob/main/patterns/viewport-shell/scroll-body-shell.md) so the native scrollbar clears both rounded corners.

Keep search centered on the text throughout the 320ms sidebar slide, including reversals. Use an 80ms press to 96% on toolbar controls, a 260ms soft return and 160ms hover feedback. Reveal menus in 180ms and dismiss in 140ms. Make closing menus inert immediately and allow reopening mid-transition. With reduced motion, skip transitions, animations and smooth scrolling. Keep these rules out of the shared chapter reset.
