# Report execution contract

Reference: C:/Users/LuongBaoLong/Desktop/TTNTT.docx
SHA-256: 6f7873ee674a653b4cb40581f2d91f1cad59b9915895eecdde0022fa3afb42ee
Native Word reference rendering: template.pdf (38 pages), template-render/page-01.png through page-38.png.

## Source-derived visual system

- One portrait A4 section: 11907 x 16840 twips; margins top/bottom 1701, left 1985, right 1134; header 850, footer 720.
- First page differs: retain first header logo and rectangular cover frame. Default header and page-number footer remain. Native PAGE field starts at zero on cover, with no visible cover number.
- Document defaults Times New Roman 13 pt; body Normal/Nội dung justified, 1.5 line spacing, first line 1 cm. Preserve direct paragraph and run properties by cloning source elements.
- Cover: Bìa style, centered, 14 pt institutional and metadata lines; 18 pt course block; 15 pt bold project name. Long project name may wrap across three lines; tighten adjacent intentional cover blanks to retain one page. Preserve institution, course, faculty and lecturer supplied by template. Change year to 2026 and student/class fields to user request; include verified student IDs.
- Main chapter Heading 1: 14 pt bold, uppercase and page break before. Mục lớn/Heading 2 for subsections, source-derived TNR. Explicit numbering replaces old automatic multilevel numbers only in rewritten content. Tiểu mục patterns may be cloned for level 3.
- Captions: Bảng/hình, centered italic 12 pt. Body tables copy source grid/borders; use deliberate column widths and source-derived 11–12 pt table text; repeat header and prohibit individual row splits.
- Header contains 'Bài tập lớn: Trí tuệ nhân tạo' and bottom rule. Footer right PAGE field remains. Preserve all header/footer parts and relationships in the working-copy build, except native Word field refresh.

## Editable slot map and flow

- Cover document paragraphs 9, 15, 16, 17 and 22: replace topic, two student names, class and year. Optional student-ID line follows name metadata. Cover paragraphs 0–8 and institutional metadata 12–13, 18 preserve meaning and styles. Cover whitespace can be reflowed for longer title.
- All body content following paragraph 22 is replaceable because the user requests a different project, including old tables, old figures, TOC, names, declarations and bibliography. Reuse source paragraph/style patterns; remove news-classification prose and figures from the visible body.
- Front matter: comments page, declaration acknowledging source reuse, thanks, summary, automatic TOC, lists of tables/figures. Signing areas remain intentionally unfilled.
- Chapter 1: Vietnamese OCR problem, CNN/RNN/TCN/attention/CTC and train-only context supervision versus demo postprocessing.
- Chapter 2: actual UIT-HWDB snapshot and shared splits, safe normalization, masked padding, paragraph CTC, five completed model architectures and frozen training protocol.
- Chapter 3: verified five-model test comparison, convergence of completed models, error examples, limitations, web implementation. The user subsequently requested removing the entire environment/API setup section.
- Conclusion, reproducibility appendix, numbered references with primary links. No fabricated accuracy, runtime benchmark, contributor role or uncompleted experiment.

## Data and fidelity gates

- User revision on 2026-12-08: include only the five models that finished training and test (BiLSTM, BiGRU, ContextHTR, TCN, ConvText). Remove the incomplete CNN-Transformer from all prose, lists, tables, learning curves, conclusion and appendix. Generic attention theory remains relevant to ContextHTR. Crop the existing real screenshot to the result panel so it does not depict excluded model choices.
- Freeze the five completed models' metrics from verified session-output-029. Never treat web legacy metrics as current full-corpus results.
- Original dataset 119162 images; train/val/test sample counts read from pinned summary. No test labels used for auxiliary context or model selection.
- Original template stays byte-for-byte unchanged; generate a separate final DOCX on Desktop. DOCX is editable, figures are task-generated from actual artifacts, screenshot is real local web UI with its incomplete synchronization explicitly disclosed.
- Retain styles, theme, numbering, all header/footer XML/media and relationships from source. Visible source body removed within scope; intentional old images may remain as unused preserved package parts.
- Native Word refreshes TOC/PAGE fields and exports QA PDF; bundled LibreOffice is unavailable on this Windows runtime. Render PDF through bundled pypdfium2. Inspect every final page for clipping, wrapping, headings, table splits and stale references. Internal PDF/PNGs are QA only unless requested.

- User revision: remove former section 3.8 (environment and API setup), including its configuration table and commands; rename former 3.9 limitations to 3.8. Existing DOCX package edited in place, native fields refreshed, final output 34 pages.

- User revision on 2026-12-08: replace the cover logo with the supplied HYUTE logo and update the institution to "Trường Đại Học Công Nghệ Kỹ Thuật Hưng Yên" on the cover (uppercase) and in the acknowledgements. Fit the new logo within the original image bounds while preserving its aspect ratio, so the cover stays on one page. This explicit revision supersedes the original institution/logo preservation rules above; the source template remains unchanged.

- User revision: extend all 15 dotted feedback lines from the left text margin to the right text margin using native Word dot leaders. Left-align the feedback signature label and declaration signing metadata. Explicitly justify the prose in feedback, declaration, acknowledgements and abstract; retain centered headings and the student table/caption. No dotted lines are added to the other three sections.

- User correction: the feedback label "Ký và ghi rõ họ tên" must be right-aligned. This supersedes the previous left-alignment request for that label.

- User correction: right-align the declaration signing block as well, including "Sinh viên thực hiện", both student names and the date line above. This supersedes the previous left-alignment request for the declaration signing metadata.
