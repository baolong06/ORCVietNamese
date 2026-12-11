# Combined Hamilton and Vietnamese handwriting OCR report
Reference: C:\Users\LuongBaoLong\Desktop\Bao_cao_OCR_Luong_Bao_Long_Luong_Trung_Chien_12424TN_5_mo_hinh_can_deu_chu_ky_phai.docx
SHA256: da7854972d175ae81d31d3d1ac862c725cc52f1ff221e693fa91ffa42f7e83ef
Reference render: reference.pdf, 34 pages; reference-render/page-01..34.png. Original retained unchanged.

Scope: retain cover frame, HYUTE logo, institution, course, lecturer, two named students and class12424TN. Preserve front feedback15 dot-leader lines, right-aligned signatures, justified front prose. Rewrite declaration/thanks/abstract for both topics. Replace old OCR-only TOC/body with two full parts, six chapters, conclusion, appendix, numbered sources. Preserve five completed OCR models and their frozen test results. The sixth model is outside this report's scope. No LLM/API setup section.

Page system: single A4 portrait21.003x29.704cm; margins top/bottom3cm,left3.501,right2cm; header1.499cm,footer1.27cm; distinct first-page frame/logo, plain body header and right PAGE footer. Native body TNR13pt, justified,1.5line, first-line0cm, matching the live source body. Source-derived bold14pt part headings,13pt chapter/subsection patterns; centered italic12pt captions,11pt table cells. Copy pPr and rPr from source. Allow longer cover title by reducing intentional cover blank lines only.

Slot map: cover p9 topic replaces OCR-only title; p42..44declaration,p49..51thanks,p54..56abstract adapt to two parts. Keep all other front matter throughp58 including student table. Remove old TOC/lists and all old body elements fromp59onwards. Rebuild content using cloned native paragraphs, headings, captions and inline figures. All tables/diagrams have captions and traceable sources.

Preserve-only package parts: original styles,theme,numbering,settings (except updateFields), headers/footers including first-page logo/frame and relationships,originalmedia. New authoring requires document.xml,document relationships,content types and added figure media. Inventory in source-package.json. Native Word field refresh is allowed to update document fields/settings; no LibreOffice desktop dependency. Bundled renderer unavailable on this runtime, so native Word COM export plus bundled pypdfium2 renders all pages.

Evidence: Pohl1967 DOI10.1145/363427.363463; UIT-HWDBarXiv2211.05407 TableIV; output/hamilton-slides-20261209/experiment/results.json; report-ocr-12424tn/evidence_snapshot.json checked against current five model checkpoint hashes. Report distinguishes paper findings from group implementation (Warnsdorff with DFS differs from Pohl tie-break), and differences in OCR split/distance. No fabricated ablation,speed,writer-independence,full manual label audit.

Validation: refresh native TOC,table/figure lists,page fields in Word; confirm numerical tables, all headings in TOC, picture/caption adjacency, consistent body font and pagegeometry, allpages rendered and reviewed. Deliver separate editableDOCX onDesktop.

Final native Word export:52pages,89TOC/list entries verified against page text;19figures,15authored tables plus student table. Final file and SHA256 in qa-delivery.json. Original source hash preserved.
