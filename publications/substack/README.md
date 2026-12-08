# Contrails — editable Substack-style HTML preview

Open `Contrails_Substack_Preview.html` in a browser. Images, charts, styles and the editor are embedded. Reading and editing work without a server; external source links require internet access. This is a local layout preview, not a published Substack post.

## Editing

Click **Edit text**, revise the wording, and the preview updates after a short typing pause. Use **Download HTML** to retain a complete copy with the images and your edits. Browser autosave is useful but does not replace downloading your work.

`Contrails_Article.md` contains the same editable text. Preserve all 76 `<!-- text: text-... -->` markers. They anchor passages around the images; changing marker order does not reorder the layout. Import an edited copy using **Edit text → Import text**, then download the updated HTML. Use the text file accompanying this edition: earlier editions have different markers.

The editor supports bold, italic, inline code, links and line breaks. It edits prose and captions, not labels embedded in source images or fixed chart data. Adding or removing whole sections requires template edits.

## Layout and content

The prose remains 680px wide on desktop. All article images now fit within that same boundary. Phone-width images match the 352px text column in the 390px preview. Body text remains 19px on desktop and 17.5px in the phone layout.

The UK policy, costs, US incentive proposal, recordkeeping and contribution discussion is condensed into four paragraphs and one compact timeline under “A roadmap worth putting to work.” It summarizes Cambridge’s proposal, keeps the brief English legal context, suggests a US pilot and invites contributions from data specialists. Direct research links follow. Google’s research, trial results and Operation Blue Skies remain earlier in the article.

The original ground photograph, Google Research explainers and supplied Operation Blue Skies illustration remain unchanged. The new Cambridge roadmap is a cropped phases-panel excerpt from Figure 4 of the November 2026 policy summary. Its attribution, license and proposed status are visible in the caption. Click the graphics to enlarge them; the enlarged diagrams support horizontal scrolling on narrow screens.

## Rebuild

With Python 3, run:

```sh
python build.py
```

No third-party packages are needed. The builder applies `Contrails_Article.md` to `article.template.html`, embeds the image assets and `editor.js`, then writes the self-contained HTML and `dist/index.html`.

## Verification

Verified in this edition: image widths match the prose on desktop and phone-width layouts, no horizontal page overflow, four policy paragraphs and one figure, the new timeline opens correctly, and 76 editable text blocks survive a Markdown round trip and appear in the editor.

Prior checks covered live changes, browser draft restoration, HTML/text downloads and invalid-marker handling. A browser upload permission check prevented the earlier end-to-end **Import text** file-picker test; that limitation remains.

## Sources and framing

Source links and image notes are in the article. The 80% chart concerns modeled contrail energy forcing, while Google’s aviation composition chart uses GWP100 CO₂-equivalent accounting. The trial chart retains distinct populations and uncertainty intervals. The Cambridge roadmap and US incentive are proposals, and the English cases are not presented as airline rerouting mandates. See `assets/ATTRIBUTION.md` for the Cambridge image credit and license.
