# Hamilton and knight-tour presentation

Output: local editable PowerPoint. Spaces creation/import connector is unavailable
in this session, so use the permitted local PPTX fallback with Artifact Tool.

Reference: Canva EAHC_5ZsAIA, Xanh Trắng Hiện Đại Báo Cáo Công Việc Bài Thuyết Trình,
Serulian. Inspected cover and body thumbnails through the live page. Adapt its
blue/white palette, bold left-aligned type, pale blue gradient backgrounds, white
rounded content field and restrained blue accents. Rebuild editable layouts,
not a native Canva export. Use topic-specific chess illustration in place of the
office-building photograph. Cover image generated with gpt-image-2, decorative
only. All evidence diagrams, boards, charts and tables are editable native objects.

Audience: Vietnamese university AI course, Part 1 only. Existing conversation
supplies students Luong Bao Long / Luong Trung Chien, class 12424TN. Use accents
in final slides. Same institution name as corrected by user earlier.

27 slides, 16:9, Arial, body 18-21 pt, titles 32 pt, cover 44 pt. Body master
contains recurring background and native page number. Use distinct cover layout.
Speaker notes include presentation cues and primary references.

Source review: public Google Drive root and Slides/SlideBGAI_2026, course DOCX,
blind-search and heuristic slides downloaded. No student grades downloaded.
Course emphasizes search-state formulation, DFS and heuristics. Supplement with
Schwenk 1991, Pohl 1967 and Georgia Tech Hamiltonian paths lecture. Do not imply
Warnsdorff greedily always succeeds, or budget exhaustion proves nonexistence.

Empirical evidence: knight_tour.py, all starts on 5x5,6x6,8x8, 125 start cases,
3 algorithms, 3 repeats per case, fixed move order, 20,000 recursive nodes per DFS
case. Timing solve only. Keep board graph/dataset synthetic, no training dataset.
Validate every found path independently. Extra closed 8x8 tour is separately
validated. No GPU used for these graph-search measurements.

Narrative: cover; agenda; problem; Hamilton; Euler distinction; knight graph;
parity; closed-tour theorem; data cases; input representation; formal search;
algorithm comparison; DFS; Warnsdorff; ordered-search pseudocode; implementation;
experiment; success results; effort results; actual 8x8 solution; greedy failure;
closed solution; parity analysis; evaluation and applications; conclusion; sources.
