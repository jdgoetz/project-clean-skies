# Publishing the visual edition

Use Substack_Contrails_Visual.docx as the editorial master and the images folder for uploads. The Markdown copy preserves links, captions, visual order and alt text. No post has been published.

## Substack

Follow the six sections in order. Place each visual immediately after its short introduction. Display the two NASA images in sequence or a side-by-side image layout; their orientation and pixels have not been edited. On a narrow screen, stacking them preserves detail. Keep captions and sources with the images. Upload the PNGs; retain SVGs as editable vector masters. Use the in-image labels and short headings to carry the skim-reading experience.

## LinkedIn and X

For a LinkedIn document carousel, adapt the six visual sections into individual slides and use the opening and ending as the accompanying post. For an X thread, give each section one post and attach its visual; link the full article and contribution resources at the end. The supplied files are article assets, not a platform-validated carousel or ready-length X thread.

## Sources and interpretation

The concentration chart uses the 2019 result (2.7% / 80%), rather than mixing it with the paper’s approximately 2% result for 2019–2021. The trial uses observed contrail rate, not measured temperature change. Its adherence subgroup is not a second randomized arm. Error bars preserve the reported 95% confidence intervals. The altitude illustration is conceptual. The tax-credit graphic is a policy proposal. Google’s workflow is a simplified original diagram, not an official Google graphic.

NASA images: https://science.nasa.gov/earth/earth-observatory/the-evolution-of-a-contrail-78154/
Credit: NASA / Jeff Schmaltz, LANCE MODIS Rapid Response Team, Goddard Space Flight Center.
NASA use guidance: https://www.nasa.gov/nasa-brand-center/images-and-media/
The images illustrate cloud evolution, not a successful intervention. NASA attribution does not imply endorsement.

Figure sources, alt text and captions are in visual_manifest.json. Data for the quantitative graphics is in chart_data.csv. build_visual_edition.py recreates the five original graphics and document using Python, matplotlib and python-docx. Keep the two NASA PNGs in images. The original JPEGs are also supplied; the PNG conversion preserves their decoded pixels. If the original Substack source file is present in the parent workspace’s substack_source folder, the builder preserves its styles; otherwise it uses equivalent basic document styles. It is an editorial build script, not a scientific modeling package.
